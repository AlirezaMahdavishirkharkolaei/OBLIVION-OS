"""Local language model: llama.cpp's llama-server running a GGUF model on this machine.

The server listens on 127.0.0.1 only and is started on first use, so the
desktop starts fast and RAM is only used when the assistant needs the model.
It speaks the OpenAI-compatible API, which providers.chat() already handles.
"""
from __future__ import annotations

import glob
import logging
import os
import shutil
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import psutil

from ..core import paths

log = logging.getLogger("nyxor.ai.llm")

SERVER_CANDIDATES = ["/opt/nyxor/llama/bin/llama-server", "/usr/local/bin/llama-server", "/usr/bin/llama-server"]


def model_dirs() -> list[Path]:
    return [paths.data_dir() / "models", Path("/run/live/medium/nyxor/models"), Path("/usr/share/nyxor/models")]


def find_model(cfg_path: str = "") -> Path | None:
    for p in (os.environ.get("NYXOR_LLM_MODEL"), cfg_path):
        if p and Path(p).is_file():
            return Path(p)
    for d in model_dirs():
        files = sorted(glob.glob(str(d / "*.gguf")))
        if files:
            return Path(files[0])
    return None


def find_server() -> str | None:
    env = os.environ.get("NYXOR_LLAMA_SERVER")
    if env and os.access(env, os.X_OK):
        return env
    for c in SERVER_CANDIDATES:
        if os.access(c, os.X_OK):
            return c
    return shutil.which("llama-server")


def status(cfg: dict | None = None) -> dict:
    cfg = cfg or {}
    model = find_model(cfg.get("model_path", ""))
    server = find_server()
    need = (model.stat().st_size if model else 0) + 600 * 2**20
    avail = psutil.virtual_memory().available
    reason = ""
    if not server:
        reason = "llama.cpp (llama-server) is not installed"
    elif not model:
        reason = "No local model (.gguf) found in " + ", ".join(map(str, model_dirs()))
    elif avail < need:
        reason = f"Not enough free memory for the local model ({avail / 2**30:.1f} GiB free, {need / 2**30:.1f} GiB needed)"
    return {"available": not reason, "reason": reason, "model": model.name if model else "",
            "model_path": str(model) if model else "", "server": server or "",
            "running": LocalLLM.instance().running}


class LocalLLM:
    _inst: "LocalLLM | None" = None

    @classmethod
    def instance(cls) -> "LocalLLM":
        if cls._inst is None:
            cls._inst = LocalLLM()
        return cls._inst

    def __init__(self):
        self._proc: subprocess.Popen | None = None
        self._lock = threading.Lock()
        self.port = 0
        self.model = ""

    @property
    def running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    def _healthy(self) -> bool:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=2) as r:
                return r.status == 200
        except Exception:
            return False

    def ensure_started(self, cfg: dict) -> str:
        """Start llama-server if needed and wait until it answers. Returns the base URL."""
        with self._lock:
            if self.running and self._healthy():
                return self.base_url()
            st = status(cfg)
            if not st["available"]:
                raise RuntimeError(st["reason"])
            self.stop()
            self.port = int(cfg.get("port", 8085))
            threads = int(cfg.get("threads", 0)) or max(1, (psutil.cpu_count(logical=False) or 2))
            argv = [st["server"], "-m", st["model_path"], "--host", "127.0.0.1", "--port", str(self.port),
                    "-c", str(int(cfg.get("context", 4096))), "-t", str(threads), "--no-webui"]
            log.info("starting local model: %s", " ".join(argv))
            paths.state_dir().mkdir(parents=True, exist_ok=True)
            logf = open(paths.state_dir() / "llama-server.log", "ab")
            try:
                self._proc = subprocess.Popen(argv, stdout=logf, stderr=subprocess.STDOUT, start_new_session=True)
            except OSError:
                # older llama.cpp builds do not know --no-webui
                argv.remove("--no-webui")
                self._proc = subprocess.Popen(argv, stdout=logf, stderr=subprocess.STDOUT, start_new_session=True)
            self.model = st["model"]
            deadline = time.monotonic() + float(cfg.get("timeout_s", 180))
            while time.monotonic() < deadline:
                if self._proc.poll() is not None:
                    raise RuntimeError("The local model server exited; see ~/.local/state/nyxor/llama-server.log")
                if self._healthy():
                    return self.base_url()
                time.sleep(0.5)
            self.stop()
            raise RuntimeError("The local model did not start in time")

    def stop(self) -> None:
        p = self._proc
        self._proc = None
        if p and p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()

"""AI provider adapters.

* ``local``              - local language model (llama.cpp, GGUF) on this machine; no network.
* ``offline``            - rules only; the local intent engine answers.
* ``openai_compatible``  - any /v1/chat/completions endpoint (Ollama, llama.cpp
                           server, LocalAI, hosted services).
* ``anthropic``          - Anthropic Messages API.

API keys are read from an environment variable named in the config, or from
``~/.config/nyxor/secrets/<ENV_NAME>`` (mode 0600).  They are never
written to the config file or logged.
"""
from __future__ import annotations

import json
import logging
import os
import stat
import urllib.error
import urllib.request

from ..core import paths

log = logging.getLogger("nyxor.ai.providers")

SYSTEM_PROMPT = (
    "You are the NYXOR assistant, built into a Linux cybersecurity workstation. "
    "Be concise and technical. Never claim to have executed commands. When a task needs a "
    "system change, propose the exact command and say it requires the user's confirmation. "
    "Only help with security testing of systems the user is authorized to test; refuse "
    "malware, credential theft, persistence, evasion or denial-of-service requests. "
    "You only analyse and suggest: scans and system changes always need the user's explicit confirmation. "
    "Base answers about the system or scan results only on the context provided; if the context does not "
    "contain the answer, say so. Reply in the language of the user's last message (Persian or English)."
)


class ProviderError(Exception):
    pass


def read_secret(env_name: str) -> str | None:
    if not env_name or not env_name.replace("_", "").isalnum():
        return None
    val = os.environ.get(env_name)
    if val:
        return val.strip()
    f = paths.config_dir() / "secrets" / env_name
    try:
        st = f.stat()
        if st.st_mode & (stat.S_IRWXG | stat.S_IRWXO):
            log.warning("Ignoring secret file %s: permissions too open (chmod 600)", f)
            return None
        return f.read_text().strip() or None
    except OSError:
        return None


def store_secret(env_name: str, value: str) -> bool:
    if not env_name or not env_name.replace("_", "").isalnum():
        return False
    d = paths.config_dir() / "secrets"
    d.mkdir(parents=True, exist_ok=True)
    d.chmod(0o700)
    f = d / env_name
    fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write(value.strip())
    return True


def _post(url: str, payload: dict, headers: dict, timeout: float) -> dict:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode(errors="replace")[:300]
        raise ProviderError(f"HTTP {exc.code}: {body}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ProviderError(f"Provider unreachable: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ProviderError("Invalid JSON from provider") from exc


def chat(provider: str, cfg: dict, messages: list[dict], context: str = "") -> str:
    """Send a conversation to a network provider and return the reply text."""
    system = SYSTEM_PROMPT + ("\n\nCurrent local context (read-only data):\n" + context if context else "")
    if provider == "local":
        from .llm import LocalLLM
        try:
            base = LocalLLM.instance().ensure_started(cfg)
        except RuntimeError as exc:
            raise ProviderError(str(exc)) from exc
        out = _post(base + "/chat/completions",
                    {"model": "local", "messages": [{"role": "system", "content": system}, *messages],
                     "temperature": 0.2, "max_tokens": int(cfg.get("max_tokens", 700))},
                    {}, cfg.get("timeout_s", 180))
        try:
            return out["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("Unexpected response format") from exc
    if provider == "openai_compatible":
        key = read_secret(cfg.get("api_key_env", ""))
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        url = cfg["base_url"].rstrip("/") + "/chat/completions"
        out = _post(url, {"model": cfg["model"], "messages": [{"role": "system", "content": system}, *messages],
                          "temperature": 0.2}, headers, cfg.get("timeout_s", 60))
        try:
            return out["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("Unexpected response format") from exc
    if provider == "anthropic":
        key = read_secret(cfg.get("api_key_env", ""))
        if not key:
            raise ProviderError(f"No API key: set {cfg.get('api_key_env')} or save it in Settings")
        url = cfg["base_url"].rstrip("/") + "/v1/messages"
        out = _post(url, {"model": cfg["model"], "max_tokens": 1024, "system": system, "messages": messages},
                    {"x-api-key": key, "anthropic-version": "2023-06-01"}, cfg.get("timeout_s", 60))
        try:
            return "".join(b.get("text", "") for b in out["content"] if b.get("type") == "text").strip()
        except (KeyError, TypeError) as exc:
            raise ProviderError("Unexpected response format") from exc
    raise ProviderError(f"Unknown provider {provider!r}")

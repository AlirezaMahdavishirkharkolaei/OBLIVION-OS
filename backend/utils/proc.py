"""Structured, shell-free process execution.

Every external command in OBLIVION OS goes through :func:`run`, which:
  * takes an argument *list* (never a shell string, ``shell=False``),
  * resolves the binary with ``shutil.which`` and fails gracefully if absent,
  * enforces a timeout,
  * never escalates privileges (no sudo/pkexec is added automatically),
  * logs the call.
"""
from __future__ import annotations

import logging
import os
import shutil
import subprocess
from dataclasses import dataclass

log = logging.getLogger("oblivion.proc")

PRIVILEGE_WRAPPERS = {"sudo", "pkexec", "doas", "su"}


@dataclass
class Result:
    ok: bool
    code: int | None
    stdout: str
    stderr: str
    error: str = ""


_SBIN = ("/usr/local/sbin", "/usr/sbin", "/sbin")


def which(binary: str) -> str | None:
    """shutil.which that also looks in the sbin directories, which Debian leaves
    out of normal users' PATH (lynis, ufw, aide, chkrootkit live there)."""
    path = os.environ.get("PATH", os.defpath)
    extra = [d for d in _SBIN if d not in path.split(os.pathsep)]
    return shutil.which(binary, path=os.pathsep.join([path, *extra]))


def run(args: list[str], timeout: float = 10.0, env: dict | None = None,
        input_text: str | None = None) -> Result:
    if not args or not all(isinstance(a, str) for a in args):
        return Result(False, None, "", "", "invalid arguments")
    if os.path.basename(args[0]) in PRIVILEGE_WRAPPERS:
        return Result(False, None, "", "", "privileged execution is never automatic")
    exe = which(args[0])
    if not exe:
        return Result(False, None, "", "", f"{args[0]} not installed")
    full_env = dict(os.environ)
    full_env.setdefault("LC_ALL", "C")
    if env:
        full_env.update(env)
    log.debug("run: %s", args)
    try:
        cp = subprocess.run(
            [exe, *args[1:]], capture_output=True, text=True, timeout=timeout,
            env=full_env, input=input_text, shell=False, check=False,
        )
    except subprocess.TimeoutExpired:
        return Result(False, None, "", "", f"{args[0]} timed out after {timeout:.0f}s")
    except OSError as exc:
        return Result(False, None, "", "", str(exc))
    return Result(cp.returncode == 0, cp.returncode, cp.stdout, cp.stderr,
                  "" if cp.returncode == 0 else (cp.stderr.strip().splitlines() or [""])[-1])

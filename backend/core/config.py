"""Configuration layer.

Defaults live in ``config/default.yaml`` (shipped, read-only).  User
overrides are stored in ``~/.config/oblivion-os/config.yaml``.  Only keys
present in the defaults can be set, which keeps typos and injected keys out
of the configuration.  Secrets (API keys) are never stored here: the config
only names the *environment variable* or key file that holds them.
"""
from __future__ import annotations

import copy
import logging
import threading
from pathlib import Path
from typing import Any

import yaml

from . import paths

log = logging.getLogger("oblivion.config")


def _deep_merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if key not in out:
            log.warning("Ignoring unknown config key %r", key)
            continue
        if isinstance(out[key], dict) and isinstance(value, dict):
            out[key] = _deep_merge(out[key], value)
        elif isinstance(out[key], dict) != isinstance(value, dict):
            log.warning("Ignoring config key %r with wrong type", key)
        else:
            out[key] = value
    return out


class Config:
    def __init__(self, defaults_path: Path | None = None, user_path: Path | None = None):
        self._lock = threading.RLock()
        self.defaults_path = defaults_path or paths.DEFAULT_CONFIG
        self.user_path = user_path or (paths.config_dir() / "config.yaml")
        with open(self.defaults_path, "r", encoding="utf-8") as fh:
            self.defaults: dict = yaml.safe_load(fh) or {}
        self.data: dict = copy.deepcopy(self.defaults)
        self.load()

    def load(self) -> None:
        with self._lock:
            if self.user_path.exists():
                try:
                    with open(self.user_path, "r", encoding="utf-8") as fh:
                        user = yaml.safe_load(fh) or {}
                    if not isinstance(user, dict):
                        raise ValueError("config root must be a mapping")
                    self.data = _deep_merge(self.defaults, user)
                except (OSError, ValueError, yaml.YAMLError) as exc:
                    log.error("Invalid user config %s (%s); using defaults", self.user_path, exc)
                    self.data = copy.deepcopy(self.defaults)

    def get(self, dotted: str, default: Any = None) -> Any:
        with self._lock:
            node: Any = self.data
            for part in dotted.split("."):
                if not isinstance(node, dict) or part not in node:
                    return default
                node = node[part]
            return copy.deepcopy(node)

    def set(self, dotted: str, value: Any) -> bool:
        """Set a known key and persist. Returns False for unknown keys/types."""
        with self._lock:
            parts = dotted.split(".")
            ref = self.defaults
            for part in parts:
                if not isinstance(ref, dict) or part not in ref:
                    log.warning("Refusing to set unknown key %s", dotted)
                    return False
                ref = ref[part]
            if ref is not None and not isinstance(value, type(ref)):
                # allow int -> float promotion
                if not (isinstance(ref, float) and isinstance(value, int)):
                    log.warning("Refusing to set %s: expected %s", dotted, type(ref).__name__)
                    return False
            node = self.data
            for part in parts[:-1]:
                node = node[part]
            node[parts[-1]] = value
            self.save()
            return True

    def save(self) -> None:
        with self._lock:
            self.user_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.user_path.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as fh:
                yaml.safe_dump(self.data, fh, sort_keys=False)
            tmp.chmod(0o600)
            tmp.replace(self.user_path)

    def reset(self) -> None:
        with self._lock:
            self.data = copy.deepcopy(self.defaults)
            self.save()

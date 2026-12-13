"""Input validation helpers (targets, ports, paths, names)."""
from __future__ import annotations

import ipaddress
import re
from pathlib import Path

_HOST_RE = re.compile(r"^(?=.{1,253}$)(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.(?!-)[A-Za-z0-9-]{1,63}(?<!-))*\.?$")
_PORTS_RE = re.compile(r"^\d{1,5}(-\d{1,5})?(,\d{1,5}(-\d{1,5})?)*$")
_URL_RE = re.compile(r"^https?://[A-Za-z0-9.\-]+(:\d{1,5})?(/[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]*)?$")


def validate_target(target: str, allow_networks: bool = True, max_prefix_hosts: int = 4096) -> tuple[bool, str]:
    """Validate a scan target: IPv4/IPv6 address, CIDR or hostname.

    Large network ranges are refused to avoid accidental broad scanning.
    Returns (ok, normalized_or_error).
    """
    t = (target or "").strip()
    if not t or len(t) > 255 or t.startswith("-"):
        return False, "Target is empty or invalid"
    if any(c.isspace() for c in t):
        return False, "Target must be a single host, address or network"
    try:
        ip = ipaddress.ip_address(t)
        return True, str(ip)
    except ValueError:
        pass
    if "/" in t:
        if not allow_networks:
            return False, "Network ranges are not allowed for this profile"
        try:
            net = ipaddress.ip_network(t, strict=False)
        except ValueError:
            return False, "Invalid CIDR network"
        if net.num_addresses > max_prefix_hosts:
            return False, f"Network too large ({net.num_addresses} addresses, max {max_prefix_hosts})"
        return True, str(net)
    if _HOST_RE.match(t):
        return True, t.rstrip(".").lower()
    return False, "Not a valid IP address, CIDR network or hostname"


def validate_url(url: str) -> tuple[bool, str]:
    u = (url or "").strip()
    if _URL_RE.match(u) and not u.startswith("-"):
        return True, u
    return False, "Invalid URL (http/https only)"


def validate_ports(ports: str) -> tuple[bool, str]:
    p = (ports or "").strip()
    if not _PORTS_RE.match(p):
        return False, "Ports must look like 22,80,443 or 1-1024"
    for part in p.split(","):
        for n in part.split("-"):
            if not 0 < int(n) <= 65535:
                return False, "Port out of range"
    return True, p


def safe_name(name: str, max_len: int = 128) -> tuple[bool, str]:
    n = (name or "").strip()
    if not n or len(n) > max_len or "/" in n or "\x00" in n or n in (".", ".."):
        return False, "Invalid name"
    return True, n


def resolve_path(path: str) -> Path | None:
    try:
        p = Path(path).expanduser()
        return p.resolve(strict=False)
    except (OSError, RuntimeError, ValueError):
        return None

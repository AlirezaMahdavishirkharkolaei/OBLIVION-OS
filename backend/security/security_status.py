"""Security Center data: read-only posture checks.

Every check returns a dict with ``state`` in {ok, warning, critical,
unknown} and a human-readable ``detail``.  When a check needs privileges
that the session does not have, it reports ``unknown`` with the reason
instead of guessing.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import psutil

from ..utils import proc


def _check(name: str, state: str, detail: str, hint: str = "") -> dict:
    return {"name": name, "state": state, "detail": detail, "hint": hint}


def firewall_status() -> dict:
    if proc.which("ufw"):
        r = proc.run(["ufw", "status"], timeout=4)
        if r.ok:
            active = "Status: active" in r.stdout
            return _check("Firewall (ufw)", "ok" if active else "warning",
                          "Active" if active else "Inactive",
                          "" if active else "Enable with: sudo ufw enable")
        if "root" in (r.stderr + r.error).lower():
            return _check("Firewall (ufw)", "unknown", "Status requires root privileges",
                          "Run 'sudo ufw status' in the terminal")
    if proc.which("firewall-cmd"):
        r = proc.run(["firewall-cmd", "--state"], timeout=4)
        if r.stdout.strip() == "running":
            return _check("Firewall (firewalld)", "ok", "Running")
    if proc.which("nft"):
        r = proc.run(["nft", "list", "ruleset"], timeout=4)
        if r.ok:
            has_rules = bool(r.stdout.strip())
            return _check("Firewall (nftables)", "ok" if has_rules else "warning",
                          "Ruleset loaded" if has_rules else "No rules loaded",
                          "" if has_rules else "Consider enabling ufw or an nftables policy")
        if "permission" in (r.stderr + r.error).lower() or "operation not permitted" in r.stderr.lower():
            return _check("Firewall (nftables)", "unknown", "Ruleset requires root privileges",
                          "Run 'sudo nft list ruleset' in the terminal")
    return _check("Firewall", "unknown", "No supported firewall tool found (ufw/firewalld/nftables)")


def listening_ports() -> list[dict]:
    out = []
    try:
        conns = psutil.net_connections(kind="inet")
    except (psutil.AccessDenied, PermissionError, OSError):
        return out
    seen = set()
    for c in conns:
        if c.status != psutil.CONN_LISTEN or not c.laddr:
            continue
        key = (c.laddr.ip, c.laddr.port)
        if key in seen:
            continue
        seen.add(key)
        name = None
        if c.pid:
            try:
                name = psutil.Process(c.pid).name()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                name = None
        out.append({"ip": c.laddr.ip, "port": c.laddr.port, "pid": c.pid, "process": name,
                    "exposed": c.laddr.ip not in ("127.0.0.1", "::1", "127.0.0.53", "127.0.0.54")})
    out.sort(key=lambda x: x["port"])
    return out


def exposed_services_check() -> dict:
    ports = listening_ports()
    exposed = [p for p in ports if p["exposed"]]
    if not ports and os.geteuid() != 0:
        return _check("Exposed services", "unknown", "Socket list may be incomplete without privileges")
    if not exposed:
        return _check("Exposed services", "ok", "No services listening on external interfaces")
    names = ", ".join(f"{p['port']}/{p['process'] or '?'}" for p in exposed[:6])
    return _check("Exposed services", "warning", f"{len(exposed)} listening: {names}",
                  "Close services you do not need")


def ssh_config_check() -> dict:
    cfg = Path("/etc/ssh/sshd_config")
    if not cfg.exists():
        return _check("SSH server", "ok", "OpenSSH server not installed")
    try:
        text = cfg.read_text(errors="replace")
    except PermissionError:
        return _check("SSH server", "unknown", "sshd_config not readable")
    root = re.search(r"^\s*PermitRootLogin\s+(\S+)", text, re.M | re.I)
    pwd = re.search(r"^\s*PasswordAuthentication\s+(\S+)", text, re.M | re.I)
    issues = []
    if root and root.group(1).lower() == "yes":
        issues.append("root login permitted")
    if pwd and pwd.group(1).lower() == "yes":
        issues.append("password auth enabled")
    if issues:
        return _check("SSH server", "warning", "; ".join(issues), "Harden /etc/ssh/sshd_config")
    return _check("SSH server", "ok", "No risky options set explicitly")


def mac_check() -> dict:
    aa = Path("/sys/module/apparmor/parameters/enabled")
    if aa.exists():
        try:
            on = aa.read_text().strip() == "Y"
        except OSError:
            on = False
        return _check("AppArmor", "ok" if on else "warning", "Enabled" if on else "Disabled")
    se = Path("/sys/fs/selinux/enforce")
    if se.exists():
        try:
            enforcing = se.read_text().strip() == "1"
        except OSError:
            enforcing = False
        return _check("SELinux", "ok" if enforcing else "warning", "Enforcing" if enforcing else "Permissive")
    return _check("Mandatory access control", "unknown", "Neither AppArmor nor SELinux detected")


def secure_boot_check() -> dict:
    efivars = list(Path("/sys/firmware/efi/efivars").glob("SecureBoot-*")) if Path("/sys/firmware/efi").exists() else []
    if not Path("/sys/firmware/efi").exists():
        return _check("Secure Boot", "unknown", "Legacy BIOS boot (no EFI)")
    if not efivars:
        return _check("Secure Boot", "unknown", "SecureBoot variable not readable")
    try:
        data = efivars[0].read_bytes()
        on = len(data) >= 5 and data[4] == 1
        return _check("Secure Boot", "ok" if on else "warning", "Enabled" if on else "Disabled")
    except OSError:
        return _check("Secure Boot", "unknown", "SecureBoot variable not readable")


def kernel_hardening_check() -> dict:
    checks = {
        "/proc/sys/kernel/kptr_restrict": ("1", "kptr_restrict"),
        "/proc/sys/kernel/dmesg_restrict": ("1", "dmesg_restrict"),
        "/proc/sys/kernel/randomize_va_space": ("2", "ASLR"),
    }
    weak = []
    for path, (want, label) in checks.items():
        try:
            val = Path(path).read_text().strip()
        except OSError:
            continue
        if val < want:
            weak.append(label)
    if weak:
        return _check("Kernel hardening", "warning", "Weak: " + ", ".join(weak),
                      "Review sysctl settings")
    return _check("Kernel hardening", "ok", "ASLR, kptr_restrict and dmesg_restrict set")


def updates_check() -> dict:
    stamp = Path("/var/lib/apt/periodic/update-success-stamp")
    lists = Path("/var/lib/apt/lists")
    import time
    ref = stamp if stamp.exists() else (lists if lists.exists() else None)
    if ref is None:
        return _check("Package index", "unknown", "APT not found")
    age_days = (time.time() - ref.stat().st_mtime) / 86400
    if age_days > 14:
        return _check("Package index", "warning", f"Last refreshed {age_days:.0f} days ago",
                      "sudo apt update && sudo apt upgrade")
    return _check("Package index", "ok", f"Refreshed {age_days:.1f} days ago")


def run_all_checks() -> list[dict]:
    return [firewall_status(), exposed_services_check(), mac_check(), ssh_config_check(),
            kernel_hardening_check(), secure_boot_check(), updates_check()]


def overall_state(checks: list[dict]) -> str:
    states = {c["state"] for c in checks}
    if "critical" in states:
        return "critical"
    if "warning" in states:
        return "warning"
    if states <= {"unknown"}:
        return "unknown"
    return "ok"


def recent_auth_events(limit: int = 50) -> list[dict]:
    """Read recent authentication-related journal entries (read-only)."""
    r = proc.run(["journalctl", "--no-pager", "-o", "short-iso", "-n", str(int(limit)),
                  "-t", "sudo", "-t", "sshd", "-t", "login", "-t", "polkitd", "-t", "su"], timeout=6)
    lines = r.stdout.splitlines() if r.ok else []
    out = []
    for line in lines:
        if line.startswith("--"):
            continue
        sev = "warning" if re.search(r"fail|invalid|denied|incorrect", line, re.I) else "info"
        out.append({"severity": sev, "line": line[:400]})
    return out

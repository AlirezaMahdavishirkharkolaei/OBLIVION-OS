"""Approved, read-only tool adapters the assistant may call automatically."""
from __future__ import annotations

import re
import time

from ..monitoring import system_monitor as sm
from ..networking import network_info as ni
from ..security import security_status as ss
from ..security import pentest
from ..utils import proc
from ..files.file_service import human_size


def _rate(bps):
    return "N/A" if bps is None else f"{human_size(bps)}/s"


def system_summary(snapshot: dict | None = None) -> str:
    s = snapshot or sm.LiveSampler().sample().to_dict()
    hw = sm.hardware_info()
    temp = s.get("cpu_temp_c")
    gpu = s.get("gpu_temp_c")
    up = s.get("uptime_s") or 0
    lines = [
        f"Host {hw['hostname']} - {hw['os']} (kernel {hw['kernel']}, {hw['arch']})",
        f"CPU: {s['cpu_percent']:.0f}% across {hw['cpu_cores_logical']} threads" if s.get("cpu_percent") is not None else "CPU: N/A",
        f"Memory: {s['mem_percent']:.0f}% used of {human_size(s['mem_total'])}" if s.get("mem_percent") is not None else "Memory: N/A",
        f"Root disk: {s['disk_percent']:.0f}% used" if s.get("disk_percent") is not None else "Root disk: N/A",
        f"CPU temp: {temp:.0f} C" if temp is not None else "CPU temp: N/A (no sensor exposed)",
        f"GPU temp: {gpu:.0f} C" if gpu is not None else "GPU temp: N/A (no sensor exposed)",
        f"Processes: {s.get('process_count')}",
        f"Uptime: {int(up // 3600)}h {int(up % 3600 // 60)}m",
        f"Health score: {s.get('health')}/100 - " + "; ".join(s.get("health_reasons") or []),
    ]
    if s.get("source") == "simulation":
        lines.insert(0, "[SIMULATION MODE - values are synthetic]")
    return "\n".join(lines)


def network_summary() -> str:
    st = ni.connection_status()
    lines = [f"Connected: {'yes' if st['connected'] else 'no'}"]
    gw = st.get("gateway")
    lines.append(f"Default gateway: {gw['gateway']} via {gw['dev']}" if gw else "Default gateway: none")
    dns = ni.dns_servers()
    lines.append("DNS: " + (", ".join(dns) if dns else "none configured"))
    for i in ni.interfaces():
        if i["kind"] == "loopback":
            continue
        lines.append(f"- {i['name']} ({i['kind']}, {'up' if i['up'] else 'down'}): "
                     f"{', '.join(i['ipv4']) or 'no IPv4'}")
    return "\n".join(lines)


def process_summary(n: int = 8) -> str:
    procs = sm.top_processes(n)
    return "Top processes by CPU:\n" + "\n".join(
        f"- {p['name']} (pid {p['pid']}, {p['user']}): CPU {p['cpu']}%, MEM {p['mem']}%" for p in procs)


def security_summary() -> str:
    checks = ss.run_all_checks()
    lines = [f"Overall posture: {ss.overall_state(checks).upper()}"]
    for c in checks:
        lines.append(f"- [{c['state'].upper()}] {c['name']}: {c['detail']}" + (f" -> {c['hint']}" if c['hint'] else ""))
    return "\n".join(lines)


def tools_inventory() -> str:
    lines = ["Security tools detected on this system:"]
    for t in pentest.detect_tools():
        lines.append(f"- {t['name']}: {'installed' if t['path'] else 'not installed - ' + t['install_hint']}")
    return "\n".join(lines)


_CMD_RE = re.compile(r"^[A-Za-z0-9._+-]{1,40}$")


def explain_command(cmd: str) -> str:
    name = (cmd or "").strip().split()[0] if cmd.strip() else ""
    if not _CMD_RE.match(name):
        return "Please give a single command name, e.g. 'explain ss'."
    r = proc.run(["whatis", name], timeout=4)
    summary = r.stdout.strip() if r.ok and r.stdout.strip() else None
    builtin = BUILTIN_HELP.get(name)
    parts = []
    if summary:
        parts.append(summary)
    if builtin:
        parts.append(builtin)
    if not parts:
        return f"No local manual entry found for '{name}'. Try 'man {name}' or '{name} --help' in the terminal."
    return "\n".join(parts)


BUILTIN_HELP = {
    "ls": "List directory contents. Common: ls -la (all files, long format), ls -lh (human sizes).",
    "ss": "Socket statistics. 'ss -tulpn' lists listening TCP/UDP sockets with processes (root shows all PIDs).",
    "ip": "iproute2. 'ip a' addresses, 'ip r' routes, 'ip neigh' ARP/neighbour table.",
    "nmap": "Network mapper. Only scan systems you are authorized to test. Use the Penetration Testing workspace, which records authorization.",
    "grep": "Search text by pattern. 'grep -rni pattern dir' searches recursively, case-insensitive with line numbers.",
    "journalctl": "Query the systemd journal. 'journalctl -p warning -b' shows warnings since boot.",
    "ufw": "Uncomplicated Firewall. 'sudo ufw status verbose', 'sudo ufw enable', 'sudo ufw allow 22/tcp'.",
    "sha256sum": "Compute SHA-256 digests. 'sha256sum file' - use to verify ISO downloads and evidence integrity.",
    "chmod": "Change file mode bits. 'chmod 600 file' = owner read/write only.",
    "ps": "Process snapshot. 'ps aux --sort=-%cpu | head' shows top CPU consumers.",
    "tcpdump": "Command-line packet capture. 'sudo tcpdump -i eth0 -n' (needs root).",
    "dd": "Low-level copy. DANGEROUS when pointed at a disk: always double-check of=/dev/... before running.",
}


def recommend_defense(security_text: str | None = None) -> str:
    text = security_text or security_summary()
    recs = []
    if "Firewall" in text and ("WARNING" in text.split("Firewall")[0][-12:] or "Inactive" in text or "No rules" in text):
        recs.append("Enable a default-deny inbound firewall: sudo ufw default deny incoming && sudo ufw enable")
    if "Exposed services" in text and "[WARNING] Exposed" in text:
        recs.append("Review externally listening services (ss -tulpn) and stop the ones you do not need.")
    if "[WARNING] SSH" in text:
        recs.append("Set 'PermitRootLogin no' and 'PasswordAuthentication no' in /etc/ssh/sshd_config.")
    if "[WARNING] Package index" in text:
        recs.append("Refresh and apply updates: sudo apt update && sudo apt upgrade")
    if "[WARNING] Kernel hardening" in text:
        recs.append("Harden sysctl: kernel.kptr_restrict=1, kernel.dmesg_restrict=1, kernel.randomize_va_space=2")
    recs.append("On a Live USB, use encrypted persistence for any data you keep (see docs/LIVE_USB.md).")
    return "Recommended defensive actions:\n" + "\n".join(f"{i}. {r}" for i, r in enumerate(recs, 1))


def now_text() -> str:
    return time.strftime("%A %d %B %Y, %H:%M:%S")

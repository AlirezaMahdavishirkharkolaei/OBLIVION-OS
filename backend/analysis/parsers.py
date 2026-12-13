"""Structured parsing of tool output: Nmap XML, Nikto text, capture files and the journal.

Every parser returns plain dicts/lists (JSON-serialisable) so results can be
stored, ranked, reported and given to the language model as context.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET

from ..utils import proc


# ------------------------------------------------------------------ nmap
def parse_nmap_xml(xml_text: str) -> dict:
    """Hosts, open ports and service/version/CPE data from `nmap -oX` output."""
    hosts = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return {"hosts": [], "error": "invalid nmap XML"}
    for h in root.findall("host"):
        status = h.find("status")
        if status is not None and status.get("state") != "up":
            continue
        addr = next((a.get("addr") for a in h.findall("address") if a.get("addrtype") in ("ipv4", "ipv6")), None)
        mac = next((a.get("addr") for a in h.findall("address") if a.get("addrtype") == "mac"), None)
        names = [n.get("name") for n in h.findall("hostnames/hostname") if n.get("name")]
        ports = []
        for p in h.findall("ports/port"):
            st = p.find("state")
            if st is None or st.get("state") not in ("open", "open|filtered"):
                continue
            svc = p.find("service")
            sd = svc.attrib if svc is not None else {}
            ports.append({
                "port": int(p.get("portid")), "proto": p.get("protocol"), "state": st.get("state"),
                "service": sd.get("name", ""), "product": sd.get("product", ""), "version": sd.get("version", ""),
                "extrainfo": sd.get("extrainfo", ""), "tunnel": sd.get("tunnel", ""),
                "cpe": [c.text for c in (svc.findall("cpe") if svc is not None else []) if c.text],
                "scripts": {s.get("id"): s.get("output", "")[:2000] for s in p.findall("script")},
            })
        osm = h.find("os/osmatch")
        hosts.append({"address": addr, "mac": mac, "hostnames": names, "ports": ports,
                      "os": osm.get("name") if osm is not None else ""})
    return {"hosts": hosts, "host_count": len(hosts),
            "open_ports": sum(len(h["ports"]) for h in hosts)}


# ------------------------------------------------------------------ nikto
_NIKTO_ITEM = re.compile(r"^\+\s+(?:\[(\d+)\]\s+)?(?:(GET|POST|HEAD|OPTIONS)\s+)?(/\S*)?:?\s*(.+)$")
_NIKTO_SKIP = re.compile(r"^\+\s+(Target |Start Time|End Time|Server:|\d+ host\(s\) tested|\d+ requests|Scan terminated|"
                         r"No CGI Directories)", re.I)


def parse_nikto_text(output: str) -> dict:
    """Findings from Nikto's text output (works with every Nikto version)."""
    target, server, findings = "", "", []
    for line in output.splitlines():
        line = line.rstrip()
        m = re.match(r"^\+\s+Target (?:IP|Hostname):\s+(\S+)", line)
        if m and not target:
            target = m.group(1)
        m = re.match(r"^\+\s+Server:\s+(.+)", line)
        if m:
            server = m.group(1).strip()
        if not line.startswith("+ ") or _NIKTO_SKIP.match(line):
            continue
        m = _NIKTO_ITEM.match(line)
        if not m:
            continue
        msg = m.group(4).strip()
        osvdb = m.group(1)
        sev = "medium"
        low = msg.lower()
        if re.search(r"header is not (set|present)|x-frame-options|x-content-type|strict-transport|"
                     r"uncommon header|etag|allowed http methods|cookie .* without", low):
            sev = "low"
        if re.search(r"remote code|command execution|sql injection|directory traversal|backdoor|default (password|credentials)|"
                     r"phpmyadmin|admin login|shell|xss|cross.site", low):
            sev = "high"
        if re.search(r"outdated|appears to be outdated|vulnerable|cve-\d{4}", low):
            sev = "high" if sev != "low" else "medium"
        findings.append({"path": m.group(3) or "/", "message": msg, "osvdb": osvdb, "severity": sev,
                         "cves": sorted(set(re.findall(r"CVE-\d{4}-\d{4,7}", msg, re.I)))})
    return {"target": target, "server": server, "findings": findings}


# ------------------------------------------------------------------ captures
_CLEARTEXT = {"telnet": "Telnet", "ftp": "FTP", "pop": "POP3", "imap": "IMAP", "http.authbasic": "HTTP Basic auth",
              "snmp": "SNMP", "tftp": "TFTP"}


def parse_tshark_conversations(text: str) -> list[dict]:
    """Rows of `tshark -q -z conv,ip` output."""
    rows = []
    for line in text.splitlines():
        m = re.match(r"^(\S+)\s+<->\s+(\S+)\s+(\d+)\s+(\S+\s*\S*)\s+(\d+)\s+(\S+\s*\S*)\s+(\d+)\s+(\S+\s*\S*)", line.strip())
        if m:
            rows.append({"a": m.group(1), "b": m.group(2), "frames": int(m.group(3)) + int(m.group(5)),
                         "total_frames": int(m.group(7)), "bytes": m.group(8).strip()})
    return rows


def analyze_pcap(path: str) -> dict:
    """Protocols, top conversations and cleartext credentials-capable protocols in a capture."""
    if not proc.which("tshark"):
        return {"error": "tshark is not installed", "path": path}
    conv = proc.run(["tshark", "-r", path, "-q", "-z", "conv,ip"], timeout=180)
    phs = proc.run(["tshark", "-r", path, "-q", "-z", "io,phs"], timeout=180)
    cleartext = {}
    for flt, label in _CLEARTEXT.items():
        r = proc.run(["tshark", "-r", path, "-Y", flt, "-T", "fields", "-e", "frame.number"], timeout=180)
        n = len([x for x in r.stdout.splitlines() if x.strip()]) if r.ok else 0
        if n:
            cleartext[label] = n
    protocols = sorted(set(re.findall(r"^\s*([a-z0-9_.-]+)\s+frames:", phs.stdout, re.M)))
    return {"path": path, "conversations": parse_tshark_conversations(conv.stdout)[:50],
            "protocols": protocols, "cleartext": cleartext, "error": "" if conv.ok else conv.stderr[-300:]}


def parse_suricata_eve(eve_text: str) -> list[dict]:
    alerts = []
    for line in eve_text.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("event_type") != "alert":
            continue
        a = ev.get("alert", {})
        alerts.append({"signature": a.get("signature", ""), "category": a.get("category", ""),
                       "priority": a.get("severity", 3), "src": ev.get("src_ip"), "dest": ev.get("dest_ip"),
                       "dest_port": ev.get("dest_port"), "proto": ev.get("proto")})
    return alerts


# ------------------------------------------------------------------ journal
_JOURNAL_RULES = [
    ("auth_failure", "high", re.compile(r"authentication failure|Failed password|Invalid user|FAILED LOGIN", re.I)),
    ("sudo_failure", "high", re.compile(r"sudo: .*(incorrect password|NOT in sudoers|authentication failure)", re.I)),
    ("segfault", "medium", re.compile(r"segfault at|general protection", re.I)),
    ("oom", "medium", re.compile(r"Out of memory|oom-kill", re.I)),
    ("service_failed", "medium", re.compile(r"Failed to start|entered failed state|Main process exited, code=", re.I)),
    ("firewall_block", "low", re.compile(r"\[UFW BLOCK\]|nft.*drop", re.I)),
    ("usb", "low", re.compile(r"New USB device found", re.I)),
]


def parse_journal_json(lines: str) -> dict:
    counts, samples = {}, {}
    for line in lines.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        msg = e.get("MESSAGE")
        if isinstance(msg, list):
            msg = bytes(msg).decode(errors="replace")
        msg = str(msg or "")
        for name, sev, rx in _JOURNAL_RULES:
            if rx.search(msg):
                counts[name] = counts.get(name, 0) + 1
                samples.setdefault(name, []).append(f"{e.get('SYSLOG_IDENTIFIER', '')}: {msg[:200]}")
    return {"counts": counts, "samples": {k: v[:5] for k, v in samples.items()},
            "severity": {n: s for n, s, _ in _JOURNAL_RULES}}


def read_journal(since: str = "-24h", max_lines: int = 5000) -> dict:
    r = proc.run(["journalctl", "-o", "json", "--no-pager", "-q", "-p", "notice", "--since", since,
                  "-n", str(max_lines)], timeout=30)
    if not r.ok and not r.stdout:
        return {"counts": {}, "samples": {}, "severity": {}, "error": "journal not readable (add your user to systemd-journal or adm)"}
    return parse_journal_json(r.stdout)

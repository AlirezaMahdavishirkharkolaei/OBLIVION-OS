"""Risk analysis: turn parsed tool output into ranked findings with defensive advice.

Scoring (0-10, CVSS-like):
  * a service's own risk (cleartext protocols, remote admin, databases exposed)
  * the highest CVSS score among possibly matching CVEs from the offline database
  * Nikto findings, Suricata alerts, journal anomalies and cleartext traffic
Severity buckets follow CVSS: critical >= 9, high >= 7, medium >= 4, low > 0.
The analysis only reads and suggests; it never changes the system.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field, asdict

from .cve import CveDB, clean_version

# service name -> (base score, why, recommendation)
SERVICE_RISK = {
    "telnet": (8.0, "Telnet sends credentials in cleartext", "Disable Telnet and use SSH instead."),
    "ftp": (6.0, "FTP sends credentials in cleartext", "Replace FTP with SFTP/FTPS, or restrict it to trusted hosts."),
    "tftp": (6.5, "TFTP has no authentication", "Disable TFTP or restrict it to the provisioning network."),
    "rlogin": (8.0, "rlogin/rsh trust is easily abused", "Disable r-services."),
    "login": (8.0, "rlogin/rsh trust is easily abused", "Disable r-services."),
    "shell": (8.0, "rsh allows unauthenticated command execution with host trust", "Disable r-services."),
    "microsoft-ds": (6.5, "SMB exposed", "Block SMB (445) at the perimeter; require SMB signing; disable SMBv1."),
    "netbios-ssn": (6.0, "NetBIOS/SMB exposed", "Block NetBIOS (139) outside the LAN."),
    "ms-wbt-server": (6.5, "Remote Desktop exposed", "Put RDP behind a VPN, enable NLA and account lockout."),
    "vnc": (7.0, "VNC exposed; often weak or no password", "Tunnel VNC over SSH/VPN and set a strong password."),
    "snmp": (6.0, "SNMP may leak configuration with default communities", "Use SNMPv3 or change community strings; restrict access."),
    "mysql": (5.5, "Database port reachable from the network", "Bind the database to localhost or firewall it."),
    "postgresql": (5.5, "Database port reachable from the network", "Bind the database to localhost or firewall it."),
    "ms-sql-s": (6.0, "Database port reachable from the network", "Firewall MSSQL; disable the sa account."),
    "mongodb": (7.0, "MongoDB is often exposed without authentication", "Enable authentication and bind to localhost."),
    "redis": (7.0, "Redis is often exposed without authentication", "Set requirepass/ACLs, enable protected-mode, bind to localhost."),
    "elasticsearch": (6.5, "Search cluster reachable from the network", "Enable security features and restrict access."),
    "http": (3.0, "Web service", "Keep the web server updated; serve over HTTPS."),
    "http-proxy": (4.0, "HTTP proxy reachable", "Restrict who can use the proxy."),
    "https": (2.0, "Web service (TLS)", "Check the TLS configuration (sslscan / testssl.sh)."),
    "ssh": (2.5, "Remote administration", "Use key authentication, disable root and password login, rate-limit."),
    "smtp": (3.5, "Mail server", "Make sure it is not an open relay; enable STARTTLS."),
    "domain": (3.0, "DNS server", "Disable recursion for untrusted clients; restrict zone transfers."),
    "rpcbind": (4.5, "RPC portmapper exposed", "Firewall rpcbind (111) unless NFS is needed."),
    "nfs": (6.0, "NFS exports reachable", "Restrict exports to specific hosts; avoid no_root_squash."),
    "x11": (7.0, "X11 display reachable over the network", "Disable TCP listening for X (-nolisten tcp)."),
    "ipp": (3.0, "Printing service", "Restrict CUPS to the local network."),
    "upnp": (5.0, "UPnP can open firewall ports", "Disable UPnP on the router/host."),
}

JOURNAL_RISK = {"auth_failure": (6.0, "Repeated authentication failures (possible brute force)",
                                 "Enable fail2ban, use key-based SSH, review source addresses."),
                "sudo_failure": (6.5, "Failed sudo attempts", "Check who tried to use sudo and why."),
                "segfault": (3.5, "Programs crashing (segfaults)", "Update the crashing software; check for exploitation attempts."),
                "oom": (3.0, "Out-of-memory kills", "Investigate memory use; may indicate a runaway or malicious process."),
                "service_failed": (3.0, "Services failing", "Check 'systemctl --failed' and the service logs."),
                "firewall_block": (2.0, "Firewall blocking traffic", "Review blocked sources for scanning activity."),
                "usb": (1.0, "USB devices attached", "Confirm the devices are expected.")}


def severity(score: float) -> str:
    return "critical" if score >= 9 else "high" if score >= 7 else "medium" if score >= 4 else "low" if score > 0 else "info"


@dataclass
class Finding:
    title: str
    asset: str
    score: float
    category: str                       # service | web | ids | traffic | system
    evidence: str = ""
    recommendation: str = ""
    cves: list = field(default_factory=list)
    source: str = ""

    @property
    def severity(self) -> str:
        return severity(self.score)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["severity"] = self.severity
        d["score"] = round(self.score, 1)
        return d


def _service_findings(nmap: dict, db: CveDB) -> list[Finding]:
    out = []
    for h in nmap.get("hosts", []):
        host = h.get("address") or "?"
        for p in h.get("ports", []):
            svc = p.get("service", "")
            asset = f"{host}:{p['port']}/{p['proto']}"
            label = " ".join(x for x in (p.get("product"), clean_version(p.get("version", ""))) if x) or svc or "unknown"
            base, why, rec = SERVICE_RISK.get(svc, (2.0, "Open service", "Close the port if the service is not needed."))
            if p.get("tunnel") == "ssl" and svc in ("http", "imap", "pop3", "smtp"):
                base = max(1.5, base - 1.5)
            cves = db.lookup_service(p) if db.available else []
            top = max((c["score"] or 0 for c in cves), default=0)
            score = max(base, top)
            title = f"{label} on port {p['port']}"
            if cves:
                title += f" - {len(cves)} possible CVE(s), worst {cves[0]['id']} (CVSS {cves[0]['score']})"
                rec = (f"Update {p.get('product') or svc} to a version that fixes {cves[0]['id']}"
                       f"{' and the other listed CVEs' if len(cves) > 1 else ''}; "
                       "check the vendor/distribution advisory (backports may already include the fix). " + rec)
            else:
                title += f" - {why.lower()}"
            out.append(Finding(title, asset, score, "service", evidence=f"{svc} {p.get('product','')} {p.get('version','')}".strip(),
                               recommendation=rec, cves=cves[:10], source="nmap"))
    return out


def _nikto_findings(nikto: dict) -> list[Finding]:
    sc = {"high": 7.0, "medium": 5.0, "low": 2.5}
    out = []
    for f in nikto.get("findings", []):
        rec = ("Review and fix the reported issue on the web server; remove sample/backup files, "
               "set security headers, and update outdated software.")
        out.append(Finding(f["message"][:160], f"{nikto.get('target') or 'web'}{f['path']}", sc.get(f["severity"], 4.0),
                           "web", evidence=f["message"], recommendation=rec,
                           cves=[{"id": c, "score": None, "summary": ""} for c in f.get("cves", [])], source="nikto"))
    return out


def _ids_findings(alerts: list[dict]) -> list[Finding]:
    groups: dict[str, list[dict]] = {}
    for a in alerts:
        groups.setdefault(a["signature"], []).append(a)
    out = []
    for sig, items in groups.items():
        pr = min(int(i.get("priority") or 3) for i in items)
        score = {1: 8.0, 2: 6.0}.get(pr, 4.0)
        srcs = sorted({str(i.get("src")) for i in items})[:5]
        out.append(Finding(f"IDS alert: {sig} ({len(items)}x)", ", ".join(srcs), score, "ids",
                           evidence=items[0].get("category", ""), source="suricata",
                           recommendation="Investigate the source hosts; block them if the traffic is malicious."))
    return out


def _traffic_findings(pcap: dict) -> list[Finding]:
    out = []
    for proto, n in (pcap.get("cleartext") or {}).items():
        out.append(Finding(f"Cleartext {proto} traffic seen ({n} packets)", pcap.get("path", "capture"), 6.0, "traffic",
                           recommendation=f"Replace {proto} with an encrypted alternative; credentials may be exposed.",
                           source="tshark"))
    return out


def _journal_findings(journal: dict) -> list[Finding]:
    out = []
    for name, n in (journal.get("counts") or {}).items():
        base, why, rec = JOURNAL_RISK.get(name, (2.0, name, "Review the log entries."))
        score = base + (1.0 if n >= 20 and name in ("auth_failure", "sudo_failure") else 0)
        out.append(Finding(f"{why} ({n} events)", "this system", score, "system",
                           evidence="\n".join(journal.get("samples", {}).get(name, [])[:3]), recommendation=rec,
                           source="journal"))
    return out


def _wifi_findings(wifi: dict) -> list[Finding]:
    """Findings from a passive Wi-Fi survey: encryption, signal, (optional) WPS."""
    out = []
    for n in wifi.get("networks", []):
        ssid, bssid = n.get("ssid", "?"), n.get("bssid", "")
        sec = n.get("security", "?")
        asset = f"{ssid} [{bssid}]"
        if n.get("open"):
            out.append(Finding(f"Open Wi-Fi network (no encryption): {ssid}", asset, 8.5, "wireless",
                               evidence=f"BSSID {bssid}, channel {n.get('channel')}",
                               recommendation="Enable WPA2 or WPA3 with a strong passphrase; never run an open network you own.",
                               source="wifi"))
        elif sec == "WEP":
            out.append(Finding(f"WEP Wi-Fi network (broken encryption): {ssid}", asset, 8.0, "wireless",
                               recommendation="WEP is trivially cracked. Switch the router to WPA2/WPA3.", source="wifi"))
        elif sec == "WPA":
            out.append(Finding(f"Legacy WPA (TKIP) network: {ssid}", asset, 5.5, "wireless",
                               recommendation="Move to WPA2-AES or WPA3.", source="wifi"))
        elif sec == "WPA2" and n.get("wps"):
            out.append(Finding(f"WPS enabled on {ssid}", asset, 6.0, "wireless",
                               recommendation="Disable WPS on the router; the PIN can be brute-forced.", source="wifi"))
        if n.get("active") and sec in ("WPA2", "WPA3"):
            out.append(Finding(f"Your network uses {sec}: {ssid}", asset, 1.0, "wireless",
                               recommendation=("Good. " if sec == "WPA3" else "Consider WPA3 if your devices support it. ")
                               + "Use a long, unique passphrase and keep router firmware updated.", source="wifi"))
    return out


def analyze(nmap: dict | None = None, nikto: dict | None = None, alerts: list | None = None,
            pcap: dict | None = None, journal: dict | None = None, wifi: dict | None = None,
            db: CveDB | None = None) -> dict:
    db = db or CveDB()
    findings: list[Finding] = []
    if wifi and wifi.get("networks"):
        findings += _wifi_findings(wifi)
    if nmap:
        findings += _service_findings(nmap, db)
    if nikto:
        findings += _nikto_findings(nikto)
    if alerts:
        findings += _ids_findings(alerts)
    if pcap:
        findings += _traffic_findings(pcap)
    if journal:
        findings += _journal_findings(journal)
    findings.sort(key=lambda f: f.score, reverse=True)
    items = [f.to_dict() for f in findings]
    counts = {s: sum(1 for f in items if f["severity"] == s) for s in ("critical", "high", "medium", "low", "info")}
    overall = next((s for s in ("critical", "high", "medium", "low") if counts[s]), "info")
    hosts = sorted({h.get("address") for h in (nmap or {}).get("hosts", []) if h.get("address")})
    return {"generated": time.strftime("%Y-%m-%d %H:%M"), "findings": items, "counts": counts, "overall": overall,
            "hosts": hosts, "cve_db": db.info(), "summary": executive_summary(items, counts, overall, hosts)}


def executive_summary(items: list[dict], counts: dict, overall: str, hosts: list) -> str:
    if not items:
        return "No findings in the analysed data. This does not prove the systems are secure; it reflects only what was scanned."
    parts = [f"Overall risk: {overall.upper()}. {len(items)} finding(s)"
             + (f" across {len(hosts)} host(s)" if hosts else "") + ": "
             + ", ".join(f"{n} {s}" for s, n in counts.items() if n) + "."]
    top = items[0]
    parts.append(f"Most urgent: {top['title']} at {top['asset']} ({top['severity']}, score {top['score']}). "
                 f"Recommended: {top['recommendation']}")
    cve_n = sum(len(f.get("cves") or []) for f in items)
    if cve_n:
        parts.append(f"{cve_n} possible CVE match(es) by version; confirm against vendor advisories, since "
                     "distribution backports can fix issues without changing version numbers.")
    return " ".join(parts)


def answer_question(analysis: dict, question: str) -> str:
    """Deterministic answers about results (used offline and as LLM context)."""
    items = analysis.get("findings") or []
    if not items:
        return "There are no analysed results yet. Run a scan or add a capture/logs in Risk Analysis, then ask again."
    q = (question or "").lower()
    if any(w in q for w in ("how many", "count", "چند")):
        c = analysis["counts"]
        return "Findings by severity: " + ", ".join(f"{k} {v}" for k, v in c.items() if v)
    top = items[:3] if any(w in q for w in ("top", "worst three", "سه")) else items[:1]
    lines = []
    for f in top:
        cves = ", ".join(c["id"] for c in (f.get("cves") or [])[:3])
        lines.append(f"- [{f['severity'].upper()} {f['score']}] {f['title']} ({f['asset']})"
                     + (f"\n  CVEs: {cves}" if cves else "") + f"\n  Fix: {f['recommendation']}")
    return ("The most dangerous issue" + ("s are" if len(top) > 1 else " is") + ":\n" + "\n".join(lines))


def llm_context(analysis: dict, n: int = 12) -> str:
    """Compact text of the top findings for the language model."""
    if not analysis or not analysis.get("findings"):
        return "No analysis results available."
    lines = [analysis["summary"], "", "Top findings (ranked):"]
    for i, f in enumerate(analysis["findings"][:n], 1):
        cves = ", ".join(f"{c['id']}({c.get('score')})" for c in (f.get("cves") or [])[:4])
        lines.append(f"{i}. [{f['severity']} {f['score']}] {f['title']} | asset {f['asset']} | fix: {f['recommendation']}"
                     + (f" | CVEs: {cves}" if cves else ""))
    return "\n".join(lines)

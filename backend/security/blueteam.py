"""Blue-team (defensive) toolkit.

Jobs are fixed argument templates. The only user values inserted are a
validated local path (to scan or analyse) and a rules file. Everything here is
local and read-only: it inspects this machine or files you choose. Jobs that
need root are never run by the app; their exact command is handed to the
terminal for you to review and run with sudo.
"""
from __future__ import annotations

import os
import re
import tempfile
from dataclasses import dataclass, asdict, field
from pathlib import Path

from ..core import paths
from ..utils import proc

BUNDLED_YARA = paths.PROJECT_ROOT / "config" / "yara" / "nyxor-basic.yar"


@dataclass
class BlueTool:
    id: str
    name: str
    binary: list[str]
    category: str               # audit | malware | integrity | ids | network | logs | forensics
    description: str
    path: str | None = None

    def detect(self) -> "BlueTool":
        self.path = next((proc.which(b) for b in self.binary if proc.which(b)), None)
        return self


TOOLS = [
    BlueTool("lynis", "Lynis", ["lynis"], "audit", "Security auditing and hardening advice"),
    BlueTool("clamav", "ClamAV", ["clamscan"], "malware", "Antivirus scanner for files and folders"),
    BlueTool("yara", "YARA", ["yara"], "malware", "Pattern matching for malware research and hunting"),
    BlueTool("rkhunter", "rkhunter", ["rkhunter"], "integrity", "Rootkit, backdoor and local exploit checks"),
    BlueTool("chkrootkit", "chkrootkit", ["chkrootkit"], "integrity", "Checks for signs of rootkits"),
    BlueTool("aide", "AIDE", ["aide"], "integrity", "File integrity monitoring database"),
    BlueTool("suricata", "Suricata", ["suricata"], "ids", "Network IDS/IPS; analyses captures offline"),
    BlueTool("tshark", "TShark", ["tshark"], "network", "Command-line packet analysis"),
    BlueTool("auditd", "Linux audit", ["ausearch", "auditctl"], "logs", "Kernel audit trail queries"),
    BlueTool("fail2ban", "Fail2ban", ["fail2ban-client"], "network", "Bans hosts that brute-force services"),
    BlueTool("ufw", "UFW firewall", ["ufw"], "network", "Host firewall management"),
    BlueTool("sleuthkit", "The Sleuth Kit", ["fls", "mmls"], "forensics", "Filesystem forensic analysis"),
]


@dataclass
class Job:
    id: str
    tool: str
    name: str
    description: str
    args: list[str]             # placeholders: {path} {rules} {outdir}
    needs_root: bool = False
    input_kind: str = ""        # "" | path | pcap
    timeout_s: int = 900
    notes: str = ""


JOBS = [
    Job("lynis-audit", "lynis", "System security audit (unprivileged)",
        "Lynis audit of this system without root; lists warnings and hardening suggestions.",
        ["lynis", "audit", "system", "--pentest", "--quick", "--no-colors"], timeout_s=600),
    Job("clamav-scan", "clamav", "Malware scan of a folder or file",
        "Recursive ClamAV scan; only infected files are listed.",
        ["clamscan", "-r", "-i", "--max-filesize=200M", "{path}"], input_kind="path", timeout_s=3600,
        notes="Needs a signature database: run 'sudo freshclam' once while online."),
    Job("yara-scan", "yara", "YARA rule scan",
        "Scan files with the bundled NYXOR starter rules (or your own .yar file).",
        ["yara", "-r", "-w", "{rules}", "{path}"], input_kind="path", timeout_s=1800),
    Job("suricata-pcap", "suricata", "IDS analysis of a capture file",
        "Run Suricata over a .pcap/.pcapng file and list the alerts it raises.",
        ["suricata", "-r", "{path}", "-l", "{outdir}", "-k", "none", "--runmode", "single"],
        input_kind="pcap", timeout_s=1800),
    Job("tshark-summary", "tshark", "Capture file summary",
        "Protocol hierarchy and top conversations of a capture file.",
        ["tshark", "-r", "{path}", "-q", "-z", "io,phs", "-z", "conv,ip"], input_kind="pcap", timeout_s=600),
    Job("rkhunter-check", "rkhunter", "Rootkit hunt", "rkhunter full check (needs root).",
        ["sudo", "rkhunter", "--check", "--sk", "--rwo"], needs_root=True),
    Job("chkrootkit", "chkrootkit", "Rootkit signature check", "chkrootkit quiet mode (needs root).",
        ["sudo", "chkrootkit", "-q"], needs_root=True),
    Job("aide-init", "aide", "Create integrity baseline", "Initialise the AIDE database (needs root).",
        ["sudo", "aideinit"], needs_root=True),
    Job("audit-failed-logins", "auditd", "Failed logins in the audit log", "Audit events for failed authentications (needs root).",
        ["sudo", "ausearch", "-m", "USER_AUTH,USER_LOGIN", "--success", "no", "-i"], needs_root=True),
    Job("fail2ban-status", "fail2ban", "Fail2ban jail status", "Show active jails and banned hosts (needs root).",
        ["sudo", "fail2ban-client", "status"], needs_root=True),
]


def detect_tools() -> list[dict]:
    return [asdict(t.detect()) for t in TOOLS]


def get_job(job_id: str) -> Job | None:
    return next((j for j in JOBS if j.id == job_id), None)


def jobs() -> list[dict]:
    installed = {t["id"]: bool(t["path"]) for t in detect_tools()}
    return [{**asdict(j), "installed": installed.get(j.tool, False),
             "command": " ".join(j.args)} for j in JOBS]


def _check_path(p: str, kind: str) -> tuple[bool, str]:
    if not p or p.startswith("-") or "\n" in p:
        return False, "Choose a file or folder"
    real = os.path.realpath(os.path.expanduser(p))
    if not os.path.exists(real):
        return False, f"{p} does not exist"
    if kind == "pcap":
        if not os.path.isfile(real):
            return False, "Choose a capture file (.pcap / .pcapng)"
        if not re.search(r"\.(pcap|pcapng|cap)$", real, re.I):
            return False, "Capture files end in .pcap, .pcapng or .cap"
    return True, real


def build(job_id: str, path: str = "", rules: str = "") -> tuple[bool, list[str] | str, str]:
    """Validate and return (ok, argv or error, output dir)."""
    job = get_job(job_id)
    if not job:
        return False, "Unknown job", ""
    if job.needs_root:
        return False, "This check needs root. Use 'To terminal' and run it there with sudo.", ""
    tool = next(t for t in TOOLS if t.id == job.tool).detect()
    if not tool.path:
        return False, f"{tool.name} is not installed", ""
    norm = ""
    if job.input_kind:
        ok, norm = _check_path(path, job.input_kind)
        if not ok:
            return False, norm, ""
    rules_path = ""
    if "{rules}" in job.args:
        rules_path = os.path.realpath(os.path.expanduser(rules)) if rules else str(BUNDLED_YARA)
        if not os.path.isfile(rules_path):
            return False, f"Rules file not found: {rules_path}", ""
    if job.id == "clamav-scan" and not clamav_db_present():
        return False, "ClamAV has no signature database yet. Connect to the internet and run: sudo freshclam", ""
    outdir = ""
    if "{outdir}" in job.args:
        paths.state_dir().mkdir(parents=True, exist_ok=True)
        outdir = tempfile.mkdtemp(prefix=f"nyxor-{job.id}-", dir=str(paths.state_dir()))
    argv = [a.replace("{path}", norm).replace("{rules}", rules_path).replace("{outdir}", outdir) for a in job.args]
    argv[0] = proc.which(argv[0]) or tool.path
    return True, argv, outdir


def clamav_db_present() -> bool:
    db = Path("/var/lib/clamav")
    return db.is_dir() and any(f.suffix in (".cvd", ".cld") for f in db.iterdir())


def summarize(job_id: str, output: str, exit_code: int, outdir: str = "") -> dict:
    """Turn raw tool output into a short verdict for the UI."""
    level, headline = "ok", "Completed"
    if job_id == "lynis-audit":
        w = len(re.findall(r"^\s*!\s|\[WARNING\]|Warnings \((\d+)\)", output, re.M))
        m = re.search(r"Hardening index\s*:\s*(\d+)", output)
        sug = re.search(r"Suggestions \((\d+)\)", output)
        headline = (f"Hardening index {m.group(1)}" if m else "Audit finished") + \
                   (f" · {sug.group(1)} suggestions" if sug else "")
        level = "warning" if w else "ok"
    elif job_id == "clamav-scan":
        infected = re.findall(r"^(.*): (.+) FOUND$", output, re.M)
        level = "critical" if infected else ("ok" if exit_code == 0 else "warning")
        headline = f"{len(infected)} infected file(s)" if infected else ("No malware found" if exit_code == 0 else "Scan error")
    elif job_id == "yara-scan":
        hits = [ln for ln in output.splitlines() if ln.strip() and not ln.startswith("warning")]
        level = "warning" if hits else "ok"
        headline = f"{len(hits)} rule match(es)" if hits else "No rule matched"
    elif job_id == "suricata-pcap":
        alerts = []
        fast = Path(outdir) / "fast.log" if outdir else None
        if fast and fast.exists():
            alerts = [ln for ln in fast.read_text(errors="replace").splitlines() if ln.strip()]
        level = "warning" if alerts else ("ok" if exit_code == 0 else "warning")
        headline = f"{len(alerts)} IDS alert(s)" if alerts else ("No alerts" if exit_code == 0 else "Suricata error")
        if alerts:
            output = output + "\n\n== Alerts (fast.log) ==\n" + "\n".join(alerts[:500])
    elif exit_code != 0:
        level, headline = "warning", f"Exited with code {exit_code}"
    return {"level": level, "headline": headline, "output": output}

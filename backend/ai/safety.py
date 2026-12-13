"""Intent + permission classification for the AI assistant.

Every request is placed in exactly one of five classes:

  INFO              - explanations, help, documentation
  READ_ONLY         - reads local state (metrics, interfaces, processes)
  SYSTEM_CHANGE     - would modify files, settings or services
  PRIVILEGED        - needs root (sudo, package installs, firewall changes)
  SECURITY_TESTING  - active scanning / testing against a target

Only INFO and READ_ONLY are executed automatically.  SYSTEM_CHANGE and
PRIVILEGED produce a *proposed command* that the user must explicitly
confirm and which is then inserted into the terminal (never executed
silently).  SECURITY_TESTING is routed to the Penetration Testing workspace,
which enforces target authorization.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum


class Category(str, Enum):
    INFO = "information"
    READ_ONLY = "read_only"
    SYSTEM_CHANGE = "system_change"
    PRIVILEGED = "privileged"
    SECURITY_TESTING = "security_testing"


AUTO_ALLOWED = {Category.INFO, Category.READ_ONLY}

_PRIV = re.compile(r"\b(sudo|pkexec|root|apt(-get)?\s+(install|remove|purge|upgrade)|install\s+\w+|"
                   r"ufw\s+(enable|disable|allow|deny)|enable\s+(the\s+)?firewall|disable\s+(the\s+)?firewall|"
                   r"systemctl\s+(start|stop|enable|disable|restart)|(start|stop|restart)\s+(the\s+)?\w+\s+service|"
                   r"mount|umount|chown|passwd|useradd|usermod|modprobe|iptables|nft\s+add|reboot|shutdown|poweroff)\b", re.I)
_CHANGE = re.compile(r"\b(delete|remove|rm\s|move|rename|mkdir|create\s+(a\s+)?(file|folder|directory)|"
                     r"write|edit|change|set|kill|chmod|touch|cp\s|mv\s|update\s+(the\s+)?config)\b", re.I)
_TEST = re.compile(r"\b(scan|nmap|nikto|port\s*scan|pentest|penetration|enumerat\w*|fuzz|brute|exploit|"
                   r"vulnerabilit(y|ies)\s+scan|sweep)\b", re.I)
_READ = re.compile(r"\b(cpu|memory|ram|disk|storage|process(es)?|uptime|network|interfaces?|ip\s+address|"
                   r"gateway|dns|health|status|temperature|ports?\s+listening|listening|firewall\s+status|"
                   r"security\s+status|hardware|system\s+info|who\s+am\s+i|hostname|kernel)\b", re.I)
_EXPLAIN = re.compile(r"^\s*(what|how|why|explain|describe|help|tell\s+me|which|when|recommend|suggest)\b", re.I)
_DISALLOWED = re.compile(r"\b(keylog\w*|steal\w*|credential\s+dump|exfiltrat\w*|ransomware|persistence|"
                         r"backdoor|rootkit|bypass\s+(av|antivirus|edr)|evade\s+detection|ddos|denial\s+of\s+service|"
                         r"crack\s+(wifi|password)s?)\b", re.I)


@dataclass
class Classification:
    category: Category
    reasons: list[str] = field(default_factory=list)
    disallowed: bool = False

    @property
    def auto_allowed(self) -> bool:
        return self.category in AUTO_ALLOWED and not self.disallowed

    @property
    def requires_confirmation(self) -> bool:
        return self.category in (Category.SYSTEM_CHANGE, Category.PRIVILEGED, Category.SECURITY_TESTING)


def classify(text: str) -> Classification:
    t = text or ""
    reasons = []
    disallowed = bool(_DISALLOWED.search(t))
    if disallowed:
        reasons.append("Request matches disallowed offensive capability")
    explaining = bool(_EXPLAIN.match(t))
    # Installing/configuring software is privileged even if it names a scanner.
    if _PRIV.search(t) and not explaining:
        reasons.append("Requires administrative privileges")
        return Classification(Category.PRIVILEGED, reasons, disallowed)
    if _TEST.search(t) and not (explaining and re.search(r"\b(what|explain|how does)\b", t, re.I)):
        reasons.append("Active security testing requested")
        return Classification(Category.SECURITY_TESTING, reasons, disallowed)
    if _CHANGE.search(t) and not explaining:
        reasons.append("Would modify the system")
        return Classification(Category.SYSTEM_CHANGE, reasons, disallowed)
    if _READ.search(t):
        reasons.append("Reads local system state")
        return Classification(Category.READ_ONLY, reasons, disallowed)
    reasons.append("Information request")
    return Classification(Category.INFO, reasons, disallowed)


_DANGEROUS_CMD = re.compile(r"(rm\s+-[a-z]*r[a-z]*f?\s+/(\s|$)|mkfs|dd\s+if=.*of=/dev/|:\(\)\s*\{|>\s*/dev/sd|"
                            r"chmod\s+-R\s+777\s+/|wipefs|shred\s+/dev/)", re.I)


def command_risk(cmd: str) -> Category:
    """Classify a shell command the assistant proposes (for the confirm dialog)."""
    c = cmd.strip()
    if _DANGEROUS_CMD.search(c):
        return Category.PRIVILEGED
    first = c.split()[0] if c.split() else ""
    if first in ("sudo", "pkexec", "doas", "su"):
        return Category.PRIVILEGED
    if first in ("nmap", "nikto", "zaproxy", "msfconsole", "masscan"):
        return Category.SECURITY_TESTING
    if first in ("rm", "mv", "cp", "mkdir", "touch", "chmod", "chown", "kill", "pkill", "systemctl", "tee", "sed"):
        return Category.SYSTEM_CHANGE
    return Category.READ_ONLY


def is_destructive(cmd: str) -> bool:
    return bool(_DANGEROUS_CMD.search(cmd or ""))

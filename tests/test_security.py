import pytest

from backend.security import pentest as pt
from backend.security import security_status as ss
from backend.utils import proc
from backend.utils.validation import validate_target, validate_ports, validate_url


def auth(target, phrase=pt.CONFIRM_PHRASE):
    return pt.Authorization(target=target, operator="Tester", scope_note="Lab engagement 42", confirmation=phrase)


@pytest.mark.parametrize("t,ok", [
    ("127.0.0.1", True), ("::1", True), ("192.168.1.0/24", True), ("scanme.nmap.org", True),
    ("10.0.0.0/8", False), ("-oX /tmp/x", False), ("1.2.3.4 5.6.7.8", False), ("a;b", False), ("", False),
    ("$(reboot)", False), ("host`id`", False),
])
def test_target_validation(t, ok):
    assert validate_target(t)[0] is ok


def test_ports_and_url_validation():
    assert validate_ports("22,80,443")[0] and validate_ports("1-1024")[0]
    assert not validate_ports("70000")[0] and not validate_ports("22;id")[0]
    assert validate_url("https://example.test/login")[0]
    assert not validate_url("file:///etc/passwd")[0] and not validate_url("-h")[0]


def test_scan_requires_authorization():
    ok, msg = pt.build_command("nmap-ping", "127.0.0.1", None)
    assert not ok and "Authorization" in msg
    ok, msg = pt.build_command("nmap-ping", "127.0.0.1", auth("127.0.0.1", phrase="yes"))
    assert not ok
    ok, msg = pt.build_command("nmap-ping", "127.0.0.1", auth("10.0.0.1"))
    assert not ok and "different target" in msg


def test_scan_command_is_argv_without_shell():
    if not proc.which("nmap"):
        pytest.skip("nmap not installed")
    ok, argv = pt.build_command("nmap-ports", "127.0.0.1", auth("127.0.0.1"), ports="22,80")
    assert ok and isinstance(argv, list)
    assert argv[-1] == "127.0.0.1" and "22,80" in argv
    ok, msg = pt.build_command("nmap-ports", "127.0.0.1", auth("127.0.0.1"), ports="22 --script=x")
    assert not ok


def test_no_exploitation_profiles():
    banned = ("--script", "exploit", "brute", "-D", "--spoof", "-f", "--data-length")
    for p in pt.PROFILES:
        assert not any(b in a for a in p.args for b in banned), p.id


def test_report_rendering():
    out = "Nmap scan report for localhost (127.0.0.1)\nPORT   STATE SERVICE\n22/tcp open  ssh\n"
    parsed = pt.parse_nmap_text(out)
    assert parsed["open_ports"] == 1
    md = pt.render_report({"tool": "nmap", "profile": "p", "target": "127.0.0.1", "authorized_by": "x",
                           "exit_code": 0, "duration": 1.0, "output": out, "ts": 0}, "md")
    assert "| localhost (127.0.0.1) | 22/tcp | open | ssh |" in md


def test_proc_refuses_privilege_wrappers_and_missing_tools():
    assert not proc.run(["sudo", "id"]).ok
    assert "privileged" in proc.run(["pkexec", "id"]).error
    assert "not installed" in proc.run(["definitely-not-a-tool-xyz"]).error
    assert proc.run(["echo", "$(id)"]).stdout.strip() == "$(id)"   # no shell expansion


def test_security_checks_shape():
    checks = ss.run_all_checks()
    assert len(checks) >= 5
    for c in checks:
        assert c["state"] in ("ok", "warning", "critical", "unknown")
    assert ss.overall_state(checks) in ("ok", "warning", "critical", "unknown")

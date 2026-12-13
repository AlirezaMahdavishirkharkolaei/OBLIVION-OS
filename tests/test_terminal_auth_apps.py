import time

from backend.apps import desktop_entries as de
from backend.auth import pam_auth
from backend.terminal.pty_session import PtySession


def _drain(s, until, timeout=5.0):
    end = time.time() + timeout
    while time.time() < end:
        s.read_available()
        if until in s.plain_text():
            return True
        time.sleep(0.05)
    return False


def test_real_shell_session_and_independence():
    a = PtySession(80, 24, shell="/bin/sh")
    b = PtySession(80, 24, shell="/bin/sh")
    try:
        a.write("echo OBL_$((20+22))\n")
        assert _drain(a, "OBL_42")
        assert "OBL_42" not in b.plain_text()
        a.resize(120, 40)
        a.write("stty size\n")
        assert _drain(a, "40 120")
        html = a.render_html()
        assert html.startswith("<pre") and "OBL_42" in html
    finally:
        a.close(); b.close()


def test_ctrl_c_interrupts():
    s = PtySession(80, 24, shell="/bin/sh")
    try:
        s.write("sleep 30\n")
        time.sleep(0.3)
        s.send_key("", "c", ctrl=True)
        s.write("echo AFTER_INT\n")
        assert _drain(s, "AFTER_INT", timeout=5)
    finally:
        s.close()


def test_exit_detected():
    s = PtySession(80, 24, shell="/bin/sh")
    s.write("exit 3\n")
    end = time.time() + 5
    while s.alive and time.time() < end:
        s.read_available(); time.sleep(0.05)
    assert not s.alive
    s.close()


def test_pam_rejects_bad_password():
    if not pam_auth.available():
        return
    ok, msg = pam_auth.authenticate("root", "definitely-wrong-password-123")
    assert not ok
    assert not pam_auth.authenticate("", "x")[0]
    assert not pam_auth.authenticate("root", "a\x00b")[0]


def test_desktop_entry_parsing(tmp_path):
    f = tmp_path / "x.desktop"
    f.write_text("[Desktop Entry]\nType=Application\nName=X Tool\nExec=xtool --open %U\nCategories=Network;\n")
    info = de.parse_desktop_file(f)
    assert info["name"] == "X Tool" and info["category"] == "Network"
    assert de.exec_to_argv(info["exec"]) == ["xtool", "--open"]
    (tmp_path / "h.desktop").write_text("[Desktop Entry]\nType=Application\nName=H\nExec=h\nNoDisplay=true\n")
    assert de.parse_desktop_file(tmp_path / "h.desktop") is None

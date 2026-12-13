"""Blue-team jobs and red-team registry."""
import shutil

import pytest

from backend.security import blueteam as bt
from backend.security import pentest as pt

EICAR = r"X5O!P%@AP[4\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"


def test_root_jobs_are_never_run_by_the_app():
    for j in bt.JOBS:
        if j.needs_root:
            ok, msg, _ = bt.build(j.id)
            assert not ok and "terminal" in msg
            assert j.args[0] == "sudo"          # shown to the user exactly as they will run it


def test_path_validation():
    assert not bt.build("yara-scan", "-rf /")[0]
    assert not bt.build("yara-scan", "/does/not/exist")[0]
    if shutil.which("suricata"):
        assert "Capture" in bt.build("suricata-pcap", "/etc/hostname")[1]


def test_bundled_rules_exist():
    assert bt.BUNDLED_YARA.is_file()


@pytest.mark.skipif(not shutil.which("yara"), reason="yara not installed")
def test_yara_job_finds_eicar(tmp_path):
    import subprocess
    (tmp_path / "clean.txt").write_text("nothing to see")
    (tmp_path / "eicar.com").write_text(EICAR)
    ok, argv, _ = bt.build("yara-scan", str(tmp_path))
    assert ok, argv
    r = subprocess.run(argv, capture_output=True, text=True, timeout=60)
    res = bt.summarize("yara-scan", r.stdout, r.returncode)
    assert res["level"] == "warning" and "EICAR_Test_File" in r.stdout and "clean.txt" not in r.stdout


def test_clamav_summary_parsing():
    out = "/home/u/eicar.com: Win.Test.EICAR_HDB-1 FOUND\n"
    assert bt.summarize("clamav-scan", out, 1)["level"] == "critical"
    assert bt.summarize("clamav-scan", "", 0)["headline"] == "No malware found"


def test_red_team_profiles_need_authorization_and_build_argv():
    auth = pt.Authorization("https://example.com", "tester", "Contract 42", pt.CONFIRM_PHRASE)
    for pid in ("whatweb-identify", "gobuster-dir"):
        ok, msg = pt.build_command(pid, "https://example.com", None)
        assert not ok and "Authorization" in msg
        ok, res = pt.build_command(pid, "https://example.com", auth)
        assert ok or "not installed" in res
        if ok:
            assert isinstance(res, list) and "https://example.com" in res
    # every profile uses a known tool, and no built-in profile drives an exploitation or password tool
    ids = {t.id: t for t in pt.TOOLS}
    for p in pt.PROFILES:
        assert ids[p.tool].category not in ("exploit", "password", "wireless")


def test_red_team_tools_are_categorised():
    cats = {t.category for t in pt.TOOLS}
    assert {"recon", "web", "network", "password", "exploit"} <= cats

"""Launch the real QML shell headless, visit every screen and check for QML errors."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCREENS = ["desktop", "terminal", "files", "network", "security", "pentest", "forensics",
           "monitor", "assistant", "apps", "settings", "boot", "lock"]


def run_shell(tmp_path, size):
    env = dict(os.environ)
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["HOME"] = str(tmp_path)
    out = tmp_path / "shots"
    cp = subprocess.run([sys.executable, "-m", "backend.app", "--screenshots", str(out), "--size", size],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=240)
    return cp, out


@pytest.mark.parametrize("size", ["1366x768", "1920x1080"])
def test_every_screen_renders_without_qml_errors(tmp_path, size):
    cp, out = run_shell(tmp_path, size)
    log = cp.stdout + cp.stderr
    assert cp.returncode == 0, log[-3000:]
    bad = [l for l in log.splitlines() if ("qml" in l.lower() and ("error" in l.lower() or "warning" in l.lower()
           or "cannot" in l.lower() or "undefined" in l.lower())) or "Traceback" in l]
    assert not bad, "\n".join(bad[:30])
    for s in SCREENS:
        f = out / f"{size}-{s}.png"
        assert f.exists() and f.stat().st_size > 20_000, f"missing/blank screenshot {f.name}"


def test_qmllint_has_no_syntax_errors():
    qmllint = shutil.which("qmllint") or str(Path(sys.executable).parent / "pyside6-qmllint")
    if not Path(qmllint).exists() and not shutil.which("pyside6-qmllint"):
        pytest.skip("qmllint unavailable")
    files = [str(p) for p in (ROOT / "frontend" / "qml").rglob("*.qml")]
    cp = subprocess.run([qmllint, "--max-warnings", "-1", *files], capture_output=True, text=True)
    errors = [l for l in (cp.stdout + cp.stderr).splitlines() if l.startswith("Error")]
    assert not errors, "\n".join(errors[:30])

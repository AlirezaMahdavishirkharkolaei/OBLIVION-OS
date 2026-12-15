"""Static checks for the live-build tree and the image verification script.

These do NOT build a Debian image (that needs a Debian host and mirror access).
They check the shell scripts, the package lists and that verify-live-image.sh
accepts a correctly laid-out image and rejects one with a missing component.
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = [*ROOT.glob("scripts/*.sh"), *ROOT.glob("packaging/bin/*"),
           *ROOT.glob("live-build/config/includes.chroot/usr/lib/live/config/*"),
           *ROOT.glob("live-build/auto/*"), *ROOT.glob("live-build/config/hooks/normal/*")]


def test_scripts_executable_and_parse():
    for s in SCRIPTS:
        assert os.access(s, os.X_OK), f"{s} not executable"
        sh = "bash" if "bash" in s.read_text().splitlines()[0] else "sh"
        subprocess.run([sh, "-n", str(s)], check=True)


def test_shellcheck_clean():
    sc = shutil.which("shellcheck") or str(Path(os.sys.executable).parent / "shellcheck")
    if not Path(sc).exists() and not shutil.which("shellcheck"):
        pytest.skip("shellcheck not installed")
    r = subprocess.run([sc, "-S", "warning", *map(str, SCRIPTS)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_package_lists_contain_runtime():
    lists = "\n".join(p.read_text() for p in (ROOT / "live-build/config/package-lists").glob("*.list.chroot"))
    for pkg in ["kde-plasma-desktop", "sddm", "plymouth", "python3-pyside6.qtquick", "python3-psutil",
                "python3-pyte", "nmap", "live-boot"]:
        assert f"\n{pkg}\n" in f"\n{lists}\n", pkg
    cfg = (ROOT / "live-build/auto/config").read_text()
    assert "trixie" in cfg and "persistence" in cfg and "persistence-encryption=luks,none" in cfg


def _make_iso(tmp: Path, drop=None) -> Path:
    root, fs = tmp / "root", tmp / "fs"
    files = ["opt/nyxor/backend/app.py", "opt/nyxor/frontend/qml/main.qml", "usr/bin/nyxor",
             "usr/bin/nyxor-session", "usr/share/xsessions/nyxor.desktop",
             "usr/share/sddm/themes/nyxor/Main.qml", "usr/share/plymouth/themes/nyxor/nyxor.script",
             "etc/sddm.conf.d/nyxor.conf", "usr/bin/sddm", "usr/bin/startplasma-x11", "usr/bin/nmap",
             "usr/lib/python3/dist-packages/PySide6/__init__.py", "usr/lib/live/config/0086-nyxor-autologin",
             "usr/lib/python3/dist-packages/vosk/libvosk.so", "usr/share/nyxor/voice/en/conf/mfcc.conf",
             "usr/share/nyxor/voice/fa/conf/mfcc.conf", "usr/bin/espeak-ng", "usr/bin/arecord", "usr/lib/live/config/0030-user-setup",
             "opt/nyxor/llama/bin/llama-server", "usr/share/nyxor/cve/nvd.sqlite",
             "opt/nyxor/piper/piper", "opt/nyxor/piper/voices/en/en_US-lessac-medium.onnx",
             "opt/nyxor/piper/voices/fa/fa_IR-amir-medium.onnx", "usr/sbin/NetworkManager",
             "usr/bin/bluetoothctl", "usr/bin/pavucontrol", "usr/bin/pw-cli", "usr/local/bin/sherlock",
             "usr/bin/masscan", "usr/bin/hydra"]
    for f in files:
        if f != drop:
            (fs / f).parent.mkdir(parents=True, exist_ok=True)
            (fs / f).write_text("x")
    for f in ["live/vmlinuz", "live/initrd.img", "EFI/boot/bootx64.efi", "nyxor/models/m.gguf"]:
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        (root / f).write_text("x")
    (root / "boot/grub").mkdir(parents=True)
    (root / "boot/grub/grub.cfg").write_text("linux /live/vmlinuz boot=live persistence\n")
    subprocess.run(["mksquashfs", str(fs), str(root / "live/filesystem.squashfs"), "-quiet", "-noappend",
                    "-no-progress"], check=True, capture_output=True)
    iso = tmp / "t.iso"
    subprocess.run(["xorriso", "-as", "mkisofs", "-quiet", "-R", "-J", "-o", str(iso), str(root)],
                   check=True, capture_output=True)
    return iso


@pytest.mark.skipif(not (shutil.which("xorriso") and shutil.which("mksquashfs") and shutil.which("unsquashfs")),
                    reason="xorriso/squashfs-tools not installed")
def test_verify_script_accepts_good_and_rejects_bad(tmp_path):
    good = _make_iso(tmp_path / "good")
    r = subprocess.run([str(ROOT / "scripts/verify-live-image.sh"), str(good)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
    bad = _make_iso(tmp_path / "bad", drop="usr/share/sddm/themes/nyxor/Main.qml")
    r = subprocess.run([str(ROOT / "scripts/verify-live-image.sh"), str(bad)], capture_output=True, text=True)
    assert r.returncode != 0 and "sddm/themes/nyxor/Main.qml missing" in r.stdout

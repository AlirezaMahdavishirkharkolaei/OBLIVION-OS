import hashlib
import os
import time

from backend.files import file_service as fs
from backend.forensics import forensics as fx


def test_list_and_safe_ops(tmp_path, monkeypatch):
    monkeypatch.setattr(fs, "WRITABLE_ROOTS", [tmp_path])
    ok, d = fs.make_dir(str(tmp_path), "evidence")
    assert ok
    assert not fs.make_dir(str(tmp_path), "../escape")[0]
    assert not fs.make_dir(str(tmp_path), "a/b")[0]
    (tmp_path / "evidence" / "f.txt").write_text("x")
    listing = fs.list_dir(str(tmp_path / "evidence"))
    assert listing["entries"][0]["name"] == "f.txt"
    ok, new = fs.rename(str(tmp_path / "evidence" / "f.txt"), "g.txt")
    assert ok and os.path.exists(new)
    assert fs.search(str(tmp_path), "g.t")[0]["name"] == "g.txt"


def test_operations_refused_outside_writable_roots():
    ok, msg = fs.make_dir("/etc", "oblivion-test")
    assert not ok
    ok, msg = fs.move_to_trash("/etc/hostname")
    assert not ok


def test_trash_follows_freedesktop_spec(tmp_path, monkeypatch):
    monkeypatch.setattr(fs, "WRITABLE_ROOTS", [tmp_path])
    f = tmp_path / "victim.txt"
    f.write_text("data")
    ok, dest = fs.move_to_trash(str(f))
    assert ok and not f.exists()
    info = fs.trash_dir() / "info" / "victim.txt.trashinfo"
    assert info.exists() and "DeletionDate=" in info.read_text()


def test_hash_matches_hashlib(tmp_path):
    f = tmp_path / "blob.bin"
    data = os.urandom(3 * 1024 * 1024 + 7)
    f.write_bytes(data)
    h = fx.hash_file(str(f))
    assert h["sha256"] == hashlib.sha256(data).hexdigest()
    assert h["md5"] == hashlib.md5(data).hexdigest()
    assert h["size"] == len(data)


def test_forensics_is_read_only(tmp_path):
    f = tmp_path / "evidence.log"
    f.write_text("Jan 1 sshd: Failed password from 10.0.0.9\nJan 1 kernel: segfault at 0\nok line\n")
    os.utime(f, (1_000_000_000, 1_000_000_000))
    before = os.stat(f)
    fx.hash_file(str(f))
    fx.file_metadata(str(f))
    res = fx.analyze_log(str(f))
    after = os.stat(f)
    assert (before.st_mtime, before.st_size) == (after.st_mtime, after.st_size)
    assert res["severity"]["critical"] == 1 and res["severity"]["error"] == 1
    assert res["top_ips"][0][0] == "10.0.0.9"


def test_metadata_and_timeline(tmp_path):
    (tmp_path / "a").write_bytes(b"\x7fELF....")
    meta = fx.file_metadata(str(tmp_path / "a"))
    assert meta["file_type"] == "ELF executable"
    tl = fx.timeline(str(tmp_path))
    assert {e["kind"] for e in tl} == {"modified", "accessed", "changed"}

from backend.core.config import Config
from backend.core.database import Database


def test_config_defaults_and_override(tmp_path):
    c = Config(user_path=tmp_path / "c.yaml")
    assert c.get("ai.provider") == "offline"
    assert c.get("ai.offline_only") is True
    assert c.set("appearance.theme", "high-contrast")
    c2 = Config(user_path=tmp_path / "c.yaml")
    assert c2.get("appearance.theme") == "high-contrast"


def test_config_rejects_unknown_and_wrong_type(tmp_path):
    c = Config(user_path=tmp_path / "c.yaml")
    assert not c.set("ai.api_key", "secret")          # unknown key
    assert not c.set("accessibility.reduced_motion", "yes")  # wrong type
    assert c.set("appearance.glow_intensity", 1)       # int -> float allowed


def test_config_file_permissions(tmp_path):
    c = Config(user_path=tmp_path / "c.yaml")
    c.set("appearance.theme", "oblivion-midnight")
    assert (tmp_path / "c.yaml").stat().st_mode & 0o077 == 0


def test_corrupt_user_config_falls_back(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("- not a mapping\n")
    c = Config(user_path=p)
    assert c.get("appearance.theme") == "oblivion-dark"


def test_database_roundtrip(tmp_path):
    db = Database(tmp_path / "t.db")
    db.add_event("warning", "test", "hello")
    db.add_event("bogus", "test", "normalised")
    ev = db.events()
    assert ev[0]["severity"] == "info" and ev[1]["severity"] == "warning"
    sid = db.add_scan(tool="nmap", profile="nmap-ping", target="127.0.0.1", authorized_by="me - lab",
                      exit_code=0, duration=1.0, output="x")
    assert db.scan(sid)["target"] == "127.0.0.1"
    db.touch_app("a"); db.touch_app("b"); db.touch_app("a")
    assert db.recent_apps()[0] == "a"
    db.add_evidence("case1", "/etc/hostname", None, "n", {"k": 1})
    assert db.evidence("case1")[0]["path"] == "/etc/hostname"
    assert (tmp_path / "t.db").stat().st_mode & 0o077 == 0

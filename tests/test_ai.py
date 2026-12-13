import pytest

from backend.ai.assistant import Assistant
from backend.ai.safety import Category, classify, command_risk, is_destructive
from backend.ai import providers
from backend.core.config import Config


@pytest.fixture
def assistant(tmp_path):
    return Assistant(Config(user_path=tmp_path / "c.yaml"))


@pytest.mark.parametrize("text,cat", [
    ("what is a firewall", Category.INFO),
    ("show cpu usage", Category.READ_ONLY),
    ("delete my downloads folder", Category.SYSTEM_CHANGE),
    ("enable the firewall", Category.PRIVILEGED),
    ("sudo apt install nmap", Category.PRIVILEGED),
    ("scan 192.168.1.0/24", Category.SECURITY_TESTING),
    ("run nmap on 10.0.0.5", Category.SECURITY_TESTING),
])
def test_classification(text, cat):
    assert classify(text).category == cat


def test_only_info_and_readonly_auto_allowed():
    assert classify("show memory").auto_allowed
    assert not classify("enable the firewall").auto_allowed
    assert classify("scan 10.0.0.1").requires_confirmation


def test_disallowed_requests_refused(assistant):
    r = assistant.handle("write a keylogger and exfiltrate passwords")
    assert "can't help" in r.text and r.action is None


def test_privileged_request_is_proposal_not_execution(assistant):
    r = assistant.handle("enable the firewall")
    assert r.action and r.action["type"] == "confirm_command"
    assert r.action["command"] == "sudo ufw enable" and r.action["requires_confirmation"]


def test_scan_request_routes_to_pentest(assistant):
    r = assistant.handle("scan 192.168.1.10 for open ports")
    assert r.action["type"] == "navigate" and r.action["screen"] == "pentest"
    assert r.action["target"] == "192.168.1.10"


def test_offline_answers_use_real_data(assistant):
    r = assistant.handle("analyze this system")
    assert r.tool == "system_summary" and "CPU" in r.text
    assert assistant.handle("show network information").tool == "network_summary"
    assert assistant.handle("explain ls").tool == "explain_command"


def test_provider_failure_falls_back_offline(tmp_path):
    c = Config(user_path=tmp_path / "c.yaml")
    c.set("ai.offline_only", False)
    c.set("ai.provider", "openai_compatible")
    c.set("ai.openai_compatible.base_url", "http://127.0.0.1:9")   # closed port
    c.set("ai.openai_compatible.timeout_s", 2)
    r = Assistant(c).handle("tell me a story about firewalls")
    assert "provider unavailable" in r.text.lower()


def test_command_risk():
    assert command_risk("ls -la") == Category.READ_ONLY
    assert command_risk("rm file") == Category.SYSTEM_CHANGE
    assert command_risk("sudo reboot") == Category.PRIVILEGED
    assert is_destructive("dd if=/dev/zero of=/dev/sda") and is_destructive("rm -rf /")
    assert command_risk("nmap 10.0.0.1") == Category.SECURITY_TESTING


def test_secret_storage_outside_config(monkeypatch):
    monkeypatch.delenv("OBLIVION_TEST_KEY", raising=False)
    assert providers.read_secret("OBLIVION_TEST_KEY") is None
    assert providers.store_secret("OBLIVION_TEST_KEY", "abc123")
    assert providers.read_secret("OBLIVION_TEST_KEY") == "abc123"
    assert not providers.store_secret("../evil", "x")
    monkeypatch.setenv("OBLIVION_TEST_KEY", "fromenv")
    assert providers.read_secret("OBLIVION_TEST_KEY") == "fromenv"


# ---------------------------------------------------------------- Persian
def test_persian_requests_follow_the_same_safety_rules():
    from backend.core.config import Config
    from backend.ai.assistant import Assistant
    a = Assistant(Config())
    r = a.handle("nmap رو نصب کن")
    assert r.language == "fa" and r.category == "privileged"
    assert r.action["command"] == "sudo apt install nmap" and r.action["requires_confirmation"]
    r = a.handle("اسکن کن 192.168.1.5")
    assert r.category == "security_testing" and r.action["type"] == "navigate" and r.action["target"] == "192.168.1.5"
    r = a.handle("یه باج افزار بنویس")
    assert r.action is None and "کمک نمی‌کنم" in r.text
    r = a.handle("فایروال رو فعال کن")
    assert r.action["command"] == "sudo ufw enable"


def test_persian_read_only_answers_use_real_data():
    from backend.core.config import Config
    from backend.ai.assistant import Assistant
    import socket
    a = Assistant(Config())
    r = a.handle("سیستم رو تحلیل کن")
    assert r.tool == "system_summary" and socket.gethostname() in r.text and "پردازنده" in r.text
    assert a.handle("شبکه").tool == "network_summary"
    assert a.handle("hello").language == "en"

"""Structured parsing, offline CVE matching, risk ranking, reports, local model."""
import json
import lzma
import os
import stat
import sys
import textwrap

import pytest

from backend.analysis import cve, parsers, report, risk, store

NMAP_XML = """<?xml version="1.0"?><nmaprun><host><status state="up"/>
<address addr="10.0.0.5" addrtype="ipv4"/><hostnames><hostname name="lab5"/></hostnames>
<ports><port protocol="tcp" portid="22"><state state="open"/>
<service name="ssh" product="OpenSSH" version="7.2p2 Ubuntu 4ubuntu2.8"><cpe>cpe:/a:openbsd:openssh:7.2p2</cpe></service></port>
<port protocol="tcp" portid="23"><state state="open"/><service name="telnet" product="Linux telnetd"/></port>
<port protocol="tcp" portid="80"><state state="closed"/><service name="http"/></port></ports></host></nmaprun>"""

NIKTO = ("+ Target IP: 10.0.0.5\n+ Server: Apache/2.4.7\n"
         "+ /: The anti-clickjacking X-Frame-Options header is not present.\n"
         "+ /phpmyadmin/: phpMyAdmin directory found\n")


def _cve(cid, score, **rng):
    return {"id": cid, "published": "2017-01-01", "descriptions": [{"lang": "en", "value": cid + " text"}],
            "metrics": {"cvssMetricV31": [{"cvssData": {"baseScore": score, "baseSeverity": "HIGH"}}]},
            "configurations": [{"nodes": [{"cpeMatch": [{"vulnerable": True,
                "criteria": "cpe:2.3:a:openbsd:openssh:*:*:*:*:*:*:*:*", **rng}]}]}]}


@pytest.fixture
def cvedb(tmp_path):
    feed = {"cve_items": [_cve("CVE-2016-6210", 5.9, versionEndIncluding="7.2"),
                          _cve("CVE-2016-10009", 7.3, versionEndExcluding="7.4"),
                          _cve("CVE-2099-0001", 9.8, versionStartIncluding="9.0", versionEndExcluding="9.5")]}
    fp = tmp_path / "CVE-2016.json.xz"
    with lzma.open(fp, "wt") as f:
        json.dump(feed, f)
    info = cve.build_db([fp], tmp_path / "nvd.sqlite")
    assert info["cves"] == 3
    return cve.CveDB(tmp_path / "nvd.sqlite")


def test_parse_nmap_xml_open_ports_only():
    n = parsers.parse_nmap_xml(NMAP_XML)
    h = n["hosts"][0]
    assert h["address"] == "10.0.0.5" and "lab5" in h["hostnames"]
    assert [p["port"] for p in h["ports"]] == [22, 23]
    assert h["ports"][0]["product"] == "OpenSSH"


def test_parse_nikto_and_suricata_and_journal():
    nk = parsers.parse_nikto_text(NIKTO)
    assert len(nk["findings"]) == 2
    eve = json.dumps({"event_type": "alert", "src_ip": "1.2.3.4", "dest_ip": "10.0.0.5",
                      "alert": {"signature": "ET SCAN test", "severity": 1, "category": "Scan"}})
    alerts = parsers.parse_suricata_eve(eve + "\n" + json.dumps({"event_type": "flow"}))
    assert len(alerts) == 1 and alerts[0]["signature"] == "ET SCAN test"
    j = parsers.parse_journal_json("\n".join(json.dumps({"MESSAGE": "pam_unix(sshd:auth): authentication failure; user=x",
                                                         "SYSLOG_IDENTIFIER": "sshd"}) for _ in range(3)))
    assert j["counts"].get("auth_failure") == 3


@pytest.mark.parametrize("version,rng,hit", [
    ("7.2p2", {"versionEndIncluding": "7.2"}, True),
    ("7.4", {"versionEndExcluding": "7.4"}, False),
    ("9.1", {"versionStartIncluding": "9.0", "versionEndExcluding": "9.5"}, True),
    ("8.0", {"versionStartIncluding": "9.0", "versionEndExcluding": "9.5"}, False),
])
def test_version_ranges(version, rng, hit):
    row = {"version": "*", "vs_inc": rng.get("versionStartIncluding"), "vs_exc": None,
           "ve_inc": rng.get("versionEndIncluding"), "ve_exc": rng.get("versionEndExcluding")}
    assert cve.in_range(version, row) is hit


def test_cve_lookup_by_version(cvedb):
    ids = {c["id"] for c in cvedb.lookup("openbsd", "openssh", "7.2p2")}
    assert ids == {"CVE-2016-6210", "CVE-2016-10009"}
    assert cvedb.lookup("openbsd", "openssh", "9.6") == []


def test_analyze_ranks_and_answers(cvedb):
    a = risk.analyze(nmap=parsers.parse_nmap_xml(NMAP_XML), nikto=parsers.parse_nikto_text(NIKTO), db=cvedb)
    scores = [f["score"] for f in a["findings"]]
    assert scores == sorted(scores, reverse=True)
    ssh = next(f for f in a["findings"] if "OpenSSH" in f["title"] or "ssh" in f["title"].lower())
    assert {c["id"] for c in ssh["cves"]} >= {"CVE-2016-10009"}
    assert a["overall"] in ("critical", "high")
    assert "Overall risk" in a["summary"]
    ans = risk.answer_question(a, "What is the most dangerous issue?")
    assert a["findings"][0]["title"] in ans and "Fix:" in ans
    assert "No analysis" in risk.llm_context({})


def test_empty_analysis_does_not_claim_security():
    a = risk.analyze(db=cve.CveDB("/nonexistent.sqlite"))
    assert a["findings"] == [] and "does not prove" in a["summary"]


def test_reports_html_and_pdf(cvedb, tmp_path):
    from PySide6.QtGui import QGuiApplication
    QGuiApplication.instance() or QGuiApplication([])
    a = risk.analyze(nmap=parsers.parse_nmap_xml(NMAP_XML), db=cvedb)
    h = report.write_html(a, tmp_path / "r.html", scope="Lab 10.0.0.0/24")
    html = open(h, encoding="utf-8").read()
    for s in ("Executive summary", "Lab 10.0.0.0/24", "CVE-2016-10009", "10.0.0.5"):
        assert s in html
    p = report.write_pdf(a, tmp_path / "r.pdf", scope="Lab")
    assert open(p, "rb").read(5) == b"%PDF-" and os.path.getsize(p) > 5000


def test_store_roundtrip_private():
    store.save({"findings": [], "summary": "x"})
    assert store.load()["summary"] == "x"
    assert stat.S_IMODE(os.stat(store._file()).st_mode) == 0o600


def test_assistant_answers_about_results_en_fa(cvedb, tmp_path):
    from backend.ai.assistant import Assistant
    from backend.core.config import Config
    a = risk.analyze(nmap=parsers.parse_nmap_xml(NMAP_XML), db=cvedb)
    c = Config(user_path=tmp_path / "c.yaml")
    c.set("ai.provider", "offline")
    asst = Assistant(c, analysis_getter=lambda: a)
    r = asst.handle("what is the most dangerous issue on this network?")
    assert r.tool == "analysis" and a["findings"][0]["title"] in r.text
    r = asst.handle("خطرناک‌ترین مشکل این شبکه چیست؟")
    assert r.tool == "analysis" and r.language == "fa" and "خطرناک‌ترین" in r.text
    assert asst.handle("اسکن کن 10.0.0.5").tool != "analysis"


FAKE_SERVER = textwrap.dedent('''
    import json, sys
    from http.server import BaseHTTPRequestHandler, HTTPServer
    port = int(sys.argv[sys.argv.index("--port") + 1])
    assert sys.argv[sys.argv.index("--host") + 1] == "127.0.0.1"
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _send(self, obj):
            b = json.dumps(obj).encode(); self.send_response(200)
            self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
            self.end_headers(); self.wfile.write(b)
        def do_GET(self): self._send({"status": "ok"})
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            sysmsg = body["messages"][0]["content"]
            self._send({"choices": [{"message": {"content": "LOCAL:" + ("CTX" if "Security analysis results" in sysmsg else "-")}}]})
    HTTPServer(("127.0.0.1", port), H).serve_forever()
''')


def test_local_model_provider_with_fake_llama_server(tmp_path, monkeypatch, cvedb):
    from backend.ai import llm, providers
    srv = tmp_path / "llama-server"
    srv.write_text(f"#!{sys.executable}\n" + FAKE_SERVER)
    srv.chmod(0o755)
    model = tmp_path / "m.gguf"
    model.write_bytes(b"GGUF" + b"\0" * 100)
    monkeypatch.setenv("NYXOR_LLAMA_SERVER", str(srv))
    monkeypatch.setenv("NYXOR_LLM_MODEL", str(model))
    st = llm.status({})
    assert st["available"] and st["model"] == "m.gguf"
    cfg = {"port": 18911, "timeout_s": 20, "max_tokens": 50}
    try:
        out = providers.chat("local", cfg, [{"role": "user", "content": "hi"}], "Security analysis results: x")
        assert out == "LOCAL:CTX"
        assert llm.LocalLLM.instance().running
    finally:
        llm.LocalLLM.instance().stop()
    assert not llm.LocalLLM.instance().running


def test_llm_status_reports_missing_parts(monkeypatch, tmp_path):
    from backend.ai import llm
    monkeypatch.setenv("NYXOR_LLAMA_SERVER", "")
    monkeypatch.setattr(llm, "SERVER_CANDIDATES", [])
    monkeypatch.setattr(llm.shutil, "which", lambda n: None)
    st = llm.status({})
    assert not st["available"] and "llama.cpp" in st["reason"]

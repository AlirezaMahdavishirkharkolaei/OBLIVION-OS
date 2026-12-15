"""QML bridges for network, security, pentest, forensics, files, apps and AI."""
from __future__ import annotations

import logging
import os
import shutil
import time
from pathlib import Path

from PySide6.QtCore import QObject, Property, Signal, Slot, QProcess, QTimer, Qt

from ..ai.assistant import Assistant
from ..ai import providers, voice
from ..apps import desktop_entries as de
from ..core import paths
from ..files import file_service as fs
from ..forensics import forensics as fx
from ..networking import network_info as ni
from ..security import pentest as pt
from ..security import blueteam as bt
from ..security import security_status as ss
from ..utils import proc
from .qt_common import jsonable, run_async

log = logging.getLogger("nyxor.bridges")


# ============================================================== NETWORK
class NetworkBridge(QObject):
    discoveryOutput = Signal(str)
    discoveryFinished = Signal("QVariant", str)   # hosts, error
    statusChanged = Signal()

    def __init__(self, db):
        super().__init__()
        self._db = db
        self._proc: QProcess | None = None
        self._status: dict = {"connected": False}
        self._timer = QTimer(self)
        self._timer.setInterval(5000)
        self._timer.timeout.connect(self.refreshStatus)
        self._timer.start()
        self.refreshStatus()

    @Slot()
    def refreshStatus(self):
        def done(st):
            self._status = st
            self.statusChanged.emit()
        run_async(ni.connection_status, done)

    @Property("QVariant", notify=statusChanged)
    def status(self):
        return jsonable(self._status)

    @Slot(result="QVariant")
    def interfaces(self):
        return jsonable(ni.interfaces())

    @Slot(result="QVariant")
    def dns(self):
        return ni.dns_servers()

    @Slot(result="QVariant")
    def gateway(self):
        return jsonable(ni.default_gateway())

    @Slot(result="QVariant")
    def neighbours(self):
        return jsonable(ni.neighbours())

    @Slot(result=str)
    def localSubnet(self):
        return ni.local_subnet() or ""

    @Slot(result="QVariant")
    def wifi(self):
        res = ni.wifi_networks()
        return jsonable(res) if res is not None else None

    @Property(bool, notify=discoveryFinished)
    def discovering(self):
        return self._proc is not None

    @Slot(str, result=str)
    def startDiscovery(self, subnet):
        """User-initiated ping sweep of a local private subnet."""
        if self._proc is not None:
            return "Discovery already running"
        ok, argv = ni.active_discovery_args(subnet)
        if not ok:
            return argv
        self._db.add_event("info", "network", f"User started host discovery on {subnet}")
        p = QProcess(self)
        buf: list[bytes] = []
        p.readyReadStandardOutput.connect(lambda: buf.append(bytes(p.readAllStandardOutput())))

        def finished(code, _status):
            xml = b"".join(buf).decode(errors="replace")
            hosts = ni.parse_nmap_hosts(xml)
            err = "" if code == 0 else bytes(p.readAllStandardError()).decode(errors="replace")[-300:]
            self._proc = None
            self._db.add_event("info", "network", f"Discovery on {subnet}: {len(hosts)} hosts up")
            self.discoveryFinished.emit(jsonable(hosts), err)
            p.deleteLater()

        p.finished.connect(finished)
        self._proc = p
        p.start(proc.which(argv[0]), argv[1:])
        QTimer.singleShot(120_000, lambda: p.kill() if self._proc is p else None)
        return ""

    @Slot()
    def stopDiscovery(self):
        if self._proc:
            self._proc.kill()


# ============================================================= SECURITY
class SecurityBridge(QObject):
    checksUpdated = Signal()
    eventsChanged = Signal()

    def __init__(self, db):
        super().__init__()
        self._db = db
        self._checks: list[dict] = []
        self._last_run = 0.0
        self._busy = False
        self.runChecks()

    @Slot()
    def runChecks(self):
        if self._busy:
            return
        self._busy = True
        self.checksUpdated.emit()

        def done(checks):
            self._checks, self._busy, self._last_run = checks, False, time.time()
            overall = ss.overall_state(checks)
            self._db.add_event("ok" if overall == "ok" else "warning" if overall in ("warning", "unknown") else "critical",
                               "security", f"Security audit completed: {overall.upper()} "
                               f"({sum(c['state']=='warning' for c in checks)} warnings)")
            self._db.add_scan(tool="audit", profile="local-posture", target="localhost",
                              authorized_by="local system owner", exit_code=0, duration=0,
                              output="\n".join(f"[{c['state']}] {c['name']}: {c['detail']}" for c in checks))
            self.checksUpdated.emit()
            self.eventsChanged.emit()

        def fail(_e):
            self._busy = False
            self.checksUpdated.emit()

        run_async(ss.run_all_checks, done, fail)

    @Property("QVariant", notify=checksUpdated)
    def checks(self):
        return jsonable(self._checks)

    @Property(str, notify=checksUpdated)
    def overall(self):
        return ss.overall_state(self._checks) if self._checks else "unknown"

    @Property(bool, notify=checksUpdated)
    def busy(self):
        return self._busy

    @Property(str, notify=checksUpdated)
    def lastRun(self):
        return time.strftime("%H:%M:%S", time.localtime(self._last_run)) if self._last_run else "never"

    @Slot(int, result="QVariant")
    def events(self, limit=100):
        rows = self._db.events(limit)
        for r in rows:
            r["time"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r["ts"]))
        return jsonable(rows)

    @Slot(result="QVariant")
    def listeningPorts(self):
        return jsonable(ss.listening_ports())

    @Slot(result="QVariant")
    def authEvents(self):
        return jsonable(ss.recent_auth_events())

    @Slot(result="QVariant")
    def scanHistory(self):
        rows = self._db.scans(100)
        for r in rows:
            r["time"] = time.strftime("%Y-%m-%d %H:%M", time.localtime(r["ts"]))
        return jsonable(rows)


# ============================================================== PENTEST
class PentestBridge(QObject):
    output = Signal(str)
    running = Signal(bool)
    finished = Signal(int, int)        # scan id, exit code
    openInTerminal = Signal(str)
    wifiResult = Signal("QVariant")
    wifiBusy = Signal(bool)

    def __init__(self, db, config):
        super().__init__()
        self._db, self._config = db, config
        self._proc: QProcess | None = None
        self._buf: list[str] = []
        self._meta: dict = {}

    @Slot(result="QVariant")
    def tools(self):
        return jsonable(pt.detect_tools())

    @Slot(result="QVariant")
    def profiles(self):
        return jsonable([p.__dict__ for p in pt.PROFILES])

    @Property(str, constant=True)
    def confirmPhrase(self):
        return pt.CONFIRM_PHRASE

    @Slot(str, str, result="QVariant")
    def validate(self, profile_id, target):
        prof = pt.get_profile(profile_id)
        if not prof:
            return {"ok": False, "message": "Choose a profile"}
        from ..utils.validation import validate_target, validate_url
        ok, msg = validate_url(target) if prof.target_kind == "url" else validate_target(target, prof.allow_networks)
        return {"ok": ok, "message": msg}

    @Property(bool, notify=running)
    def busy(self):
        return self._proc is not None

    @Slot(str, str, str, str, str, str, result=str)
    def start(self, profile_id, target, ports, operator, scope, confirmation):
        if self._proc is not None:
            return "A scan is already running"
        auth = pt.Authorization(target=target, operator=operator, scope_note=scope, confirmation=confirmation)
        ok, argv = pt.build_command(profile_id, target, auth, ports)
        if not ok:
            return argv
        self._buf = []
        self._meta = {"tool": pt.get_profile(profile_id).tool, "profile": profile_id, "target": target,
                      "authorized_by": f"{operator.strip()} - {scope.strip()}"[:300], "start": time.monotonic(),
                      "xmlout": argv[argv.index("-oX") + 1] if "-oX" in argv else ""}
        self._db.add_event("warning", "pentest", f"Authorized {profile_id} started against {target} by {operator.strip()}")
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.readyReadStandardOutput.connect(lambda: self._on_out(p))
        p.finished.connect(lambda code, _s: self._on_done(p, code))
        p.errorOccurred.connect(lambda e: self.output.emit(f"\n[process error: {e}]\n"))
        self._proc = p
        self.output.emit("$ " + " ".join(argv) + "\n")
        p.start(argv[0], argv[1:])
        limit = int(self._config.get("pentest.max_scan_seconds", 900)) * 1000
        QTimer.singleShot(limit, lambda: self._timeout(p))
        self.running.emit(True)
        return ""

    def _timeout(self, p):
        if self._proc is p:
            self.output.emit("\n[time limit reached - scan stopped]\n")
            p.kill()

    def _on_out(self, p):
        text = bytes(p.readAllStandardOutput()).decode(errors="replace")
        self._buf.append(text)
        self.output.emit(text)

    def _on_done(self, p, code):
        out = "".join(self._buf)
        data = None
        try:   # structured results for analysis (nmap XML / nikto findings)
            from ..analysis import parsers
            import json as _json
            xml = self._meta.get("xmlout")
            if xml and os.path.exists(xml):
                data = _json.dumps({"nmap": parsers.parse_nmap_xml(Path(xml).read_text(errors="replace"))})
                os.unlink(xml)
            elif self._meta["tool"] == "nikto":
                data = _json.dumps({"nikto": parsers.parse_nikto_text(out)})
        except Exception:
            log.exception("could not parse structured scan output")
        sid = self._db.add_scan(tool=self._meta["tool"], profile=self._meta["profile"], target=self._meta["target"],
                                authorized_by=self._meta["authorized_by"], exit_code=code,
                                duration=time.monotonic() - self._meta["start"], output=out, data=data)
        self._db.add_event("info", "pentest", f"Scan #{sid} finished (exit {code})")
        self._proc = None
        p.deleteLater()
        self.running.emit(False)
        self.finished.emit(sid, code)

    @Slot()
    def stop(self):
        if self._proc:
            self._proc.terminate()
            QTimer.singleShot(3000, lambda: self._proc.kill() if self._proc else None)

    @Slot(result="QVariant")
    def history(self):
        rows = self._db.scans(100)
        for r in rows:
            r["time"] = time.strftime("%Y-%m-%d %H:%M", time.localtime(r["ts"]))
        return jsonable([r for r in rows if r["tool"] != "audit" and not r["tool"].startswith("blue:")])

    @Slot(int, result="QVariant")
    def result(self, scan_id):
        s = self._db.scan(scan_id)
        if not s:
            return None
        parsed = pt.parse_nmap_text(s.get("output") or "") if s["tool"] == "nmap" else None
        return jsonable({**s, "parsed": parsed})

    @Slot(int, str, result=str)
    def exportReport(self, scan_id, fmt):
        s = self._db.scan(scan_id)
        if not s:
            return ""
        fmt = "json" if fmt == "json" else "md"
        d = Path(self._config.get("pentest.reports_dir") or paths.data_dir() / "reports")
        d.mkdir(parents=True, exist_ok=True)
        f = d / f"scan-{scan_id}-{time.strftime('%Y%m%d-%H%M%S')}.{fmt}"
        f.write_text(pt.render_report(s, fmt))
        f.chmod(0o600)
        return str(f)

    # ---- Wi-Fi / router auditing
    @Slot(result="QVariant")
    def wifiInterfaces(self):
        return jsonable(pt.wifi_interfaces())

    @Slot(result="QVariant")
    def lastWifi(self):
        """The most recent stored Wi-Fi survey, so the panel shows it again on reopen."""
        import json as _json
        for r in self._db.query("SELECT data FROM scans WHERE tool = 'wifi' AND data IS NOT NULL ORDER BY ts DESC LIMIT 1"):
            try:
                return jsonable(_json.loads(r["data"]).get("wifi", {}).get("networks", []))
            except ValueError:
                return []
        return []

    @Slot(result="QVariant")
    def router(self):
        """The current default gateway (the router) and connected Wi-Fi name, so
        the user knows which address to scan for router CVEs."""
        from ..networking import network_info as ni
        gw = ni.default_gateway() or {}
        ssid = ""
        try:
            d = pt.survey_wifi("", rescan=False)
            ssid = next((n["ssid"] for n in d.get("networks", []) if n.get("active")), "")
        except Exception:
            pass
        return jsonable({"gateway": gw.get("gateway", ""), "dev": gw.get("dev", ""), "ssid": ssid})

    @Slot(str, str, str, str, result=str)
    def wifiSurvey(self, iface, operator, scope, confirmation):
        """Passive, rootless survey of nearby Wi-Fi networks. Still behind the
        authorization confirmation, so it is opt-in. Read-only: no monitor mode,
        no association, no injection."""
        if self._proc is not None:
            return "A scan is already running"
        auth = pt.Authorization(target=iface or "wifi", operator=operator, scope_note=scope, confirmation=confirmation)
        ok, msg = auth.valid()
        if not ok:
            return msg
        self.wifiBusy.emit(True)
        self._db.add_event("info", "pentest", f"Wi-Fi survey on {iface or 'default'} by {operator.strip()}")

        def work():
            import json as _json
            res = pt.survey_wifi(iface)
            if res.get("error"):
                return {"error": res["error"]}
            sid = self._db.add_scan(tool="wifi", profile="wifi-survey", target=iface or "(default)",
                                    authorized_by=f"{operator.strip()} - {scope.strip()}"[:300], exit_code=0,
                                    duration=0.0, output=_json.dumps(res, indent=1),
                                    data=_json.dumps({"wifi": res}))
            return {**res, "scan_id": sid}

        def done(res):
            self.wifiBusy.emit(False)
            self.wifiResult.emit(jsonable(res))
            if "scan_id" in res:
                self.finished.emit(res["scan_id"], 0)

        def fail(e):
            self.wifiBusy.emit(False)
            self.wifiResult.emit(jsonable({"error": str(e)}))

        run_async(work, done, fail)
        return ""

    @Slot(str, result=str)
    def launch(self, tool_id):
        ok, argv = pt.gui_launch_args(tool_id)
        if not ok:
            return argv
        tool = next(t for t in pt.TOOLS if t.id == tool_id)
        if tool.kind == "terminal":
            self.openInTerminal.emit(os.path.basename(argv[0]))
            return ""
        self._db.add_event("info", "pentest", f"Launched {tool.name}")
        return "" if QProcess.startDetached(argv[0], argv[1:]) else f"Could not start {tool.name}"


# ============================================================ BLUE TEAM
class BlueTeamBridge(QObject):
    """Runs the fixed, local, unprivileged defensive jobs from security/blueteam.py."""
    output = Signal(str)
    running = Signal(bool)
    finished = Signal("QVariant")       # {level, headline, output, id, exit_code}

    def __init__(self, db):
        super().__init__()
        self._db = db
        self._proc: QProcess | None = None
        self._buf: list[str] = []
        self._meta: dict = {}

    @Slot(result="QVariant")
    def tools(self):
        return jsonable(bt.detect_tools())

    @Slot(result="QVariant")
    def jobs(self):
        return jsonable(bt.jobs())

    @Property(bool, notify=running)
    def busy(self):
        return self._proc is not None

    @Property(str, constant=True)
    def bundledRules(self):
        return str(bt.BUNDLED_YARA)

    @Slot(str, result=str)
    def command(self, job_id):
        job = bt.get_job(job_id)
        return " ".join(job.args) if job else ""

    @Slot(str, str, str, result=str)
    def run(self, job_id, path, rules):
        if self._proc is not None:
            return "A job is already running"
        ok, argv, outdir = bt.build(job_id, path, rules)
        if not ok:
            return argv
        job = bt.get_job(job_id)
        self._buf = []
        self._meta = {"job": job_id, "target": path or "localhost", "outdir": outdir, "start": time.monotonic()}
        self._db.add_event("info", "blueteam", f"Started {job.name}" + (f" on {path}" if path else ""))
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.readyReadStandardOutput.connect(lambda: self._on_out(p))
        p.finished.connect(lambda code, _s: self._on_done(p, code))
        p.errorOccurred.connect(lambda e: self.output.emit(f"\n[process error: {e}]\n"))
        self._proc = p
        self.output.emit("$ " + " ".join(argv) + "\n")
        p.start(argv[0], argv[1:])
        QTimer.singleShot(job.timeout_s * 1000, lambda: self._timeout(p))
        self.running.emit(True)
        return ""

    def _timeout(self, p):
        if self._proc is p:
            self.output.emit("\n[time limit reached - job stopped]\n")
            p.kill()

    def _on_out(self, p):
        text = bytes(p.readAllStandardOutput()).decode(errors="replace")
        self._buf.append(text)
        self.output.emit(text)

    def _on_done(self, p, code):
        res = bt.summarize(self._meta["job"], "".join(self._buf), code, self._meta.get("outdir", ""))
        data = None
        eve = Path(self._meta.get("outdir") or "/nonexistent") / "eve.json"
        if eve.exists():
            from ..analysis import parsers
            import json as _json
            data = _json.dumps({"alerts": parsers.parse_suricata_eve(eve.read_text(errors="replace"))})
        sid = self._db.add_scan(tool="blue:" + self._meta["job"], profile=self._meta["job"], target=self._meta["target"],
                                authorized_by="local defensive check", exit_code=code,
                                duration=time.monotonic() - self._meta["start"], output=res["output"], data=data)
        sev = {"ok": "ok", "warning": "warning", "critical": "critical"}.get(res["level"], "info")
        self._db.add_event(sev, "blueteam", f"{self._meta['job']}: {res['headline']}")
        self._proc = None
        p.deleteLater()
        self.running.emit(False)
        self.finished.emit(jsonable({**res, "id": sid, "exit_code": code}))

    @Slot()
    def stop(self):
        if self._proc:
            self._proc.terminate()
            QTimer.singleShot(3000, lambda: self._proc.kill() if self._proc else None)


# ============================================================ ANALYSIS
class AnalysisBridge(QObject):
    """Risk analysis over structured scan results, captures and logs; reports; model status."""
    changed = Signal()
    busyChanged = Signal()
    llmChanged = Signal()

    def __init__(self, db, config):
        super().__init__()
        self._db, self._config = db, config
        from ..analysis import store
        self._result = store.load() or {}
        self._busy = False

    @Property(bool, notify=busyChanged)
    def busy(self):
        return self._busy

    @Property("QVariant", notify=changed)
    def result(self):
        return jsonable(self._result)

    @Slot(result="QVariant")
    def sources(self):
        """Scans with structured data that can be analysed."""
        import json as _json
        rows = self._db.query("SELECT id, ts, tool, profile, target, data FROM scans WHERE data IS NOT NULL "
                              "ORDER BY ts DESC LIMIT 50")
        out = []
        for r in rows:
            try:
                d = _json.loads(r["data"])
            except ValueError:
                continue
            kind = ("nmap" if "nmap" in d else "nikto" if "nikto" in d else "wifi" if "wifi" in d
                    else "alerts" if "alerts" in d else "?")
            n = (len(d.get("nmap", {}).get("hosts", [])) if kind == "nmap"
                 else len(d.get("nikto", {}).get("findings", [])) if kind == "nikto"
                 else len(d.get("wifi", {}).get("networks", [])) if kind == "wifi"
                 else len(d.get("alerts", [])))
            out.append({"id": r["id"], "time": time.strftime("%Y-%m-%d %H:%M", time.localtime(r["ts"])),
                        "tool": r["tool"], "profile": r["profile"], "target": r["target"], "kind": kind, "items": n})
        return jsonable(out)

    @Slot("QVariant", str, bool)
    def analyze(self, scan_ids, pcap, journal):
        if self._busy:
            return
        self._busy = True
        self.busyChanged.emit()
        ids = [int(i) for i in (scan_ids or [])]

        def work():
            import json as _json
            from ..analysis import parsers, risk, store
            nmap, nikto, alerts, wifi = {"hosts": []}, {"target": "", "findings": []}, [], {"networks": []}
            for sid in ids:
                row = self._db.scan(sid)
                if not row or not row.get("data"):
                    continue
                d = _json.loads(row["data"])
                if "nmap" in d:
                    nmap["hosts"] += d["nmap"].get("hosts", [])
                if "nikto" in d:
                    nikto["target"] = nikto["target"] or d["nikto"].get("target", "")
                    nikto["findings"] += d["nikto"].get("findings", [])
                alerts += d.get("alerts", [])
                if "wifi" in d:
                    wifi["interface"] = d["wifi"].get("interface", wifi.get("interface", ""))
                    wifi["networks"] += d["wifi"].get("networks", [])
            pc = parsers.analyze_pcap(pcap) if pcap else None
            jr = parsers.read_journal() if journal else None
            res = risk.analyze(nmap=nmap if nmap["hosts"] else None, nikto=nikto if nikto["findings"] else None,
                               alerts=alerts, pcap=pc, journal=jr, wifi=wifi if wifi["networks"] else None)
            res["sources"] = {"scans": ids, "pcap": pcap, "journal": bool(journal)}
            store.save(res)
            return res

        def done(res):
            self._result, self._busy = res, False
            self._db.add_event("warning" if res["overall"] in ("critical", "high") else "info", "analysis",
                               f"Risk analysis: {res['overall'].upper()}, {len(res['findings'])} findings")
            self.busyChanged.emit()
            self.changed.emit()

        def fail(e):
            self._busy = False
            self.busyChanged.emit()
            self._result = {**(self._result or {}), "error": str(e)}
            self.changed.emit()

        run_async(work, done, fail)

    @Slot(str, str, result=str)
    def exportReport(self, fmt, scope):
        """Write the report; returns the file path or an error starting with 'Error:'."""
        from ..analysis import report
        if not self._result.get("findings") and not self._result.get("summary"):
            return "Error: run an analysis first"
        d = Path(self._config.get("pentest.reports_dir") or (paths.data_dir() / "reports"))
        d.mkdir(parents=True, exist_ok=True)
        name = d / time.strftime("nyxor-report-%Y%m%d-%H%M%S")
        try:
            if fmt == "pdf":
                return report.write_pdf(self._result, str(name) + ".pdf", scope=scope)
            return report.write_html(self._result, str(name) + ".html", scope=scope)
        except Exception as exc:
            log.exception("report failed")
            return f"Error: {exc}"

    @Slot(str, result=str)
    def openFile(self, path):
        exe = proc.which("xdg-open")
        if exe and path and os.path.exists(path):
            return "" if QProcess.startDetached(exe, [path]) else "Could not open the file"
        return "No program to open the file"

    @Slot(result="QVariant")
    def cveInfo(self):
        from ..analysis.cve import CveDB
        return jsonable(CveDB().info())

    @Slot(result="QVariant")
    def llmStatus(self):
        from ..ai import llm
        return jsonable(llm.status(self._config.get("ai.local", {})))


# ============================================================ FORENSICS
class ForensicsBridge(QObject):
    hashProgress = Signal(float)
    hashDone = Signal("QVariant", str)

    def __init__(self, db):
        super().__init__()
        self._db = db

    @Slot(str, result="QVariant")
    def metadata(self, path):
        try:
            return jsonable(fx.file_metadata(path))
        except OSError as exc:
            return {"error": str(exc)}

    @Slot(str)
    def hash(self, path):
        def work():
            return fx.hash_file(path, progress=lambda d, t: None)
        run_async(work, lambda r: self.hashDone.emit(jsonable(r), ""),
                  lambda e: self.hashDone.emit(None, e))

    @Slot(str, str, result="QVariant")
    def analyzeLog(self, path, pattern):
        try:
            return jsonable(fx.analyze_log(path, pattern))
        except OSError as exc:
            return {"error": str(exc)}

    @Slot(str, result="QVariant")
    def timeline(self, directory):
        if not os.path.isdir(directory):
            return []
        return jsonable(fx.timeline(directory, 300))

    @Slot(str, str, str, str, result=str)
    def addEvidence(self, case, path, sha256, note):
        from ..utils.validation import safe_name
        ok, c = safe_name(case)
        if not ok:
            return "Invalid case name"
        if not os.path.exists(path):
            return "Path not found"
        try:
            meta = fx.file_metadata(path)
        except OSError as exc:
            return str(exc)
        self._db.add_evidence(c, path, sha256 or None, note, meta)
        self._db.add_event("info", "forensics", f"Evidence added to case {c}: {path}")
        return ""

    @Slot(result="QVariant")
    def cases(self):
        return sorted({r["case_name"] for r in self._db.evidence()})

    @Slot(str, result="QVariant")
    def evidence(self, case):
        rows = self._db.evidence(case)
        for r in rows:
            r["time"] = time.strftime("%Y-%m-%d %H:%M", time.localtime(r["ts"]))
        return jsonable(rows)

    @Slot(str, result=str)
    def exportCase(self, case):
        rows = self._db.evidence(case)
        if not rows:
            return ""
        d = paths.data_dir() / "reports"
        d.mkdir(parents=True, exist_ok=True)
        safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in case)
        f = d / f"case-{safe}-{time.strftime('%Y%m%d-%H%M%S')}.md"
        f.write_text(fx.render_case_report(case, rows))
        f.chmod(0o600)
        return str(f)


# ================================================================ FILES
class FilesBridge(QObject):
    @Slot(result=str)
    def home(self):
        return str(Path.home())

    @Slot(str, bool, result="QVariant")
    def list(self, path, hidden):
        return jsonable(fs.list_dir(path or str(Path.home()), hidden))

    @Slot(str, str, result="QVariant")
    def search(self, root, query):
        return jsonable(fs.search(root, query))

    @Slot(str, str, result=str)
    def mkdir(self, parent, name):
        ok, msg = fs.make_dir(parent, name)
        return "" if ok else msg

    @Slot(str, str, result=str)
    def rename(self, path, name):
        ok, msg = fs.rename(path, name)
        return "" if ok else msg

    @Slot(str, str, result=str)
    def copy(self, path, dest):
        ok, msg = fs.copy(path, dest)
        return "" if ok else msg

    @Slot(str, result=str)
    def trash(self, path):
        ok, msg = fs.move_to_trash(path)
        return "" if ok else msg

    @Slot(result="QVariant")
    def storage(self):
        return jsonable(fs.storage_summary())

    @Slot(str, result=str)
    def open(self, path):
        if not os.path.exists(path):
            return "Not found"
        if not proc.which("xdg-open"):
            return "xdg-open not available"
        return "" if QProcess.startDetached("xdg-open", [path]) else "Could not open"


# ================================================================= APPS
class AppsBridge(QObject):
    changed = Signal()

    def __init__(self, db, config):
        super().__init__()
        self._db, self._config = db, config
        self._apps: list[dict] = []
        self.refresh()

    @Slot()
    def refresh(self):
        def done(apps):
            self._apps = apps
            self.changed.emit()
        run_async(de.installed_apps, done)

    @Property("QVariant", notify=changed)
    def apps(self):
        favs = set(self._config.get("applications.favorites", []))
        return jsonable([{**a, "favorite": a["id"] in favs} for a in self._apps])

    @Property("QVariant", notify=changed)
    def recent(self):
        ids = self._db.recent_apps(8)
        by_id = {a["id"]: a for a in self._apps}
        return jsonable([by_id[i] for i in ids if i in by_id])

    @Slot(str, result=str)
    def launch(self, app_id):
        app = next((a for a in self._apps if a["id"] == app_id), None)
        if not app:
            return "Application not found"
        argv = de.exec_to_argv(app["exec"])
        if not argv:
            return "Invalid Exec line"
        exe = shutil.which(argv[0])
        if not exe:
            return f"{argv[0]} not found"
        if app["terminal"]:
            term = shutil.which("konsole") or shutil.which("x-terminal-emulator")
            if not term:
                return "No terminal emulator available"
            argv, exe = [term, "-e", *argv], term
        ok = QProcess.startDetached(exe, argv[1:])
        if ok:
            self._db.touch_app(app_id)
            self.changed.emit()
        return "" if ok else f"Could not start {app['name']}"

    @Slot(str, result=bool)
    def available(self, app_id):
        return any(a["id"] == app_id for a in self._apps)

    @Slot(str)
    def toggleFavorite(self, app_id):
        favs = list(self._config.get("applications.favorites", []))
        if app_id in favs:
            favs.remove(app_id)
        else:
            favs.append(app_id)
        self._config.set("applications.favorites", favs)
        self.changed.emit()


# =================================================================== AI
class AIBridge(QObject):
    reply = Signal("QVariant")
    busyChanged = Signal()
    voiceChanged = Signal()
    partialTranscript = Signal(str)
    finalTranscript = Signal(str)
    voiceError = Signal(str)
    voiceLevel = Signal(float)    # 0..1 microphone loudness, for the visualiser
    _heard = Signal(str)          # listener thread -> UI thread
    _failed = Signal(str)
    _lvl = Signal(float)          # listener thread -> UI thread

    def __init__(self, config, db, monitor):
        super().__init__()
        self._config, self._db = config, db
        self._assistant = Assistant(config, db, snapshot_getter=monitor.snapshot_dict)
        self._busy = False
        self._listener: voice.Listener | None = None
        self._tts: QProcess | None = None      # the audible process (player or espeak)
        self._tts_src: QProcess | None = None  # piper synthesiser feeding the player
        self._from_voice = False
        self._resume_after_speech = False
        self._voice_status = voice.status(self.voiceLanguage)
        self._heard.connect(self._on_heard, Qt.QueuedConnection)
        self._failed.connect(self._on_voice_failed, Qt.QueuedConnection)
        self._lvl.connect(self.voiceLevel, Qt.QueuedConnection)

    @Property(bool, notify=busyChanged)
    def busy(self):
        return self._busy

    @Property(str, notify=busyChanged)
    def providerName(self):
        return self._assistant.provider_name()

    # ------------------------------------------------------------ voice state
    @Property(bool, notify=voiceChanged)
    def ttsAvailable(self):
        return self._voice_status["tts"]

    @Property(bool, notify=voiceChanged)
    def voiceInputAvailable(self):
        return self._voice_status["stt"]

    @Property(str, notify=voiceChanged)
    def voiceReason(self):
        return self._voice_status["reason"]

    @Property(str, notify=voiceChanged)
    def ttsEngine(self):
        return self._voice_status.get("tts_engine", "")

    @Property(str, notify=voiceChanged)
    def voiceLanguage(self):
        lang = self._config.get("ai.voice_language", "en")
        return lang if lang in voice.LANGS else "en"

    @Property(bool, notify=voiceChanged)
    def listening(self):
        return bool(self._listener and self._listener.running)

    @Property(bool, notify=voiceChanged)
    def speaking(self):
        return bool(self._tts and self._tts.state() != QProcess.NotRunning)

    @Property(bool, notify=voiceChanged)
    def conversation(self):
        return bool(self._config.get("ai.voice_conversation", False))

    @Slot(str)
    def setVoiceLanguage(self, lang):
        if lang in voice.LANGS and self._config.set("ai.voice_language", lang):
            was = self.listening
            self.stopListening()
            self._voice_status = voice.status(lang)
            self.voiceChanged.emit()
            if was:
                self.startListening()

    @Slot(bool)
    def setConversation(self, on):
        self._config.set("ai.voice_conversation", bool(on))
        self.voiceChanged.emit()

    @Slot()
    def refreshVoice(self):
        self._voice_status = voice.status(self.voiceLanguage)
        self.voiceChanged.emit()

    @Slot()
    def startListening(self):
        if self.listening:
            return
        self._voice_status = voice.status(self.voiceLanguage)
        if not self._voice_status["stt"]:
            self.voiceError.emit(self._voice_status["reason"])
            self.voiceChanged.emit()
            return
        self.stopSpeaking()
        self._listener = voice.Listener(self.voiceLanguage, self.partialTranscript.emit,
                                        self._heard.emit, self._failed.emit, on_level=self._lvl.emit)
        self._listener.start()
        QTimer.singleShot(50, self.voiceChanged.emit)

    @Slot()
    def stopListening(self):
        if self._listener:
            self._listener.stop()
            self._listener = None
        self._resume_after_speech = False
        self.voiceChanged.emit()

    @Slot()
    def toggleListening(self):
        self.stopListening() if self.listening else self.startListening()

    def _on_heard(self, text):
        text = (text or "").strip()
        if not text:
            return
        self.finalTranscript.emit(text)
        if self.conversation and self._listener:
            # pause the microphone while the answer is spoken, to avoid hearing ourselves
            self._listener.stop()
            self._listener = None
            self._resume_after_speech = True
            self.voiceChanged.emit()
        self._from_voice = True
        self.ask(text)

    def _on_voice_failed(self, msg):
        self._listener = None
        self.voiceChanged.emit()
        self.voiceError.emit(msg)

    # ------------------------------------------------------------ chat
    @Slot(str)
    def ask(self, text):
        if self._busy:
            return
        self._busy = True
        self.busyChanged.emit()
        spoken, self._from_voice = self._from_voice, False

        def done(r):
            self._busy = False
            self.busyChanged.emit()
            d = r.to_dict()
            self.reply.emit(jsonable(d))
            if self._config.get("ai.tts_enabled", False) or (spoken and self.conversation):
                self._speak(d["text"], d.get("language", "en"))
            elif self._resume_after_speech:
                self._resume_after_speech = False
                self.startListening()

        def fail(e):
            self._busy = False
            self.busyChanged.emit()
            self.reply.emit({"text": f"Assistant error: {e}", "category": "information", "source": "offline",
                             "tool": None, "action": None, "suggestions": [], "language": "en"})
            if self._resume_after_speech:
                self._resume_after_speech = False
                self.startListening()

        run_async(lambda: self._assistant.handle(text), done, fail)

    @Slot(str)
    def speak(self, text):
        from ..ai.persian import has_persian
        self._speak(text, "fa" if has_persian(text) else "en")

    def _speak(self, text, lang):
        plan = voice.tts_plan(text, lang)
        if not plan:
            self._after_speech()
            return
        self.stopSpeaking()
        if plan["engine"] == "piper":
            player = voice.audio_player_argv(plan["rate"])
            if not player:
                # synthesised audio but nothing to play it with: fall back to espeak
                plan = {"engine": "espeak", "bin": voice.proc.which("espeak-ng") or voice.proc.which("espeak"),
                        "args": voice.tts_argv(text, lang)[1:] if voice.tts_argv(text, lang) else None}
                if not plan["bin"] or not plan["args"]:
                    self._after_speech()
                    return
        if plan["engine"] == "piper":
            synth = QProcess(self)
            play = QProcess(self)
            synth.setStandardOutputProcess(play)         # piper raw audio -> player stdin
            play.finished.connect(lambda *_: self._speech_done(play))
            play.start(player[0], player[1:])
            synth.start(plan["bin"], plan["args"])
            synth.write(plan["stdin"].encode("utf-8"))
            synth.closeWriteChannel()
            self._tts_src, self._tts = synth, play
        else:   # espeak-ng plays by itself
            p = QProcess(self)
            p.finished.connect(lambda *_: self._speech_done(p))
            p.start(plan["bin"], plan["args"])
            self._tts = p
        self.voiceChanged.emit()

    def _speech_done(self, p):
        if self._tts is p:
            self._tts = None
            src, self._tts_src = self._tts_src, None
            if src and src.state() != QProcess.NotRunning:
                src.kill()
            if src:
                src.deleteLater()
        p.deleteLater()
        self.voiceChanged.emit()
        self._after_speech()

    def _after_speech(self):
        if self._resume_after_speech:
            self._resume_after_speech = False
            self.startListening()

    @Slot()
    def stopSpeaking(self):
        self._resume_after_speech = False
        for p in (self._tts_src, self._tts):
            if p and p.state() != QProcess.NotRunning:
                p.kill()

    def shutdown(self):
        self.stopListening()
        self.stopSpeaking()

    @Slot(str, result="QVariant")
    def classifyCommand(self, cmd):
        from ..ai.safety import command_risk, is_destructive
        return {"risk": command_risk(cmd).value, "destructive": is_destructive(cmd)}

    @Slot(str, str, result=bool)
    def saveApiKey(self, env_name, value):
        return providers.store_secret(env_name, value) if value else False

    @Slot(str, result=bool)
    def hasApiKey(self, env_name):
        return bool(providers.read_secret(env_name))

    @Slot()
    def clearHistory(self):
        self._db.clear_ai_history()
        self._assistant.history.clear()

    @Slot()
    def providerChanged(self):
        self.busyChanged.emit()

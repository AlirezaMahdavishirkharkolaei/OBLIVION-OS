import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"

// Read-only digital forensics: metadata, hashing, log analysis, timeline, cases.
Item {
    id: root
    signal navigate(string screen)
    property var meta: null
    property var hashes: null
    property bool hashing: false
    property var logResult: null
    property var timeline: []
    property var cases: Forensics.cases()
    property string currentCase: cases.length ? cases[0] : ""
    property var evidence: currentCase ? Forensics.evidence(currentCase) : []
    property int tab: 0
    function applyParams(p) { if (p && p.path) { filePath.text = p.path; analyze() } }
    function analyze() {
        meta = Forensics.metadata(filePath.text); hashes = null
        if (meta.error) { App.postNotification("warning", "Forensics", meta.error); meta = null }
    }
    Connections {
        target: Forensics
        function onHashDone(r, err) { root.hashing = false; if (err) App.postNotification("warning", "Hashing failed", err); else root.hashes = r }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.sp(3)
        ScreenHeader {
            Layout.fillWidth: true
            icon: "forensics"; title: "Digital Forensics"; subtitle: "Read-only analysis (O_RDONLY, O_NOATIME) · evidence is never modified"
            Badge { text: "READ-ONLY"; level: "ok" }
        }
        RowLayout {
            Layout.fillWidth: true
            OTextField { id: filePath; Layout.fillWidth: true; icon: "file"; placeholderText: "Path to a file, log or directory"; onAccepted: root.analyze() }
            NeonButton { text: "Analyze"; icon: "search"; enabled: filePath.text.length > 0; onClicked: root.analyze() }
            NeonButton { text: "Hash"; icon: "hash"; enabled: root.meta !== null && root.meta.type === "file"; busy: root.hashing
                         onClicked: { root.hashing = true; Forensics.hash(filePath.text) } }
            NeonButton { text: "Analyze log"; icon: "report"; enabled: root.meta !== null && root.meta.type === "file"
                         onClicked: { root.logResult = Forensics.analyzeLog(filePath.text, pattern.text); root.tab = 1 } }
            NeonButton { text: "Timeline"; icon: "clock"; enabled: root.meta !== null && root.meta.type === "directory"
                         onClicked: { root.timeline = Forensics.timeline(filePath.text); root.tab = 2 } }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: Theme.sp(3)
            ColumnLayout {
                Layout.preferredWidth: root.width * 0.38; Layout.fillWidth: false; Layout.fillHeight: true
                spacing: Theme.sp(3)
                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    title: "Metadata"; icon: "info"
                    Column {
                        anchors.fill: parent; spacing: 2; visible: root.meta !== null
                        KeyValue { width: parent.width; label: "Path"; mono: true; value: root.meta ? root.meta.path : "" }
                        KeyValue { width: parent.width; label: "Type"; value: root.meta ? root.meta.type + " · " + root.meta.file_type : "" }
                        KeyValue { width: parent.width; label: "Size"; value: root.meta ? root.meta.size + " bytes" : "" }
                        KeyValue { width: parent.width; label: "Mode"; mono: true; value: root.meta ? root.meta.mode : "" }
                        KeyValue { width: parent.width; label: "Owner"; value: root.meta ? root.meta.owner + ":" + root.meta.group : "" }
                        KeyValue { width: parent.width; label: "Inode / links"; value: root.meta ? root.meta.inode + " / " + root.meta.links : "" }
                        KeyValue { width: parent.width; label: "Modified (mtime)"; value: root.meta ? root.meta.mtime : "" }
                        KeyValue { width: parent.width; label: "Accessed (atime)"; value: root.meta ? root.meta.atime : "" }
                        KeyValue { width: parent.width; label: "Changed (ctime)"; value: root.meta ? root.meta.ctime : "" }
                        KeyValue { width: parent.width; label: "Magic bytes"; mono: true; value: root.meta ? root.meta.magic_hex : "" }
                    }
                    Text { anchors.centerIn: parent; visible: root.meta === null; text: "Enter a path and press Analyze"; color: Theme.textMuted; font.family: Theme.uiFont }
                }
                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: false; Layout.preferredHeight: Theme.sp(40)
                    title: "Hashes"; icon: "hash"
                    Column {
                        anchors.fill: parent; spacing: Theme.sp(1)
                        Repeater {
                            model: ["md5", "sha1", "sha256"]
                            Column { width: parent.width
                                SectionLabel { text: modelData }
                                TextEdit { width: parent.width; readOnly: true; selectByMouse: true; wrapMode: TextEdit.WrapAnywhere
                                           text: root.hashes ? root.hashes[modelData] : (root.hashing ? "computing…" : "—")
                                           color: Theme.iceBlue; font { family: Theme.monoFont; pixelSize: Theme.fontXs + 1 } } }
                        }
                    }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true; Layout.fillHeight: true
                spacing: Theme.sp(3)
                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    title: ["Evidence case", "Log analysis", "Timeline"][root.tab]; icon: "report"
                    headerRight: [ TabBarO { model: ["Case", "Log", "Timeline"]; currentIndex: root.tab; onCurrentIndexChanged: root.tab = currentIndex } ]
                    // --- case
                    ColumnLayout {
                        anchors.fill: parent; visible: root.tab === 0; spacing: Theme.sp(2)
                        RowLayout {
                            Layout.fillWidth: true
                            OTextField { id: caseName; Layout.preferredWidth: Theme.sp(50); placeholderText: "Case name"; text: root.currentCase }
                            OTextField { id: note; Layout.fillWidth: true; placeholderText: "Note (optional)" }
                            NeonButton { text: "Add evidence"; icon: "plus"; enabled: root.meta !== null && caseName.text.length > 0
                                onClicked: { var e = Forensics.addEvidence(caseName.text, root.meta.path, root.hashes ? root.hashes.sha256 : "", note.text)
                                             if (e) App.postNotification("warning", "Evidence", e); else { root.cases = Forensics.cases(); root.currentCase = caseName.text; root.evidence = Forensics.evidence(root.currentCase); note.text = "" } } }
                            NeonButton { text: "Export report"; icon: "export"; variant: "ghost"; enabled: root.evidence.length > 0
                                onClicked: App.postNotification("ok", "Case report exported", Forensics.exportCase(root.currentCase)) }
                        }
                        RowLayout { Layout.fillWidth: true; visible: root.cases.length > 1
                            SectionLabel { text: "Cases" }
                            Repeater { model: root.cases; NeonButton { compact: true; variant: "ghost"; text: modelData; checked: modelData === root.currentCase
                                       onClicked: { root.currentCase = modelData; caseName.text = modelData; root.evidence = Forensics.evidence(modelData) } } } }
                        DataTable {
                            Layout.fillWidth: true; Layout.fillHeight: true
                            rows: root.evidence; emptyText: "No evidence in this case. Analyze a file (and hash it) then Add evidence."
                            columns: [ { title: "Added", role: "time", width: 0.16 }, { title: "Path", role: "path", width: 0.38, mono: true },
                                       { title: "SHA-256", role: "sha256", width: 0.3, mono: true }, { title: "Note", role: "note", width: 0.16 } ]
                        }
                    }
                    // --- log
                    ColumnLayout {
                        anchors.fill: parent; visible: root.tab === 1; spacing: Theme.sp(2)
                        RowLayout { Layout.fillWidth: true
                            OTextField { id: pattern; Layout.fillWidth: true; icon: "search"; placeholderText: "Optional filter text (default: errors and critical lines)" }
                            NeonButton { text: "Run"; icon: "play"; enabled: root.meta !== null && root.meta.type === "file"
                                         onClicked: root.logResult = Forensics.analyzeLog(filePath.text, pattern.text) } }
                        Row {
                            spacing: Theme.sp(4); visible: root.logResult !== null && !root.logResult.error
                            Repeater { model: ["critical", "error", "warning", "info"]
                                StatusIndicator { level: modelData === "error" ? "critical" : modelData; label: modelData
                                                  value: root.logResult && root.logResult.severity ? (root.logResult.severity[modelData] || 0) + "" : "0" } }
                            Text { text: root.logResult && root.logResult.top_ips ? "Top IPs: " + root.logResult.top_ips.slice(0, 4).map(x => x[0] + " (" + x[1] + ")").join(", ") : ""
                                   color: Theme.textSecondary; font { family: Theme.monoFont; pixelSize: Theme.fontXs + 1 } anchors.verticalCenter: parent.verticalCenter }
                        }
                        DataTable {
                            Layout.fillWidth: true; Layout.fillHeight: true
                            rows: root.logResult && root.logResult.matches ? root.logResult.matches : []
                            emptyText: root.logResult && root.logResult.error ? root.logResult.error : "No matching lines"
                            columns: [ { title: "Line", role: "line_no", width: 0.08, mono: true }, { title: "Level", role: "severity", width: 0.1, color: v => Theme.stateColor(v === "error" ? "critical" : v) },
                                       { title: "Text", role: "text", width: 0.82, mono: true } ]
                        }
                    }
                    // --- timeline
                    ColumnLayout {
                        anchors.fill: parent; visible: root.tab === 2; spacing: Theme.sp(2)
                        Canvas {
                            id: tlChart
                            Layout.fillWidth: true; Layout.fillHeight: false; Layout.preferredHeight: Theme.sp(16)
                            onVisibleChanged: requestPaint()
                            Connections { target: root; function onTimelineChanged() { tlChart.requestPaint() } }
                            onPaint: {
                                var ctx = getContext("2d"); ctx.reset()
                                var ev = root.timeline; if (!ev.length) return
                                var t0 = ev[ev.length - 1].ts, t1 = ev[0].ts, span = Math.max(1, t1 - t0)
                                ctx.strokeStyle = Theme.border; ctx.beginPath(); ctx.moveTo(0, height - 10); ctx.lineTo(width, height - 10); ctx.stroke()
                                for (var i = 0; i < ev.length; i++) {
                                    var x = (ev[i].ts - t0) / span * (width - 4) + 2
                                    ctx.fillStyle = ev[i].kind === "modified" ? Theme.cyan : ev[i].kind === "changed" ? Theme.orange : Theme.steelBlue
                                    ctx.fillRect(x, ev[i].kind === "modified" ? 4 : ev[i].kind === "changed" ? 18 : 32, 2, 10)
                                }
                            }
                        }
                        Row { spacing: Theme.sp(4)
                            Repeater { model: [["modified", Theme.cyan], ["changed", Theme.orange], ["accessed", Theme.steelBlue]]
                                Row { spacing: 4; Rectangle { width: 10; height: 10; color: modelData[1]; anchors.verticalCenter: parent.verticalCenter }
                                      Text { text: modelData[0]; color: Theme.textSecondary; font { family: Theme.uiFont; pixelSize: Theme.fontXs } } } } }
                        DataTable {
                            Layout.fillWidth: true; Layout.fillHeight: true
                            rows: root.timeline; emptyText: "Analyze a directory, then press Timeline"
                            columns: [ { title: "Time", role: "time", width: 0.2 }, { title: "Event", role: "kind", width: 0.12 }, { title: "Path", role: "path", width: 0.68, mono: true } ]
                        }
                    }
                }
            }
        }
    }
}

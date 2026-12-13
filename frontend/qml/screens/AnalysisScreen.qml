import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"
import "../components"

// Risk analysis: structured scan results, captures and logs -> CVE matching,
// ranked findings, defensive advice, PDF/HTML reports and questions about the results.
// It only reads and suggests; scans and system changes stay in their own confirmed workflows.
Item {
    id: root
    signal navigate(string screen)
    property var sources: Analysis.sources()
    property var picked: ({})
    property var res: Analysis.result || ({})
    property var findings: res.findings || []
    property int sel: 0
    readonly property var finding: findings[sel] || null
    property var cve: Analysis.cveInfo()
    property var llm: Analysis.llmStatus()
    property string answer: ""
    property bool asking: false
    readonly property var sevColor: ({ critical: Theme.red, high: "#FF7A3D", medium: Theme.orange, low: Theme.iceBlue, info: Theme.textMuted })
    function refresh() { sources = Analysis.sources(); cve = Analysis.cveInfo(); llm = Analysis.llmStatus() }
    function pickedIds() { var o = []; for (var k in picked) if (picked[k]) o.push(parseInt(k)); return o }
    function ask(q) { if (!q.trim().length) return; root.asking = true; root.answer = ""; AI.ask(q) }
    Component.onCompleted: { var p = {}; for (var i = 0; i < Math.min(3, sources.length); ++i) p[sources[i].id] = true; picked = p }
    Connections { target: Analysis; function onChanged() { root.sel = 0; root.refresh() } }
    Connections { target: AI
        function onReply(r) { if (root.asking) { root.answer = r.text; root.asking = false } }
        function onFinalTranscript(t) { if (root.visible) { root.asking = true; askField.text = t } } }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.sp(3)
        ScreenHeader {
            Layout.fillWidth: true
            icon: "report"; title: "Risk Analysis"; subtitle: "Analysis and advice only · scans and changes always need your confirmation elsewhere"
            Badge { text: root.cve.available ? "CVE DB " + (root.cve.cves || "?") + " · " + (root.cve.built || "") : "NO CVE DATABASE"; level: root.cve.available ? "ok" : "warning" }
            Badge { text: root.llm.available ? "LOCAL AI " + root.llm.model : "LOCAL AI OFF"; level: root.llm.available ? "ok" : "unknown"
                    OToolTip { visible: hh.hovered && !root.llm.available; text: root.llm.reason || "" } HoverHandler { id: hh } }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: false; Layout.preferredHeight: Theme.sp(win.compact ? 46 : 52)
            spacing: Theme.sp(3)
            GlassPanel {
                Layout.preferredWidth: Theme.sp(win.compact ? 92 : 110); Layout.fillWidth: false; Layout.fillHeight: true
                title: "Data to analyse"; icon: "files"
                headerRight: [ NeonButton { icon: "refresh"; compact: true; variant: "ghost"; onClicked: root.refresh() } ]
                ColumnLayout {
                    anchors.fill: parent; spacing: Theme.sp(1)
                    ListView {
                        Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 1
                        model: root.sources
                        delegate: Rectangle {
                            width: ListView.view.width; height: Theme.sp(8); radius: Theme.radiusSm
                            color: root.picked[modelData.id] ? Theme.selected : "transparent"
                            RowLayout { anchors { fill: parent; leftMargin: Theme.sp(2); rightMargin: Theme.sp(2) }
                                OIcon { name: root.picked[modelData.id] ? "check" : "plus"; size: Theme.iconSm }
                                Text { text: "#" + modelData.id + " " + modelData.profile + " · " + modelData.target; Layout.fillWidth: true; elide: Text.ElideRight
                                       color: Theme.textPrimary; font { family: Theme.uiFont; pixelSize: Theme.fontSm } }
                                Text { text: modelData.items + (modelData.kind === "nmap" ? " hosts" : modelData.kind === "nikto" ? " web" : modelData.kind === "wifi" ? " networks" : " alerts"); color: Theme.textMuted
                                       font { family: Theme.uiFont; pixelSize: Theme.fontXs } } }
                            MouseArea { anchors.fill: parent; onClicked: { var p = Object.assign({}, root.picked); p[modelData.id] = !p[modelData.id]; root.picked = p } }
                        }
                        Text { anchors.centerIn: parent; visible: root.sources.length === 0; width: parent.width - Theme.sp(4); wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter
                               text: "No structured results yet. Run an authorized Nmap/Nikto scan (Penetration Testing) or a Suricata job (Security Center → Blue team)."
                               color: Theme.textMuted; font { family: Theme.uiFont; pixelSize: Theme.fontXs } }
                    }
                    RowLayout { Layout.fillWidth: true
                        OTextField { id: pcapField; Layout.fillWidth: true; icon: "network"; placeholderText: "Optional capture file (.pcap)" }
                        OSwitch { id: journalSw; text: "System logs"; checked: true } }
                    NeonButton { Layout.fillWidth: true; text: Analysis.busy ? "Analysing…" : "Analyse"; icon: "play"; busy: Analysis.busy
                                 enabled: !Analysis.busy && (root.pickedIds().length > 0 || pcapField.text.length > 0 || journalSw.checked)
                                 onClicked: Analysis.analyze(root.pickedIds(), pcapField.text, journalSw.checked) }
                }
            }
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                title: "Executive summary"; icon: "report"
                headerRight: [ NeonButton { text: "HTML"; icon: "export"; compact: true; variant: "ghost"; enabled: root.findings.length > 0 || !!root.res.summary
                                            onClicked: root.exported(Analysis.exportReport("html", scopeField.text)) },
                               NeonButton { text: "PDF"; icon: "export"; compact: true; enabled: root.findings.length > 0 || !!root.res.summary
                                            onClicked: root.exported(Analysis.exportReport("pdf", scopeField.text)) } ]
                RowLayout {
                    anchors.fill: parent; spacing: Theme.sp(4)
                    Column {
                        spacing: Theme.sp(1)
                        Text { text: (root.res.overall || "—").toUpperCase(); color: root.sevColor[root.res.overall] || Theme.textMuted
                               font { family: Theme.displayFont; pixelSize: Theme.fontXl; weight: Font.Bold } }
                        Repeater { model: ["critical", "high", "medium", "low"]
                            Row { spacing: Theme.sp(2)
                                Rectangle { width: Theme.sp(3); height: width; radius: 2; color: root.sevColor[modelData]; anchors.verticalCenter: parent.verticalCenter }
                                Text { text: modelData + "  " + ((root.res.counts || {})[modelData] || 0); color: Theme.textSecondary; font { family: Theme.uiFont; pixelSize: Theme.fontSm } } } }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true; Layout.fillHeight: true
                        ScrollText { Layout.fillWidth: true; Layout.fillHeight: true; autoScroll: false
                                     text: root.res.error ? "Analysis failed: " + root.res.error : (root.res.summary || "Choose data on the left and press Analyse.") }
                        OTextField { id: scopeField; Layout.fillWidth: true; icon: "lock"; placeholderText: "Report scope / engagement (e.g. Lab 10.0.0.0/24, contract #42)" }
                    }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: Theme.sp(3)
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                title: "Findings, ranked (" + root.findings.length + ")"; icon: "warning"
                DataTable {
                    anchors.fill: parent; rows: root.findings; currentIndex: root.sel; onSelected: (i, r) => root.sel = i
                    emptyText: "No findings yet"
                    columns: [ { title: "Severity", role: "severity", width: 0.12, color: v => root.sevColor[v] || Theme.textMuted, format: v => v.toUpperCase() },
                               { title: "Score", role: "score", width: 0.08, mono: true },
                               { title: "Finding", role: "title", width: 0.5 },
                               { title: "Asset", role: "asset", width: 0.2, mono: true },
                               { title: "Source", role: "source", width: 0.1 } ]
                }
            }
            GlassPanel {
                Layout.preferredWidth: Theme.sp(win.compact ? 86 : 104); Layout.fillWidth: false; Layout.fillHeight: true
                title: "Details & remediation"; icon: "security"
                ScrollText { anchors.fill: parent; autoScroll: false
                    text: !root.finding ? "Select a finding." :
                          root.finding.title + "\n\nSeverity: " + root.finding.severity.toUpperCase() + " (" + root.finding.score + ")\nAsset: " + root.finding.asset
                          + "\nSource: " + root.finding.source + (root.finding.evidence ? "\nEvidence: " + root.finding.evidence : "")
                          + "\n\nRemediation:\n" + root.finding.recommendation
                          + ((root.finding.cves || []).length ? "\n\nPossible CVEs (confirm with vendor advisories):\n"
                             + root.finding.cves.map(c => "• " + c.id + (c.score ? " CVSS " + c.score : "") + (c.summary ? "\n  " + c.summary : "")).join("\n") : "") }
            }
        }
        GlassPanel {
            Layout.fillWidth: true; Layout.fillHeight: false; Layout.preferredHeight: Theme.sp(win.compact ? 36 : 40)
            title: "Ask about these results"; icon: "ai"
            ColumnLayout {
                anchors.fill: parent; spacing: Theme.sp(1)
                RowLayout { Layout.fillWidth: true
                    OTextField { id: askField; Layout.fillWidth: true; icon: "ai"; placeholderText: "e.g. What is the most dangerous issue on this network?  ·  خطرناک‌ترین مشکل این شبکه چیست؟"
                                 onAccepted: root.ask(text) }
                    NeonButton { icon: AI.listening ? "stop" : "mic"; variant: AI.listening ? "danger" : "ghost"; enabled: AI.voiceInputAvailable || AI.listening
                                 tooltip: AI.voiceInputAvailable ? "Ask by voice" : "Voice input not available: " + AI.voiceReason; onClicked: AI.toggleListening() }
                    NeonButton { text: "Ask"; icon: "send"; busy: AI.busy; onClicked: root.ask(askField.text) } }
                ScrollText { Layout.fillWidth: true; Layout.fillHeight: true; autoScroll: false
                             text: root.asking ? "Thinking… (the local model may need a few seconds to load the first time)" : (root.answer || "Answers use the ranked findings above. The assistant only explains and suggests.") }
            }
        }
    }
    function exported(path) {
        if (path.indexOf("Error:") === 0) { App.postNotification("warning", "Report", path.slice(7)); return }
        App.postNotification("ok", "Report saved", path)
        Analysis.openFile(path)
    }
}

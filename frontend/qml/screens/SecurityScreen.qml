import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"
import "../widgets"

// Security posture, firewall, integrity checks, events, alerts and scan history.
Item {
    id: root
    signal navigate(string screen)
    property var events: Security.events(150)
    property var ports: Security.listeningPorts()
    property var history: Security.scanHistory()
    property var auth: Security.authEvents()
    property int tab: 0
    function refresh() { events = Security.events(150); ports = Security.listeningPorts(); history = Security.scanHistory(); auth = Security.authEvents() }
    Connections { target: Security; function onEventsChanged() { root.refresh() } }
    readonly property var alerts: (Security.checks || []).filter(c => c.state === "warning" || c.state === "critical")

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.sp(3)
        ScreenHeader {
            Layout.fillWidth: true
            icon: "security"; title: "Security Center"; subtitle: "Blue team · local posture checks are read-only · last audit: " + Security.lastRun
            NeonButton { text: "Run audit"; icon: "refresh"; busy: Security.busy; onClicked: Security.runChecks() }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: false; Layout.preferredHeight: Theme.sp(40)
            spacing: Theme.sp(3)
            GlassPanel {
                Layout.preferredWidth: Theme.sp(80); Layout.fillWidth: false; Layout.fillHeight: true
                title: "Overall status"; icon: "security"
                RowLayout {
                    anchors.fill: parent; spacing: Theme.sp(4)
                    Item {
                        Layout.preferredWidth: Theme.sp(24); Layout.preferredHeight: Theme.sp(24)
                        HolographicRing { anchors.centerIn: parent; radius: Theme.sp(11); thickness: 3; segments: 4; gap: 16; duration: 20000; color: Theme.stateColor(Security.overall) }
                        OIcon { anchors.centerIn: parent; name: Security.overall === "ok" ? "check" : "warning"; size: Theme.iconLg }
                    }
                    Column {
                        Layout.fillWidth: true
                        Text { text: Security.overall === "ok" ? "System is secure" : Security.overall === "warning" ? "Review recommended" : Security.overall === "critical" ? "Action required" : "Status unknown"
                               color: Theme.stateColor(Security.overall); width: parent.width; wrapMode: Text.Wrap; font { family: Theme.displayFont; pixelSize: Theme.fontMd; weight: Font.Bold } }
                        Text { text: root.alerts.length + " alert(s) · " + (Security.checks || []).length + " checks"; color: Theme.textSecondary; font { family: Theme.uiFont; pixelSize: Theme.fontSm } }
                        Text { text: "Unknown = needs privileges or unsupported; never guessed."; color: Theme.textMuted; font { family: Theme.uiFont; pixelSize: Theme.fontXs } }
                    }
                }
            }
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                title: "Integrity & hardening checks"; icon: "check"
                ListView {
                    anchors.fill: parent; clip: true; spacing: 2
                    model: Security.checks
                    delegate: RowLayout {
                        width: ListView.view.width; height: Theme.sp(7)
                        StatusIndicator { level: modelData.state; dot: 5 }
                        Text { text: modelData.name; color: Theme.textPrimary; Layout.preferredWidth: Theme.sp(50); elide: Text.ElideRight; font { family: Theme.uiFont; pixelSize: Theme.fontSm; weight: Font.DemiBold } }
                        Text { text: modelData.detail; color: Theme.textSecondary; Layout.fillWidth: true; elide: Text.ElideRight; font { family: Theme.uiFont; pixelSize: Theme.fontSm } }
                    }
                }
            }
        }
        GlassPanel {
            Layout.fillWidth: true; Layout.preferredHeight: alertCol.implicitHeight + Theme.sp(14)
            visible: root.alerts.length > 0
            title: "Alerts & recommendations"; icon: "warning"; accent: Theme.orange
            Column {
                id: alertCol
                anchors { left: parent.left; right: parent.right; top: parent.top }
                spacing: Theme.sp(1)
                Repeater {
                    model: root.alerts
                    RowLayout {
                        width: parent.width
                        Text { text: "▲ " + modelData.name + ": " + modelData.detail; color: Theme.stateColor(modelData.state); Layout.fillWidth: true; elide: Text.ElideRight
                               font { family: Theme.uiFont; pixelSize: Theme.fontSm; weight: Font.DemiBold } }
                        Text { text: modelData.hint; color: Theme.textSecondary; font { family: Theme.monoFont; pixelSize: Theme.fontXs + 1 } }
                        NeonButton { visible: modelData.hint.indexOf("sudo ") >= 0 || modelData.hint.indexOf("Run '") >= 0; compact: true; variant: "ghost"; text: "To terminal"
                                     onClicked: { var m = modelData.hint.match(/(sudo .*|Run '([^']+)')/); App.sendToTerminal(m[2] ? m[2] : m[1].replace(/'$/, "")) } }
                    }
                }
            }
        }
        GlassPanel {
            Layout.fillWidth: true; Layout.fillHeight: true
            title: ["Security events", "Listening ports", "Authentication log", "Scan history", "Blue team toolkit"][root.tab]; icon: root.tab === 4 ? "security" : "history"
            headerRight: [ TabBarO { model: ["Events", "Ports", "Auth log", "Scans", "Blue team"]; currentIndex: root.tab; onCurrentIndexChanged: root.tab = currentIndex },
                           NeonButton { icon: "refresh"; compact: true; variant: "ghost"; onClicked: root.refresh() } ]
            BlueTeamPanel { anchors.fill: parent; visible: root.tab === 4 }
            DataTable {
                anchors.fill: parent; visible: root.tab === 0; rows: root.events
                columns: [ { title: "Time", role: "time", width: 0.18 }, { title: "Severity", role: "severity", width: 0.1, color: v => Theme.stateColor(v) },
                           { title: "Source", role: "source", width: 0.12 }, { title: "Message", role: "message", width: 0.6 } ]
            }
            DataTable {
                anchors.fill: parent; visible: root.tab === 1; rows: root.ports; emptyText: "No listening sockets visible (may need privileges)"
                columns: [ { title: "Address", role: "ip", width: 0.3, mono: true }, { title: "Port", role: "port", width: 0.15, mono: true },
                           { title: "Process", role: "process", width: 0.3 }, { title: "Exposure", role: "exposed", width: 0.25, format: v => v ? "EXTERNAL" : "local only", color: v => v ? Theme.orange : Theme.green } ]
            }
            DataTable {
                anchors.fill: parent; visible: root.tab === 2; rows: root.auth; emptyText: "No journal access or no authentication events"
                columns: [ { title: "Severity", role: "severity", width: 0.1, color: v => Theme.stateColor(v) }, { title: "Entry", role: "line", width: 0.9, mono: true } ]
            }
            DataTable {
                anchors.fill: parent; visible: root.tab === 3; rows: root.history; emptyText: "No scans yet"
                columns: [ { title: "Time", role: "time", width: 0.18 }, { title: "Tool", role: "tool", width: 0.1 }, { title: "Profile", role: "profile", width: 0.17 },
                           { title: "Target", role: "target", width: 0.2, mono: true }, { title: "Authorized by", role: "authorized_by", width: 0.25 }, { title: "Exit", role: "exit_code", width: 0.1 } ]
            }
        }
    }
}

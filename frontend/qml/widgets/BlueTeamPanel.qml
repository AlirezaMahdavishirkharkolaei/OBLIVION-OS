import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"

// Blue-team toolkit: fixed, local defensive jobs. Unprivileged jobs run here;
// jobs that need root are handed to the terminal for the user to run with sudo.
Item {
    id: root
    property var jobs: BlueTeam.jobs()
    property int sel: 0
    readonly property var job: jobs[sel] || ({})
    property string output: ""
    property var result: null
    Connections {
        target: BlueTeam
        function onOutput(t) { root.output += t; if (root.output.length > 400000) root.output = root.output.slice(-300000) }
        function onFinished(r) { root.result = r; App.postNotification(r.level, "Blue team", r.headline) }
    }

    RowLayout {
        anchors.fill: parent
        spacing: Theme.sp(3)
        ListView {
            id: jobList
            Layout.preferredWidth: Theme.sp(88); Layout.fillWidth: false; Layout.fillHeight: true
            clip: true; spacing: 2
            model: root.jobs
            delegate: Rectangle {
                width: ListView.view.width; height: Theme.sp(12); radius: Theme.radiusSm
                color: index === root.sel ? Theme.selected : ma.containsMouse ? Theme.hover : "transparent"
                border.color: index === root.sel ? Theme.borderStrong : "transparent"
                RowLayout {
                    anchors { fill: parent; leftMargin: Theme.sp(2); rightMargin: Theme.sp(2) }
                    StatusIndicator { level: modelData.installed ? "ok" : "unknown"; dot: 4 }
                    Column {
                        Layout.fillWidth: true
                        Text { text: modelData.name; color: Theme.textPrimary; width: parent.width; elide: Text.ElideRight; font { family: Theme.uiFont; pixelSize: Theme.fontSm; weight: Font.DemiBold } }
                        Text { text: modelData.tool + (modelData.installed ? "" : " · not installed"); color: Theme.textMuted; font { family: Theme.uiFont; pixelSize: Theme.fontXs } }
                    }
                    Badge { visible: modelData.needs_root; text: "ROOT"; level: "warning" }
                }
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onClicked: { root.sel = index; root.result = null } }
            }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: Theme.sp(2)
            Text { text: root.job.description || ""; color: Theme.textSecondary; Layout.fillWidth: true; wrapMode: Text.Wrap; font { family: Theme.uiFont; pixelSize: Theme.fontSm } }
            Text { visible: !!root.job.notes; text: root.job.notes || ""; color: Theme.orange; Layout.fillWidth: true; wrapMode: Text.Wrap; font { family: Theme.uiFont; pixelSize: Theme.fontXs } }
            RowLayout {
                Layout.fillWidth: true
                visible: !!root.job.input_kind
                OTextField { id: pathField; Layout.fillWidth: true; icon: root.job.input_kind === "pcap" ? "network" : "folder"
                             placeholderText: root.job.input_kind === "pcap" ? "/path/to/capture.pcap" : "/home/user (folder or file to scan)" }
                OTextField { id: rulesField; visible: root.job.id === "yara-scan"; Layout.preferredWidth: Theme.sp(70); icon: "file"
                             placeholderText: "Rules: bundled OBLIVION starter rules" }
            }
            RowLayout {
                Layout.fillWidth: true
                NeonButton { visible: !root.job.needs_root; text: BlueTeam.busy ? "Stop" : "Run"; icon: BlueTeam.busy ? "stop" : "play"
                             variant: BlueTeam.busy ? "danger" : "primary"; enabled: root.job.installed || BlueTeam.busy
                             onClicked: { if (BlueTeam.busy) { BlueTeam.stop(); return }
                                          root.output = ""; root.result = null
                                          var e = BlueTeam.run(root.job.id, pathField.text, rulesField.text)
                                          if (e) App.postNotification("warning", root.job.name, e) } }
                NeonButton { visible: root.job.needs_root; text: "To terminal"; icon: "terminal"; enabled: root.job.installed
                             tooltip: "Insert the command into the terminal; review it and press Enter to run it with sudo"
                             onClicked: App.sendToTerminal(BlueTeam.command(root.job.id)) }
                Text { text: root.job.command || ""; color: Theme.textMuted; Layout.fillWidth: true; elide: Text.ElideRight; font { family: Theme.monoFont; pixelSize: Theme.fontXs } }
                Badge { visible: root.result !== null; text: root.result ? root.result.headline : ""; level: root.result ? root.result.level : "info" }
            }
            ScrollText { Layout.fillWidth: true; Layout.fillHeight: true
                         text: root.output || "Pick a defensive check on the left. Results are saved to the scan history." }
        }
    }
}

import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"
import "../widgets"

// Command-center overview: AI Core, posture tiles and quick actions.
Item {
    id: root
    signal navigate(string screen)
    readonly property var s: Monitor.snapshot || ({})
    property string lastAnswer: ""
    Connections { target: AI; function onReply(r) { root.lastAnswer = r.text } }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.sp(3)
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            AICore {
                id: core
                anchors.centerIn: parent
                width: Math.min(parent.width * 0.9, parent.height * 1.05); height: width
                mode: AI.busy ? "processing" : ask.activeFocus ? "listening" : "idle"
                activity: (root.s.cpu_percent || 0) / 100
            }
            Column {
                anchors.centerIn: parent
                anchors.verticalCenterOffset: core.height * 0.36
                spacing: Theme.sp(1)
                Text { anchors.horizontalCenter: parent.horizontalCenter; text: "OBLIVION <font color='" + Theme.accent + "'>OS</font>"; textFormat: Text.StyledText
                       color: Theme.textPrimary; font { family: Theme.displayFont; pixelSize: Math.max(Theme.fontXl, core.height * 0.065); weight: Font.Bold; letterSpacing: 4 } }
                Text { anchors.horizontalCenter: parent.horizontalCenter; text: "ANALYZE • PROTECT • PREVAIL"; color: Theme.iceBlue
                       font { family: Theme.uiFont; pixelSize: Math.max(Theme.fontSm, core.height * 0.025); weight: Font.DemiBold; letterSpacing: 5 } }
                Text { anchors.horizontalCenter: parent.horizontalCenter; text: "AI CORE · " + core.mode.toUpperCase() + " · " + AI.providerName.toUpperCase()
                       color: Theme.textMuted; font { family: Theme.monoFont; pixelSize: Theme.fontXs } }
            }
        }
        // ask bar
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: parent.width * 0.12; Layout.rightMargin: parent.width * 0.12
            spacing: Theme.sp(2)
            OTextField {
                id: ask
                Layout.fillWidth: true
                icon: "ai"
                placeholderText: "Ask the assistant… e.g. “analyze this system”"
                onAccepted: if (text.trim().length) { AI.ask(text); text = "" }
            }
            NeonButton { icon: "send"; enabled: ask.text.trim().length > 0 && !AI.busy; busy: AI.busy; onClicked: ask.accepted() }
            NeonButton { icon: "chevron-right"; variant: "ghost"; tooltip: "Open AI Assistant"; onClicked: root.navigate("assistant") }
        }
        Text {
            Layout.fillWidth: true
            Layout.leftMargin: parent.width * 0.12; Layout.rightMargin: parent.width * 0.12
            visible: root.lastAnswer !== ""
            text: root.lastAnswer
            color: Theme.textSecondary; wrapMode: Text.Wrap; maximumLineCount: 4; elide: Text.ElideRight
            font { family: Theme.uiFont; pixelSize: Theme.fontSm }
        }
        // tiles
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: false
            Layout.preferredHeight: Theme.sp(26)
            Layout.maximumHeight: Theme.sp(26)
            spacing: Theme.sp(3)
            Tile {
                title: "Security posture"; icon: "security"; screen: "security"
                value: Security.busy ? "CHECKING" : Security.overall.toUpperCase()
                level: Security.overall
                detail: (Security.checks || []).filter(c => c.state === "warning").length + " warnings · last audit " + Security.lastRun
            }
            Tile {
                title: "Network"; icon: "network"; screen: "network"
                value: Network.status.connected ? "CONNECTED" : "OFFLINE"
                level: Network.status.connected ? "ok" : "warning"
                detail: Network.status.gateway ? "gateway " + Network.status.gateway.gateway + " via " + Network.status.gateway.dev : "no default route"
            }
            Tile {
                title: "Uptime"; icon: "clock"; screen: "monitor"
                value: root.s.uptime_s === undefined || root.s.uptime_s === null ? "N/A"
                       : Math.floor(root.s.uptime_s / 3600) + "h " + Math.floor(root.s.uptime_s % 3600 / 60) + "m"
                level: "info"
                detail: (root.s.process_count || 0) + " processes · disk " + (root.s.disk_percent === null || root.s.disk_percent === undefined ? "N/A" : root.s.disk_percent.toFixed(0) + "%")
            }
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                title: "Quick actions"; icon: "play"
                Grid {
                    anchors.fill: parent
                    columns: 2; spacing: Theme.sp(2)
                    NeonButton { width: (parent.width - parent.spacing) / 2; compact: true; text: "Analyze"; icon: "ai"; onClicked: AI.ask("analyze this system") }
                    NeonButton { width: (parent.width - parent.spacing) / 2; compact: true; text: "Audit"; icon: "security"; onClicked: { Security.runChecks(); root.navigate("security") } }
                    NeonButton { width: (parent.width - parent.spacing) / 2; compact: true; text: "Discover"; icon: "network"; onClicked: root.navigate("network") }
                    NeonButton { width: (parent.width - parent.spacing) / 2; compact: true; text: "Hash file"; icon: "hash"; onClicked: root.navigate("forensics") }
                }
            }
        }
    }

    component Tile: GlassPanel {
        id: t
        property string value
        property string level
        property string detail
        property string screen
        Layout.fillWidth: true; Layout.fillHeight: true
        headerRight: [ StatusIndicator { level: t.level; dot: 5 } ]
        Column {
            anchors.fill: parent
            spacing: Theme.sp(1)
            Text { text: t.value; color: Theme.stateColor(t.level); font { family: Theme.displayFont; pixelSize: Theme.fontLg; weight: Font.Bold } }
            Text { text: t.detail; width: parent.width; color: Theme.textSecondary; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight
                   font { family: Theme.uiFont; pixelSize: Theme.fontSm } }
        }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.navigate(t.screen) }
    }
}

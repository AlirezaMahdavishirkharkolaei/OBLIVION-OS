import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"

// Top status bar: brand, system / security / network status, clock, controls.
Rectangle {
    id: root
    property bool compact: false
    signal settingsRequested()
    signal powerRequested()
    signal fullscreenToggled()
    signal lockRequested()
    signal statusClicked(string screen)
    height: Theme.sp(15)
    color: Qt.rgba(0.02, 0.035, 0.05, 0.86)
    Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 1
                gradient: Gradient { orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: "transparent" } GradientStop { position: 0.5; color: Theme.borderStrong } GradientStop { position: 1; color: "transparent" } } }

    readonly property var snap: Monitor.snapshot || ({})
    readonly property int health: snap.health === null || snap.health === undefined ? -1 : snap.health
    property date now: new Date()
    Timer { interval: 1000; running: true; repeat: true; onTriggered: root.now = new Date() }

    RowLayout {
        anchors { fill: parent; leftMargin: Theme.sp(5); rightMargin: Theme.sp(4) }
        spacing: Theme.sp(root.compact ? 4 : 8)
        Row {
            spacing: Theme.sp(3)
            Image { source: App.assetsUrl + "/branding/logos/oblivion-mark.svg"; width: Theme.sp(10); height: width; sourceSize: Qt.size(96, 96)
                    anchors.verticalCenter: parent.verticalCenter }
            Text { text: "OBLIVION"; color: Theme.textPrimary; anchors.verticalCenter: parent.verticalCenter
                   font { family: Theme.displayFont; pixelSize: Theme.fontLg; weight: Font.Bold; letterSpacing: 3 }
                   Text { text: " OS"; color: Theme.accent; anchors.left: parent.right; font: parent.font } }
        }
        Item { Layout.preferredWidth: Theme.sp(6) }
        Badge { text: "SIMULATION"; level: "simulation"; visible: App.simulation; Accessible.name: "Simulation mode: metrics are synthetic" }
        Item { Layout.fillWidth: true }
        StatusItem {
            label: "System Status"
            value: root.health < 0 ? "N/A" : root.health >= 80 ? "ONLINE" : root.health >= 50 ? "DEGRADED" : "CRITICAL"
            level: root.health < 0 ? "unknown" : root.health >= 80 ? "ok" : root.health >= 50 ? "warning" : "critical"
            icon: "monitor"; onClicked: root.statusClicked("monitor")
        }
        StatusItem {
            label: "Security"
            value: Security.busy ? "CHECKING" : Security.overall === "ok" ? "PROTECTED" : Security.overall === "warning" ? "REVIEW" : Security.overall === "critical" ? "AT RISK" : "UNKNOWN"
            level: Security.busy ? "info" : Security.overall
            icon: "security"; onClicked: root.statusClicked("security")
        }
        StatusItem {
            label: "Network"
            value: Network.status.connected ? "CONNECTED" : "OFFLINE"
            level: Network.status.connected ? "ok" : "warning"
            icon: "network"; onClicked: root.statusClicked("network")
        }
        Item { Layout.fillWidth: true }
        Column {
            Layout.alignment: Qt.AlignVCenter
            Text { anchors.right: parent.right; text: Qt.formatTime(root.now, "hh:mm:ss"); color: Theme.textPrimary
                   font { family: Theme.displayFont; pixelSize: Theme.fontLg; weight: Font.DemiBold } }
            Text { anchors.right: parent.right; text: Qt.formatDate(root.now, "ddd, dd MMM yyyy"); color: Theme.textSecondary
                   font { family: Theme.uiFont; pixelSize: Theme.fontSm } }
        }
        Row {
            spacing: Theme.sp(1)
            NeonButton { icon: "lock"; variant: "ghost"; compact: true; tooltip: "Lock screen"; onClicked: root.lockRequested() }
            NeonButton { icon: "settings"; variant: "ghost"; compact: true; tooltip: "Settings"; onClicked: root.settingsRequested() }
            NeonButton { icon: "fullscreen"; variant: "ghost"; compact: true; tooltip: "Toggle fullscreen (F11)"; onClicked: root.fullscreenToggled() }
            NeonButton { icon: "power"; variant: "ghost"; compact: true; tooltip: "Power"; onClicked: root.powerRequested() }
        }
    }

    component StatusItem: Rectangle {
        id: si
        property string label
        property string value
        property string level
        property string icon
        signal clicked()
        implicitWidth: siRow.implicitWidth + Theme.sp(4); implicitHeight: Theme.sp(11)
        radius: Theme.radiusSm
        color: siMouse.containsMouse ? Theme.hover : "transparent"
        Accessible.role: Accessible.Button
        Accessible.name: label + ": " + value
        Row {
            id: siRow; anchors.centerIn: parent; spacing: Theme.sp(2)
            Rectangle { width: Theme.sp(2) + 2; height: width; radius: width / 2; color: Theme.stateColor(si.level); anchors.verticalCenter: parent.verticalCenter }
            OIcon { name: si.icon; size: Theme.iconMd; anchors.verticalCenter: parent.verticalCenter; visible: !root.compact }
            Column {
                anchors.verticalCenter: parent.verticalCenter
                Text { text: si.label; color: Theme.textSecondary; font { family: Theme.uiFont; pixelSize: Theme.fontXs } }
                Text { text: si.value; color: Theme.stateColor(si.level); font { family: Theme.uiFont; pixelSize: Theme.fontMd; weight: Font.Bold; letterSpacing: 1 } }
            }
        }
        MouseArea { id: siMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: si.clicked() }
    }
}

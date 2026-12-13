import QtQuick
import "../themes"

// Coloured status dot with optional label/value. state: ok | warning | critical | info | unknown | simulation
Row {
    id: root
    property string level: "unknown"
    property string label: ""
    property string value: ""
    property bool pulse: level === "critical" || level === "warning"
    property int dot: Theme.sp(2) + 2
    spacing: Theme.sp(2)
    readonly property color tone: level === "simulation" ? Theme.simulation : Theme.stateColor(level)
    Item {
        width: root.dot * 2; height: width
        anchors.verticalCenter: parent.verticalCenter
        Rectangle {
            id: halo; anchors.centerIn: parent
            width: root.dot * 2; height: width; radius: width / 2
            color: Theme.glowColor(root.tone, 0.45)
            SequentialAnimation on opacity {
                running: root.pulse && !Theme.reducedMotion && root.visible
                loops: Animation.Infinite
                NumberAnimation { from: 0.9; to: 0.15; duration: 900 }
                NumberAnimation { from: 0.15; to: 0.9; duration: 900 }
            }
        }
        Rectangle { anchors.centerIn: parent; width: root.dot; height: width; radius: width / 2; color: root.tone }
    }
    Column {
        anchors.verticalCenter: parent.verticalCenter
        visible: root.label !== "" || root.value !== ""
        Text { text: root.label; visible: text !== ""; color: Theme.textSecondary; font { family: Theme.uiFont; pixelSize: Theme.fontSm } }
        Text { text: root.value; visible: text !== ""; color: root.tone; font { family: Theme.uiFont; pixelSize: Theme.fontMd; weight: Font.Bold; letterSpacing: 0.8 } }
    }
}

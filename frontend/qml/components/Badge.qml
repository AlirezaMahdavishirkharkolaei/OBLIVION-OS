import QtQuick
import "../themes"

Rectangle {
    property string text: ""
    property string level: "info"
    readonly property color tone: level === "simulation" ? Theme.simulation : Theme.stateColor(level)
    implicitWidth: t.implicitWidth + Theme.sp(4); implicitHeight: t.implicitHeight + Theme.sp(1)
    radius: Theme.radiusSm
    color: Qt.rgba(tone.r, tone.g, tone.b, 0.15)
    border.color: Qt.rgba(tone.r, tone.g, tone.b, 0.6)
    Text { id: t; anchors.centerIn: parent; text: parent.text; color: parent.tone
           font { family: Theme.uiFont; pixelSize: Theme.fontXs; weight: Font.Bold; letterSpacing: 1 } }
}

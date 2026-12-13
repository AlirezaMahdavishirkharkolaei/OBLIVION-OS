import QtQuick
import "../themes"

// Audio-style waveform. activity 0..1 drives amplitude; mode changes motion.
Item {
    id: root
    property real activity: 0.2
    property int bars: 48
    property color color: Theme.accent
    property string mode: "idle"            // idle | listening | processing | error
    property bool running: true
    readonly property color tone: mode === "error" ? Theme.red : color
    implicitHeight: Theme.sp(10)
    property real phase: 0
    NumberAnimation on phase {
        from: 0; to: Math.PI * 2; duration: root.mode === "processing" ? 900 : 2600
        loops: Animation.Infinite; running: root.running && root.visible && !Theme.reducedMotion
    }
    Row {
        anchors.centerIn: parent
        spacing: Math.max(1, root.width / root.bars * 0.35)
        Repeater {
            model: root.bars
            Rectangle {
                readonly property real t: index / root.bars
                readonly property real env: Math.sin(Math.PI * t)
                readonly property real amp: root.mode === "error" ? 0.15
                    : Math.abs(Math.sin(root.phase * 2 + index * 0.55) * 0.6 + Math.sin(root.phase * 3 - index * 0.23) * 0.4)
                width: Math.max(1, root.width / root.bars * 0.65)
                height: Math.max(2, root.height * env * (0.12 + amp * Math.max(0.08, root.activity)))
                radius: width / 2
                anchors.verticalCenter: parent.verticalCenter
                color: root.tone
                opacity: 0.35 + env * 0.65
            }
        }
    }
}

import QtQuick
import "../themes"

// A small animated equaliser for voice. While listening it follows the real
// microphone level (0..1); while speaking it animates on its own. It is purely
// an activity indicator, never a claim about exact amplitude.
Item {
    id: root
    property real level: 0           // live mic loudness 0..1 (listening)
    property bool active: false      // listening
    property bool speaking: false
    property color tone: speaking ? Theme.green : Theme.cyan
    property int bars: 13
    implicitHeight: Theme.sp(8)
    implicitWidth: Theme.sp(40)

    // smoothed level so the bars glide instead of jumping
    property real _lvl: 0
    Behavior on _lvl { NumberAnimation { duration: 90; easing.type: Easing.OutQuad } }
    onLevelChanged: if (active) _lvl = level

    property real _phase: 0
    Timer {
        interval: 60; repeat: true
        running: (root.active || root.speaking) && root.visible && !Theme.reducedMotion
        onTriggered: {
            root._phase += 0.35
            if (root.speaking) root._lvl = 0.45 + 0.4 * Math.abs(Math.sin(root._phase))
            else if (root.active) root._lvl = root.level
            row.requestPaint()
        }
    }
    onActiveChanged: if (!active && !speaking) _lvl = 0
    onSpeakingChanged: if (!speaking && !active) _lvl = 0

    Canvas {
        id: row
        anchors.fill: parent
        renderStrategy: Canvas.Cooperative
        onPaint: {
            var ctx = getContext("2d"); ctx.reset()
            if (!root.active && !root.speaking) return
            var n = root.bars, gap = 3
            var bw = (width - gap * (n - 1)) / n
            var mid = height / 2
            for (var i = 0; i < n; i++) {
                // bell-shaped profile: centre bars taller, plus a travelling ripple
                var d = Math.abs(i - (n - 1) / 2) / ((n - 1) / 2)
                var shape = 0.35 + 0.65 * (1 - d * d)
                var ripple = 0.75 + 0.25 * Math.sin(root._phase + i * 0.6)
                var h = Math.max(2, height * Math.min(1, root._lvl * shape * ripple))
                var x = i * (bw + gap)
                ctx.fillStyle = Qt.rgba(root.tone.r, root.tone.g, root.tone.b, 0.55 + 0.45 * shape)
                var r = Math.min(bw / 2, 2)
                ctx.beginPath()
                ctx.roundedRect(x, mid - h / 2, bw, h, r, r)
                ctx.fill()
            }
        }
    }
}

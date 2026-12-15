import QtQuick
import "../themes"
import "../components"

// The NYXOR AI Core: procedural, animated, state-driven visual identity.
// mode: idle | listening | processing | error. Activity (0..1) usually = CPU load.
Item {
    id: root
    property string mode: "idle"
    property real activity: 0.2
    property bool running: true
    property real size: Math.min(width, height)
    readonly property color tone: mode === "error" ? Theme.red : mode === "processing" ? Theme.iceBlue
                                  : mode === "speaking" ? Theme.green : Theme.cyan
    readonly property real speed: mode === "processing" ? 0.35 : mode === "speaking" ? 0.3
                                  : mode === "listening" ? 0.6 : 1.0

    Accessible.role: Accessible.Animation
    Accessible.name: "AI core, state " + mode

    // soft halo
    Rectangle {
        anchors.centerIn: parent
        width: root.size * 0.9; height: width; radius: width / 2
        gradient: Gradient {
            GradientStop { position: 0.0; color: Theme.glowColor(root.tone, 0.10) }
            GradientStop { position: 1.0; color: "transparent" }
        }
        opacity: 0.8
    }
    // particles
    Canvas {
        id: particles
        anchors.centerIn: parent
        width: root.size; height: root.size
        renderStrategy: Canvas.Cooperative
        property var pts: []
        property real t: 0
        Component.onCompleted: {
            var a = []
            for (var i = 0; i < 70; i++)
                a.push({ r: 0.28 + Math.random() * 0.2, a: Math.random() * Math.PI * 2, s: (0.2 + Math.random() * 0.8) * (Math.random() < 0.5 ? -1 : 1), z: Math.random() })
            pts = a
        }
        onPaint: {
            var ctx = getContext("2d"); ctx.reset()
            var c = width / 2
            for (var i = 0; i < pts.length; i++) {
                var p = pts[i]
                var ang = p.a + t * p.s * 0.6 / root.speed
                var rr = p.r * width * (1 + 0.04 * Math.sin(t * 2 + i))
                ctx.fillStyle = Qt.rgba(root.tone.r, root.tone.g, root.tone.b, 0.25 + p.z * 0.6)
                ctx.beginPath(); ctx.arc(c + Math.cos(ang) * rr, c + Math.sin(ang) * rr, 0.6 + p.z * 1.6, 0, Math.PI * 2); ctx.fill()
            }
        }
        Timer {
            interval: 40; repeat: true
            running: root.running && root.visible && !Theme.reducedMotion
            onTriggered: { particles.t += 0.04 * (1 + root.activity); particles.requestPaint() }
        }
    }
    // tick ring (static scale)
    Canvas {
        anchors.centerIn: parent
        width: root.size * 0.84; height: width
        onPaint: {
            var ctx = getContext("2d"); ctx.reset()
            var c = width / 2
            ctx.strokeStyle = Qt.rgba(0.45, 0.91, 1, 0.35); ctx.lineWidth = 1
            for (var i = 0; i < 120; i++) {
                var a = i * Math.PI * 2 / 120, l = i % 10 === 0 ? 10 : 4
                ctx.beginPath(); ctx.moveTo(c + Math.cos(a) * (c - 1), c + Math.sin(a) * (c - 1))
                ctx.lineTo(c + Math.cos(a) * (c - 1 - l), c + Math.sin(a) * (c - 1 - l)); ctx.stroke()
            }
        }
    }
    HolographicRing { anchors.centerIn: parent; radius: root.size * 0.40; thickness: 2; segments: 3; gap: 26; duration: 46000 * root.speed; color: root.tone; opacityLevel: 0.55; running: root.running }
    HolographicRing { anchors.centerIn: parent; radius: root.size * 0.355; thickness: Math.max(3, root.size * 0.018); segments: 4; gap: 14; duration: 30000 * root.speed; clockwise: false; color: root.tone; opacityLevel: 0.9; running: root.running }
    HolographicRing { anchors.centerIn: parent; radius: root.size * 0.30; thickness: 1; dashed: true; duration: 60000; color: Theme.iceBlue; opacityLevel: 0.5; running: root.running }
    HolographicRing { anchors.centerIn: parent; radius: root.size * 0.25; thickness: Math.max(2, root.size * 0.008); segments: 6; gap: 20; duration: 16000 * root.speed; color: Theme.steelBlue; opacityLevel: 1; running: root.running }
    HolographicRing { anchors.centerIn: parent; radius: root.size * 0.19; thickness: 2; segments: 2; gap: 40; duration: 9000 * root.speed; clockwise: false; color: root.tone; opacityLevel: 0.8; running: root.running }
    // waveform through the core
    AIWaveform {
        anchors.centerIn: parent
        width: root.size * 0.30; height: root.size * 0.13
        activity: root.mode === "listening" ? 0.9 : root.mode === "processing" ? 0.7 : Math.max(0.15, root.activity)
        mode: root.mode
        bars: 28
        color: root.tone
        running: root.running
    }
    // core
    Rectangle {
        id: core
        anchors.centerIn: parent
        width: root.size * 0.09; height: width; radius: width / 2
        gradient: Gradient {
            GradientStop { position: 0.0; color: Theme.softWhite }
            GradientStop { position: 0.5; color: root.tone }
            GradientStop { position: 1.0; color: Qt.rgba(root.tone.r, root.tone.g, root.tone.b, 0.2) }
        }
        opacity: 0.75
        SequentialAnimation on scale {
            running: root.running && root.visible && !Theme.reducedMotion
            loops: Animation.Infinite
            NumberAnimation { from: 0.92; to: 1.08; duration: 1400 * root.speed; easing.type: Easing.InOutSine }
            NumberAnimation { from: 1.08; to: 0.92; duration: 1400 * root.speed; easing.type: Easing.InOutSine }
        }
    }
}

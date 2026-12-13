import QtQuick
import "../themes"

// Live line graph with gradient fill drawn on a Canvas.
Canvas {
    id: root
    property var values: []
    property real maxValue: 100          // <=0 -> auto scale
    property color color: Theme.accent
    property bool grid: true
    property bool fill: true
    property real lineWidth: 1.6
    renderStrategy: Canvas.Cooperative
    onValuesChanged: requestPaint()
    onColorChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()

    onPaint: {
        var ctx = getContext("2d")
        ctx.reset()
        var w = width, h = height
        if (w <= 0 || h <= 0) return
        if (grid) {
            ctx.strokeStyle = Qt.rgba(0.45, 0.91, 1, 0.07)
            ctx.lineWidth = 1
            for (var gy = 1; gy < 4; gy++) {
                ctx.beginPath(); ctx.moveTo(0, Math.round(h * gy / 4) + 0.5); ctx.lineTo(w, Math.round(h * gy / 4) + 0.5); ctx.stroke()
            }
        }
        var v = values || []
        var n = v.length
        if (n < 2) return
        var mx = maxValue
        if (mx <= 0) { mx = 1; for (var i = 0; i < n; i++) mx = Math.max(mx, v[i]); mx *= 1.15 }
        function px(i) { return i * w / (n - 1) }
        function py(val) { return h - Math.max(0, Math.min(1, val / mx)) * (h - 2) - 1 }
        ctx.beginPath()
        ctx.moveTo(px(0), py(v[0]))
        for (var k = 1; k < n; k++) ctx.lineTo(px(k), py(v[k]))
        if (fill) {
            ctx.save()
            ctx.lineTo(w, h); ctx.lineTo(0, h); ctx.closePath()
            var g = ctx.createLinearGradient(0, 0, 0, h)
            g.addColorStop(0, Qt.rgba(color.r, color.g, color.b, 0.35))
            g.addColorStop(1, Qt.rgba(color.r, color.g, color.b, 0.0))
            ctx.fillStyle = g; ctx.fill()
            ctx.restore()
            ctx.beginPath(); ctx.moveTo(px(0), py(v[0]))
            for (var m = 1; m < n; m++) ctx.lineTo(px(m), py(v[m]))
        }
        ctx.strokeStyle = color; ctx.lineWidth = lineWidth; ctx.lineJoin = "round"
        ctx.stroke()
        // head dot
        ctx.fillStyle = Theme.iceBlue
        ctx.beginPath(); ctx.arc(px(n - 1), py(v[n - 1]), 2.5, 0, Math.PI * 2); ctx.fill()
    }
}

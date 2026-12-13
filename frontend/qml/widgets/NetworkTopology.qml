import QtQuick
import "../themes"

// Radial topology: this host in the centre, gateway ring, discovered hosts outside.
Canvas {
    id: root
    property string selfLabel: "this host"
    property string gateway: ""
    property var hosts: []          // [{ip, mac, vendor, hostname}]
    property real spin: 0
    renderStrategy: Canvas.Cooperative
    onHostsChanged: requestPaint()
    onGatewayChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onSpinChanged: requestPaint()
    NumberAnimation on spin { from: 0; to: Math.PI * 2; duration: 60000; loops: Animation.Infinite; running: root.visible && !Theme.reducedMotion }

    onPaint: {
        var ctx = getContext("2d"); ctx.reset()
        var cx = width / 2, cy = height / 2, R = Math.min(width, height) / 2 - 30
        ctx.strokeStyle = Qt.rgba(0, 0.85, 1, 0.12); ctx.lineWidth = 1
        for (var k = 1; k <= 3; k++) { ctx.beginPath(); ctx.arc(cx, cy, R * k / 3, 0, Math.PI * 2); ctx.stroke() }
        var gx = cx, gy = cy - R / 3
        var list = hosts || []
        ctx.font = "11px 'JetBrains Mono'"
        for (var i = 0; i < list.length; i++) {
            var a = spin + i * Math.PI * 2 / Math.max(1, list.length)
            var hx = cx + Math.cos(a) * R * 0.9, hy = cy + Math.sin(a) * R * 0.9
            ctx.strokeStyle = Qt.rgba(0, 0.85, 1, 0.35)
            ctx.beginPath(); ctx.moveTo(gateway ? gx : cx, gateway ? gy : cy); ctx.lineTo(hx, hy); ctx.stroke()
            var isGw = list[i].ip === gateway
            ctx.fillStyle = isGw ? Theme.orange : Theme.cyan
            ctx.beginPath(); ctx.arc(hx, hy, 5, 0, Math.PI * 2); ctx.fill()
            ctx.fillStyle = Theme.textSecondary
            ctx.fillText(list[i].hostname || list[i].ip, hx + 8, hy + 4)
        }
        if (gateway) {
            ctx.strokeStyle = Theme.orange; ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(gx, gy); ctx.stroke()
            ctx.fillStyle = Theme.orange; ctx.beginPath(); ctx.arc(gx, gy, 7, 0, Math.PI * 2); ctx.fill()
            ctx.fillStyle = Theme.textPrimary; ctx.fillText("gateway " + gateway, gx + 10, gy - 6)
        }
        ctx.fillStyle = Theme.iceBlue; ctx.beginPath(); ctx.arc(cx, cy, 10, 0, Math.PI * 2); ctx.fill()
        ctx.strokeStyle = Theme.cyan; ctx.beginPath(); ctx.arc(cx, cy, 16, 0, Math.PI * 2); ctx.stroke()
        ctx.fillStyle = Theme.textPrimary; ctx.fillText(selfLabel, cx + 20, cy + 4)
    }
}

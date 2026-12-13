import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"

// Right column: live CPU / RAM / GPU temp / network / processes / health.
Item {
    id: root
    property bool compact: false
    signal openMonitor()
    readonly property var s: Monitor.snapshot || ({})
    function rate(b) {
        if (b === null || b === undefined) return "N/A"
        var u = ["B/s", "KB/s", "MB/s", "GB/s"], i = 0
        while (b >= 1024 && i < u.length - 1) { b /= 1024; i++ }
        return (i === 0 ? b.toFixed(0) : b.toFixed(1)) + " " + u[i]
    }
    function level(v, warn, crit) { return v === null || v === undefined ? "unknown" : v >= crit ? "critical" : v >= warn ? "warning" : "ok" }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.sp(2)
        MetricCard {
            Layout.fillWidth: true; Layout.fillHeight: true
            label: "CPU Usage"; icon: "cpu"; value: root.s.cpu_percent; history: Monitor.cpuHistory
            sub: root.s.load_avg ? "load " + root.s.load_avg[0].toFixed(2) : ""
            tone: Theme.stateColor(root.level(root.s.cpu_percent, 70, 90)) === Theme.green ? Theme.accent : Theme.stateColor(root.level(root.s.cpu_percent, 70, 90))
        }
        MetricCard {
            Layout.fillWidth: true; Layout.fillHeight: true
            label: "RAM Usage"; icon: "memory"; value: root.s.mem_percent; history: Monitor.memHistory
            sub: root.s.mem_total ? (root.s.mem_used / 1073741824).toFixed(1) + " / " + (root.s.mem_total / 1073741824).toFixed(1) + " GB" : ""
            tone: root.s.mem_percent > 90 ? Theme.red : root.s.mem_percent > 75 ? Theme.orange : Theme.accent
        }
        MetricCard {
            Layout.fillWidth: true; Layout.fillHeight: true
            label: "GPU Temp"; icon: "temperature"; value: root.s.gpu_temp_c; unit: "°C"
            sub: root.s.gpu_temp_c === null || root.s.gpu_temp_c === undefined ? "no sensor" : ""
            tone: root.s.gpu_temp_c > 85 ? Theme.red : root.s.gpu_temp_c > 70 ? Theme.orange : Theme.green
        }
        GlassPanel {
            Layout.fillWidth: true; Layout.fillHeight: true
            brackets: false
            ColumnLayout {
                anchors.fill: parent; spacing: 0
                RowLayout {
                    Layout.fillWidth: true
                    OIcon { name: "network"; size: Theme.iconSm }
                    Text { text: "Network Traffic"; color: Theme.textSecondary; Layout.fillWidth: true; font { family: Theme.uiFont; pixelSize: Theme.fontSm; weight: Font.DemiBold } }
                }
                RowLayout {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    Column {
                        Row { spacing: 4; OIcon { name: "upload"; size: Theme.iconSm }
                              Text { text: root.rate(root.s.net_up_bps); color: Theme.green; font { family: Theme.uiFont; pixelSize: Theme.fontMd; weight: Font.Bold } } }
                        Row { spacing: 4; OIcon { name: "download"; size: Theme.iconSm }
                              Text { text: root.rate(root.s.net_down_bps); color: Theme.accent; font { family: Theme.uiFont; pixelSize: Theme.fontMd; weight: Font.Bold } } }
                    }
                    Item {
                        Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: Theme.sp(8)
                        SystemGraph { anchors.fill: parent; values: Monitor.downHistory; maxValue: 0; color: Theme.accent; grid: false }
                        SystemGraph { anchors.fill: parent; values: Monitor.upHistory; maxValue: 0; color: Theme.green; fill: false; grid: false }
                    }
                }
            }
        }
        GlassPanel {
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: Theme.sp(22)
            brackets: false
            RowLayout {
                anchors.fill: parent
                spacing: Theme.sp(3)
                ProgressRing { size: Math.min(parent.height, Theme.sp(18)); value: root.s.health; label: "health"
                               color: root.s.health >= 80 ? Theme.green : root.s.health >= 50 ? Theme.orange : Theme.red }
                Column {
                    Layout.fillWidth: true
                    spacing: 2
                    Text { text: "System Health"; color: Theme.textSecondary; font { family: Theme.uiFont; pixelSize: Theme.fontSm; weight: Font.DemiBold } }
                    Text { text: (root.s.health_reasons || []).join("\n"); color: Theme.textMuted; width: parent.width; wrapMode: Text.Wrap
                           maximumLineCount: 3; elide: Text.ElideRight; font { family: Theme.uiFont; pixelSize: Theme.fontXs } }
                    Text { text: "Processes: " + (root.s.process_count === undefined ? "N/A" : root.s.process_count); color: Theme.textPrimary
                           font { family: Theme.uiFont; pixelSize: Theme.fontSm; weight: Font.DemiBold } }
                }
            }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.openMonitor() }
        }
    }
}

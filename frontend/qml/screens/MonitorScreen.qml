import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"

// Live system monitor: graphs, per-core load, disks, processes, sensors, hardware.
Item {
    id: root
    signal navigate(string screen)
    readonly property var s: Monitor.snapshot || ({})
    property var procs: Monitor.processes("cpu")
    property string sortBy: "cpu"
    property var parts: Monitor.partitions()
    property var hw: Monitor.hardware()
    property var sensors: Monitor.sensors()
    property var selectedProc: null
    Timer { interval: 2000; running: root.visible; repeat: true
            onTriggered: { root.procs = Monitor.processes(root.sortBy); root.sensors = Monitor.sensors() } }
    function bytes(b) { if (b === null || b === undefined) return "N/A"; var u = ["B","KB","MB","GB","TB"], i = 0; while (b >= 1024 && i < 4) { b /= 1024; i++ } return b.toFixed(i ? 1 : 0) + " " + u[i] }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.sp(3)
        ScreenHeader {
            Layout.fillWidth: true
            icon: "monitor"; title: "System Monitor"
            subtitle: (Monitor.simulated ? "SIMULATION MODE – synthetic data" : "Live data from psutil / Linux interfaces") + " · unavailable sensors show N/A"
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: false; Layout.preferredHeight: Theme.sp(44)
            spacing: Theme.sp(3)
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                title: "CPU " + (root.s.cpu_percent === undefined ? "N/A" : root.s.cpu_percent.toFixed(0) + "%"); icon: "cpu"
                ColumnLayout { anchors.fill: parent
                    SystemGraph { Layout.fillWidth: true; Layout.fillHeight: true; values: Monitor.cpuHistory; color: Theme.accent }
                    Row { Layout.fillWidth: true; spacing: 2
                        Repeater { model: root.s.per_cpu || []
                            Rectangle { width: Math.max(4, (parent.width - 2 * ((root.s.per_cpu || []).length - 1)) / Math.max(1, (root.s.per_cpu || []).length)); height: Theme.sp(4)
                                        color: Theme.surfaceSunken
                                        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: parent.height * modelData / 100
                                                    color: modelData > 85 ? Theme.red : modelData > 60 ? Theme.orange : Theme.accent } } } }
                }
            }
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                title: "Memory " + (root.s.mem_percent === undefined ? "N/A" : root.s.mem_percent.toFixed(0) + "% · " + root.bytes(root.s.mem_used) + " / " + root.bytes(root.s.mem_total)); icon: "memory"
                SystemGraph { anchors.fill: parent; values: Monitor.memHistory; color: Theme.iceBlue }
            }
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                title: "Disk I/O · read " + root.bytes(root.s.disk_read_bps) + "/s · write " + root.bytes(root.s.disk_write_bps) + "/s"; icon: "storage"
                Item { anchors.fill: parent
                    SystemGraph { anchors.fill: parent; values: Monitor.diskReadHistory; maxValue: 0; color: Theme.green }
                    SystemGraph { anchors.fill: parent; values: Monitor.diskWriteHistory; maxValue: 0; color: Theme.orange; fill: false; grid: false } }
            }
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                title: "Network · ↑ " + root.bytes(root.s.net_up_bps) + "/s ↓ " + root.bytes(root.s.net_down_bps) + "/s"; icon: "network"
                Item { anchors.fill: parent
                    SystemGraph { anchors.fill: parent; values: Monitor.downHistory; maxValue: 0; color: Theme.accent }
                    SystemGraph { anchors.fill: parent; values: Monitor.upHistory; maxValue: 0; color: Theme.green; fill: false; grid: false } }
            }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: Theme.sp(3)
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                title: "Processes (" + root.procs.length + " shown, " + (root.s.process_count || "N/A") + " total)"; icon: "process"
                headerRight: [ TabBarO { model: ["CPU", "Memory"]; currentIndex: root.sortBy === "cpu" ? 0 : 1
                                         onCurrentIndexChanged: { root.sortBy = currentIndex === 0 ? "cpu" : "mem"; root.procs = Monitor.processes(root.sortBy) } },
                               NeonButton { text: "End process"; compact: true; variant: "danger"; enabled: root.selectedProc !== null
                                            onClicked: { killDlg.message = "Send SIGTERM to " + root.selectedProc.name + " (PID " + root.selectedProc.pid + ")? Only your own processes can be terminated."; killDlg.open() } } ]
                DataTable {
                    anchors.fill: parent
                    rows: root.procs
                    onSelected: (i, r) => root.selectedProc = r
                    columns: [ { title: "PID", role: "pid", width: 0.1, mono: true }, { title: "Name", role: "name", width: 0.32 }, { title: "User", role: "user", width: 0.16 },
                               { title: "CPU %", role: "cpu", width: 0.12, color: v => v > 50 ? Theme.orange : Theme.textPrimary }, { title: "MEM %", role: "mem", width: 0.12 },
                               { title: "Status", role: "status", width: 0.18 } ]
                }
            }
            ColumnLayout {
                Layout.preferredWidth: Theme.sp(96); Layout.fillWidth: false; Layout.fillHeight: true
                spacing: Theme.sp(3)
                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    title: "Hardware"; icon: "cpu"
                    Column { anchors.fill: parent; spacing: 2
                        KeyValue { width: parent.width; label: "Host"; value: root.hw.hostname || "" }
                        KeyValue { width: parent.width; label: "OS"; value: root.hw.os || "" }
                        KeyValue { width: parent.width; label: "Kernel"; value: (root.hw.kernel || "") + " " + (root.hw.arch || "") }
                        KeyValue { width: parent.width; label: "CPU"; value: root.hw.cpu_model || "" }
                        KeyValue { width: parent.width; label: "Cores / threads"; value: (root.hw.cpu_cores_physical || "?") + " / " + (root.hw.cpu_cores_logical || "?") }
                        KeyValue { width: parent.width; label: "Frequency"; value: root.hw.cpu_freq_mhz ? root.hw.cpu_freq_mhz + " MHz" : "" }
                        KeyValue { width: parent.width; label: "Memory"; value: root.bytes(root.hw.mem_total) }
                        KeyValue { width: parent.width; label: "GPU(s)"; value: (root.hw.gpus || []).map(g => g.card + (g.driver ? " (" + g.driver + ")" : "")).join(", ") }
                        KeyValue { width: parent.width; label: "Battery"; value: root.hw.battery ? root.hw.battery.percent.toFixed(0) + "%" + (root.hw.battery.plugged ? " (AC)" : "") : "" }
                        KeyValue { width: parent.width; label: "Live medium"; value: root.hw.live_session ? "yes" : "no" }
                        KeyValue { width: parent.width; label: "Uptime"; value: root.s.uptime_s ? Math.floor(root.s.uptime_s / 3600) + "h " + Math.floor(root.s.uptime_s % 3600 / 60) + "m" : "" }
                    }
                }
                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: false; Layout.preferredHeight: Theme.sp(36)
                    title: "Temperatures"; icon: "temperature"
                    ListView { anchors.fill: parent; clip: true; model: root.sensors
                        delegate: KeyValue { width: ListView.view.width; label: modelData.chip + " · " + modelData.label; value: modelData.current.toFixed(1) + " °C"
                                             valueColor: modelData.current > 85 ? Theme.red : modelData.current > 70 ? Theme.orange : Theme.green } }
                    Text { anchors.centerIn: parent; visible: root.sensors.length === 0; text: "N/A — no temperature sensors exposed by this hardware/VM"
                           color: Theme.textMuted; width: parent.width - 20; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter; font { family: Theme.uiFont; pixelSize: Theme.fontSm } }
                }
                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: false; Layout.preferredHeight: Theme.sp(36)
                    title: "Disks"; icon: "storage"
                    ListView { anchors.fill: parent; clip: true; model: root.parts; spacing: Theme.sp(1)
                        delegate: Column { width: ListView.view.width
                            KeyValue { width: parent.width; label: modelData.mount + " (" + modelData.fstype + ")"; value: root.bytes(modelData.used) + " / " + root.bytes(modelData.total) }
                            Rectangle { width: parent.width; height: 3; color: Theme.surfaceSunken
                                Rectangle { width: parent.width * modelData.percent / 100; height: 3; color: modelData.percent > 90 ? Theme.red : Theme.accent } } } }
                }
            }
        }
    }
    ConfirmDialog { id: killDlg; title: "End process"; confirmText: "Send SIGTERM"
                    onAccepted: { var e = Monitor.terminateProcess(root.selectedProc.pid); App.postNotification(e ? "warning" : "ok", "End process", e || "SIGTERM sent"); root.procs = Monitor.processes(root.sortBy) } }
}

import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"
import "../widgets"

// Interfaces, gateway, DNS, traffic, neighbours and user-initiated discovery.
Item {
    id: root
    signal navigate(string screen)
    property var ifaces: Network.interfaces()
    property var dns: Network.dns()
    property var neigh: Network.neighbours()
    property var discovered: []
    property string discoveryLog: ""
    property var wifi: null
    function refresh() { ifaces = Network.interfaces(); dns = Network.dns(); neigh = Network.neighbours(); Network.refreshStatus() }
    Timer { interval: 5000; running: root.visible; repeat: true; onTriggered: root.refresh() }
    Connections {
        target: Network
        function onDiscoveryFinished(hosts, err) {
            root.discovered = hosts
            App.postNotification(err ? "warning" : "ok", "Network discovery", err ? err : hosts.length + " hosts responded")
        }
    }
    function rate(b) { if (b === null || b === undefined) return "N/A"; var u = ["B/s","KB/s","MB/s","GB/s"], i = 0; while (b >= 1024 && i < 3) { b /= 1024; i++ } return b.toFixed(i ? 1 : 0) + " " + u[i] }
    function bytes(b) { if (b === null || b === undefined) return "N/A"; var u = ["B","KB","MB","GB","TB"], i = 0; while (b >= 1024 && i < 4) { b /= 1024; i++ } return b.toFixed(i ? 1 : 0) + " " + u[i] }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.sp(3)
        ScreenHeader {
            Layout.fillWidth: true
            icon: "network"; title: "Network Operations"; subtitle: "Read-only by default · discovery runs only when you start it"
            NeonButton { icon: "refresh"; variant: "ghost"; tooltip: "Refresh"; onClicked: root.refresh() }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: false; Layout.preferredHeight: Theme.sp(30)
            spacing: Theme.sp(3)
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                title: "Connection"; icon: "network"
                Column {
                    anchors.fill: parent; spacing: Theme.sp(1)
                    KeyValue { width: parent.width; label: "Status"; value: Network.status.connected ? "Connected" : "Offline"
                               valueColor: Network.status.connected ? Theme.green : Theme.orange }
                    KeyValue { width: parent.width; label: "Gateway"; mono: true; value: Network.status.gateway ? Network.status.gateway.gateway + " (" + Network.status.gateway.dev + ")" : "" }
                    KeyValue { width: parent.width; label: "DNS"; mono: true; value: root.dns.join(", ") }
                    KeyValue { width: parent.width; label: "NetworkManager"; value: Network.status.networkmanager ? Network.status.networkmanager.state + " / " + Network.status.networkmanager.connectivity : "" }
                }
            }
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                title: "Traffic"; icon: "monitor"
                headerRight: [ Text { text: "↑ " + root.rate(Monitor.snapshot.net_up_bps) + "   ↓ " + root.rate(Monitor.snapshot.net_down_bps); color: Theme.textSecondary
                                      font { family: Theme.monoFont; pixelSize: Theme.fontXs + 1 } } ]
                Item {
                    anchors.fill: parent
                    SystemGraph { anchors.fill: parent; values: Monitor.downHistory; maxValue: 0; color: Theme.accent }
                    SystemGraph { anchors.fill: parent; values: Monitor.upHistory; maxValue: 0; color: Theme.green; fill: false; grid: false }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: Theme.sp(3)
            ColumnLayout {
                Layout.fillWidth: true; Layout.fillHeight: true
                spacing: Theme.sp(3)
                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    title: "Interfaces"; icon: "process"
                    DataTable {
                        anchors.fill: parent
                        rows: root.ifaces
                        columns: [
                            { title: "Name", role: "name", width: 0.14, mono: true },
                            { title: "Type", role: "kind", width: 0.12 },
                            { title: "State", role: "up", width: 0.09, format: v => v ? "UP" : "DOWN", color: v => v ? Theme.green : Theme.textMuted },
                            { title: "IPv4", role: "ipv4", width: 0.25, mono: true, format: v => v.join(", ") },
                            { title: "MAC", role: "mac", width: 0.18, mono: true },
                            { title: "RX / TX", role: "bytes_recv", width: 0.22, format: (v, r) => root.bytes(v) + " / " + root.bytes(r.bytes_sent) }
                        ]
                    }
                }
                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    title: "Neighbours (passive ARP/NDP table)"; icon: "map"
                    DataTable {
                        anchors.fill: parent
                        rows: root.neigh
                        emptyText: "Kernel neighbour table is empty"
                        columns: [ { title: "IP", role: "ip", width: 0.35, mono: true }, { title: "MAC", role: "mac", width: 0.3, mono: true },
                                   { title: "Device", role: "dev", width: 0.15 }, { title: "State", role: "state", width: 0.2 } ]
                    }
                }
            }
            GlassPanel {
                Layout.preferredWidth: root.width * 0.42; Layout.fillWidth: false; Layout.fillHeight: true
                title: "Topology & discovery"; icon: "pentest"
                ColumnLayout {
                    anchors.fill: parent
                    spacing: Theme.sp(2)
                    BodyText { Layout.fillWidth: true; muted: true; font.pixelSize: Theme.fontXs
                               text: "Ping sweep (nmap -sn) of a private subnet you control. Nothing is sent until you press Discover. Use the Penetration Testing workspace for anything beyond host discovery." }
                    RowLayout {
                        Layout.fillWidth: true
                        OTextField { id: subnet; Layout.fillWidth: true; text: Network.localSubnet(); placeholderText: "192.168.1.0/24"; icon: "network" }
                        NeonButton { text: Network.discovering ? "Stop" : "Discover"; icon: Network.discovering ? "stop" : "play"
                                     variant: Network.discovering ? "danger" : "primary"; busy: false
                                     onClicked: { if (Network.discovering) { Network.stopDiscovery(); return }
                                                  confirm.message = "Send ICMP/ARP/TCP probes to every address in " + subnet.text + "? Only do this on networks you own or are authorized to test."
                                                  confirm.open() } }
                    }
                    NetworkTopology {
                        Layout.fillWidth: true; Layout.fillHeight: true
                        selfLabel: "this host"
                        gateway: Network.status.gateway ? Network.status.gateway.gateway : ""
                        hosts: root.discovered.length ? root.discovered : root.neigh
                    }
                    Text { text: (root.discovered.length ? root.discovered.length + " hosts from discovery" : root.neigh.length + " hosts from neighbour table")
                           color: Theme.textMuted; font { family: Theme.uiFont; pixelSize: Theme.fontXs } }
                }
            }
        }
    }
    ConfirmDialog {
        id: confirm; title: "Start network discovery"; level: "warning"; confirmText: "Start discovery"
        command: "nmap -sn " + subnet.text
        onAccepted: { var err = Network.startDiscovery(subnet.text); if (err) App.postNotification("warning", "Discovery", err) }
    }
}

import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"

// Left navigation: ten application entries plus a quick-access dock.
GlassPanel {
    id: root
    property string current: "desktop"
    property bool compact: false
    property var badges: ({})
    signal navigate(string screen)
    padding: Theme.sp(2)

    readonly property var entries: [
        { id: "terminal",  icon: "terminal",  title: "Terminal",            sub: "Shell sessions" },
        { id: "files",     icon: "files",     title: "File System",         sub: "Browse & manage" },
        { id: "network",   icon: "network",   title: "Network Operations",  sub: "Monitor & analyze" },
        { id: "security",  icon: "security",  title: "Security Center",     sub: "Blue team · defense" },
        { id: "pentest",   icon: "pentest",   title: "Penetration Testing", sub: "Red team · authorized" },
        { id: "analysis",  icon: "report",    title: "Risk Analysis",       sub: "CVE · findings · reports" },
        { id: "forensics", icon: "forensics", title: "Digital Forensics",   sub: "Investigate & hash" },
        { id: "monitor",   icon: "monitor",   title: "System Monitor",      sub: "Performance & health" },
        { id: "assistant", icon: "ai",        title: "AI Assistant",        sub: "Ask · analyze · explain" },
        { id: "apps",      icon: "apps",      title: "Applications",        sub: "Launcher" },
        { id: "settings",  icon: "settings",  title: "Settings",            sub: "Appearance & system" }
    ]

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.sp(1)
        NavigationItem {
            Layout.fillWidth: true
            icon: "home"; title: "Command Center"; subtitle: "Overview"
            compact: root.compact
            active: root.current === "desktop"
            onClicked: root.navigate("desktop")
        }
        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.border; opacity: 0.5; Layout.topMargin: Theme.sp(1); Layout.bottomMargin: Theme.sp(1) }
        Repeater {
            model: root.entries
            NavigationItem {
                Layout.fillWidth: true
                icon: modelData.icon; title: modelData.title; subtitle: modelData.sub
                compact: root.compact
                active: root.current === modelData.id
                badge: root.badges[modelData.id] || 0
                badgeLevel: modelData.id === "security" ? "warning" : "info"
                onClicked: root.navigate(modelData.id)
            }
        }
        Item { Layout.fillHeight: true }
        Dock { Layout.fillWidth: true; onNavigate: (s) => root.navigate(s) }
    }
}

import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"

// Quick-access dock: real installed apps when present, otherwise built-in screens.
Rectangle {
    id: root
    signal navigate(string screen)
    implicitHeight: Theme.sp(13)
    radius: Theme.radiusMd
    color: Theme.surfaceSunken
    border.color: Theme.border

    // each entry: app id (desktop file) with built-in fallback screen
    readonly property var items: [
        { icon: "apps", label: "Applications", app: "", screen: "apps" },
        { icon: "files", label: "Files (Dolphin)", app: "org.kde.dolphin", screen: "files" },
        { icon: "terminal", label: "Konsole", app: "org.kde.konsole", screen: "terminal" },
        { icon: "network", label: "Web browser", app: "firefox-esr", screen: "network" },
        { icon: "security", label: "Wireshark", app: "org.wireshark.Wireshark", screen: "pentest" },
        { icon: "settings", label: "Settings", app: "", screen: "settings" }
    ]
    Row {
        anchors.centerIn: parent
        spacing: Theme.sp(1)
        Repeater {
            model: root.items
            NeonButton {
                icon: modelData.icon; variant: "ghost"; compact: true
                readonly property bool hasApp: modelData.app !== "" && Apps.apps.length >= 0 && Apps.available(modelData.app)
                tooltip: modelData.label + (hasApp || modelData.app === "" ? "" : " (not installed – opens built-in screen)")
                onClicked: {
                    if (hasApp) { var err = Apps.launch(modelData.app); if (err) App.postNotification("warning", modelData.label, err) }
                    else root.navigate(modelData.screen)
                }
            }
        }
    }
}

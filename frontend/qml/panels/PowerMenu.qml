import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"
import "../components"

// Power options. Every action asks for confirmation before calling logind.
Popup {
    id: root
    modal: true
    anchors.centerIn: Overlay.overlay
    padding: Theme.sp(6)
    Overlay.modal: Rectangle { color: Qt.rgba(0.02, 0.035, 0.05, 0.75) }
    background: Rectangle { color: Theme.surfaceRaised; radius: Theme.radiusMd; border.color: Theme.border }
    property string pending: ""
    contentItem: ColumnLayout {
        spacing: Theme.sp(4)
        Text { text: "POWER"; color: Theme.textPrimary; font { family: Theme.displayFont; pixelSize: Theme.fontLg; weight: Font.Bold; letterSpacing: 2 } }
        Text { text: root.pending ? "Confirm: " + root.pending + "? Unsaved work in other applications may be lost." : "Choose an action"
               color: Theme.textSecondary; Layout.preferredWidth: Theme.sp(110); wrapMode: Text.Wrap; font { family: Theme.uiFont; pixelSize: Theme.fontMd } }
        RowLayout {
            visible: root.pending === ""
            spacing: Theme.sp(2)
            NeonButton { text: "Lock"; icon: "lock"; variant: "ghost"; onClicked: { root.close(); win.phase = "lock" } }
            NeonButton { text: "Log out"; icon: "user"; variant: "ghost"; onClicked: root.pending = "logout" }
            NeonButton { text: "Suspend"; icon: "clock"; variant: "ghost"; onClicked: root.pending = "suspend" }
            NeonButton { text: "Restart"; icon: "refresh"; variant: "warning"; onClicked: root.pending = "reboot" }
            NeonButton { text: "Shut down"; icon: "power"; variant: "danger"; onClicked: root.pending = "poweroff" }
            NeonButton { text: "Quit shell"; icon: "close"; variant: "ghost"; onClicked: root.pending = "quit" }
        }
        RowLayout {
            visible: root.pending !== ""
            Layout.alignment: Qt.AlignRight
            spacing: Theme.sp(2)
            NeonButton { text: "Cancel"; variant: "ghost"; onClicked: root.pending = "" }
            NeonButton {
                text: "Confirm " + root.pending; variant: "danger"
                onClicked: {
                    var a = root.pending; root.pending = ""; root.close()
                    if (a === "quit") { Qt.quit(); return }
                    var err = App.power(a)
                    if (err) App.postNotification("warning", "Power", err)
                }
            }
        }
    }
    onClosed: pending = ""
}

import QtQuick
import QtQuick.Controls
import "../themes"

// Modal confirmation. Set title/message/command, call open(); emits accepted().
Popup {
    id: root
    property string title: "Confirm"
    property string message: ""
    property string command: ""
    property string level: "warning"       // warning | critical | info
    property string confirmText: "Confirm"
    signal accepted()
    signal rejected()
    modal: true
    anchors.centerIn: Overlay.overlay
    width: Math.min(Theme.sp(150), parent ? parent.width * 0.9 : 600)
    padding: Theme.sp(6)
    closePolicy: Popup.CloseOnEscape
    onClosed: if (!_ok) rejected()
    property bool _ok: false
    onOpened: { _ok = false; cancelBtn.forceActiveFocus() }
    Overlay.modal: Rectangle { color: Qt.rgba(0.02, 0.035, 0.05, 0.75) }
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.durMed } }
    exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.durFast } }
    background: Rectangle { color: Theme.surfaceRaised; radius: Theme.radiusMd; border.color: Theme.stateColor(root.level); border.width: 1 }
    contentItem: Column {
        spacing: Theme.sp(4)
        Row { spacing: Theme.sp(3)
            OIcon { name: root.level === "info" ? "info" : "warning"; size: Theme.iconLg }
            Text { text: root.title; color: Theme.stateColor(root.level); font { family: Theme.displayFont; pixelSize: Theme.fontLg; weight: Font.Bold }
                   anchors.verticalCenter: parent.verticalCenter } }
        BodyText { text: root.message; width: parent.width; muted: true }
        Rectangle {
            visible: root.command !== ""
            width: parent.width; height: cmdText.implicitHeight + Theme.sp(4); radius: Theme.radiusSm
            color: Theme.obsidian; border.color: Theme.border
            Text { id: cmdText; anchors.fill: parent; anchors.margins: Theme.sp(2); text: "$ " + root.command; color: Theme.iceBlue
                   wrapMode: Text.WrapAnywhere; font { family: Theme.monoFont; pixelSize: Theme.fontSm } }
        }
        Row {
            anchors.right: parent.right
            spacing: Theme.sp(3)
            NeonButton { id: cancelBtn; text: "Cancel"; variant: "ghost"; onClicked: root.close() }
            NeonButton { text: root.confirmText; variant: root.level === "critical" ? "danger" : "warning"
                         onClicked: { root._ok = true; root.close(); root.accepted() } }
        }
    }
}

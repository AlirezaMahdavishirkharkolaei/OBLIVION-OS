import QtQuick
import "../themes"

// Terminal tab button with title, activity marker and close button.
Rectangle {
    id: root
    property string title: "shell"
    property bool active: false
    property bool alive: true
    property bool closable: true
    signal clicked()
    signal closeRequested()
    implicitWidth: Math.min(Theme.sp(48), row.implicitWidth + Theme.sp(6))
    implicitHeight: Theme.sp(8)
    color: active ? Theme.selected : mouse.containsMouse ? Theme.hover : "transparent"
    border.color: active ? Theme.border : "transparent"
    radius: Theme.radiusSm
    Behavior on color { ColorAnimation { duration: Theme.durFast } }
    Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 2; color: Theme.accent; visible: root.active }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; onClicked: root.clicked()
                acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                onPressed: (e) => { if (e.button === Qt.MiddleButton && root.closable) root.closeRequested() } }
    Row {
        id: row
        anchors.centerIn: parent
        spacing: Theme.sp(2)
        Rectangle { width: 6; height: 6; radius: 3; color: root.alive ? Theme.green : Theme.red; anchors.verticalCenter: parent.verticalCenter }
        Text { text: root.title; color: root.active ? Theme.textPrimary : Theme.textSecondary; elide: Text.ElideRight
               width: Math.min(implicitWidth, Theme.sp(34))
               font { family: Theme.monoFont; pixelSize: Theme.fontXs + 1 } anchors.verticalCenter: parent.verticalCenter }
        Item {
            width: Theme.sp(4); height: width; visible: root.closable; anchors.verticalCenter: parent.verticalCenter
            OIcon { anchors.centerIn: parent; name: "close"; size: Theme.sp(3); dim: !closeMouse.containsMouse }
            MouseArea { id: closeMouse; anchors.fill: parent; anchors.margins: -4; hoverEnabled: true; onClicked: root.closeRequested() }
        }
    }
}

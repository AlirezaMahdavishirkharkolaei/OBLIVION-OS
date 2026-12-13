import QtQuick
import "../themes"

// Left navigation entry: icon, title, subtitle; active / hover / badge states.
Rectangle {
    id: root
    property string icon: ""
    property string title: ""
    property string subtitle: ""
    property bool active: false
    property int badge: 0
    property string badgeLevel: "warning"
    property bool compact: false
    signal clicked()
    implicitHeight: compact ? Theme.sp(10) : Theme.sp(13)
    radius: Theme.radiusSm
    color: active ? Theme.selected : mouse.containsMouse ? Theme.hover : "transparent"
    border.width: active ? Theme.borderWidth : 0
    border.color: Theme.border
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: title
    Keys.onReturnPressed: clicked()
    Keys.onSpacePressed: clicked()
    Behavior on color { ColorAnimation { duration: Theme.durFast } }

    Rectangle {   // active marker
        width: 3; radius: 1.5
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom; margins: Theme.sp(2) }
        color: Theme.accent
        visible: root.active
    }
    Rectangle {   // focus ring
        anchors.fill: parent; color: "transparent"; radius: parent.radius
        border.color: Theme.accent; border.width: 1; visible: root.activeFocus
    }
    Rectangle {
        id: iconBox
        width: root.compact ? Theme.sp(8) : Theme.sp(9); height: width
        radius: Theme.radiusSm
        anchors { left: parent.left; leftMargin: Theme.sp(3); verticalCenter: parent.verticalCenter }
        color: root.active ? Theme.accentSoft : "transparent"
        border.color: root.active || mouse.containsMouse ? Theme.borderStrong : Theme.border
        border.width: 1
        OIcon { anchors.centerIn: parent; name: root.icon; size: Theme.iconMd; dim: !root.active && !mouse.containsMouse }
    }
    Column {
        anchors { left: iconBox.right; leftMargin: Theme.sp(3); right: badgeBox.left; rightMargin: Theme.sp(1); verticalCenter: parent.verticalCenter }
        visible: !root.compact || true
        Text { text: root.title; width: parent.width; elide: Text.ElideRight
               color: root.active ? Theme.textPrimary : Theme.textSecondary
               font { family: Theme.uiFont; pixelSize: Theme.fontMd; weight: Font.DemiBold } }
        Text { text: root.subtitle; visible: !root.compact && text !== ""; width: parent.width; elide: Text.ElideRight
               color: Theme.textMuted; font { family: Theme.uiFont; pixelSize: Theme.fontXs } }
    }
    Rectangle {
        id: badgeBox
        visible: root.badge > 0
        width: visible ? Math.max(height, badgeText.implicitWidth + 8) : 0; height: Theme.sp(4) + 2; radius: height / 2
        anchors { right: parent.right; rightMargin: Theme.sp(2); verticalCenter: parent.verticalCenter }
        color: Theme.stateColor(root.badgeLevel)
        Text { id: badgeText; anchors.centerIn: parent; text: root.badge > 99 ? "99+" : root.badge; color: Theme.obsidian
               font { family: Theme.uiFont; pixelSize: Theme.fontXs; weight: Font.Bold } }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.clicked() }
}

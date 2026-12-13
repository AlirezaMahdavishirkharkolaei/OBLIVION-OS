import QtQuick
import "../themes"

// Translucent graphite panel with hairline border and corner brackets.
Item {
    id: root
    property string title: ""
    property string icon: ""
    property bool brackets: true
    property bool header: title !== ""
    property color accent: Theme.accent
    property alias headerRight: headerRightSlot.data
    default property alias content: body.data
    property int padding: Theme.sp(3)

    Rectangle {
        id: bg
        anchors.fill: parent
        color: Theme.surface
        radius: Theme.radiusMd
        border.width: Theme.borderWidth
        border.color: Theme.border
        // inner top highlight
        Rectangle {
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 1 }
            height: parent.height * 0.35
            radius: Theme.radiusMd
            gradient: Gradient {
                GradientStop { position: 0; color: Qt.rgba(0.45, 0.91, 1, 0.05) }
                GradientStop { position: 1; color: "transparent" }
            }
        }
    }
    // corner brackets
    Repeater {
        model: root.brackets ? 4 : 0
        delegate: Item {
            width: Theme.sp(3); height: width
            x: (index % 2 === 0) ? -1 : root.width - width + 1
            y: (index < 2) ? -1 : root.height - height + 1
            Rectangle { width: parent.width; height: 2; color: root.accent; opacity: 0.85
                        y: index < 2 ? 0 : parent.height - 2 }
            Rectangle { width: 2; height: parent.height; color: root.accent; opacity: 0.85
                        x: index % 2 === 0 ? 0 : parent.width - 2 }
        }
    }
    Item {
        id: headerBar
        visible: root.header
        anchors { left: parent.left; right: parent.right; top: parent.top; leftMargin: root.padding; rightMargin: root.padding; topMargin: Theme.sp(2) }
        height: visible ? Theme.sp(7) : 0
        Row {
            spacing: Theme.sp(2)
            anchors.verticalCenter: parent.verticalCenter
            OIcon { name: root.icon; size: Theme.iconSm; visible: root.icon !== ""; anchors.verticalCenter: parent.verticalCenter }
            Text {
                text: root.title.toUpperCase()
                color: Theme.textSecondary
                font { family: Theme.uiFont; pixelSize: Theme.fontSm; weight: Font.DemiBold; letterSpacing: 1.6 }
                anchors.verticalCenter: parent.verticalCenter
            }
        }
        Row { id: headerRightSlot; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: Theme.sp(2) }
        Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 1; color: Theme.border; opacity: 0.6 }
    }
    Item {
        id: body
        anchors { left: parent.left; right: parent.right; top: headerBar.visible ? headerBar.bottom : parent.top; bottom: parent.bottom
                  margins: root.padding; topMargin: headerBar.visible ? Theme.sp(2) : root.padding }
    }
}

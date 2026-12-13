import QtQuick
import "../themes"

// Toggle switch with label.
Item {
    id: root
    property bool checked: false
    property string text: ""
    property string description: ""
    signal toggled(bool checked)
    implicitHeight: Math.max(Theme.sp(8), labels.implicitHeight)
    implicitWidth: track.width + Theme.sp(3) + labels.implicitWidth
    activeFocusOnTab: true
    Accessible.role: Accessible.CheckBox
    Accessible.name: text
    Accessible.checked: checked
    Keys.onSpacePressed: { checked = !checked; toggled(checked) }
    Rectangle {
        id: track
        width: Theme.sp(11); height: Theme.sp(5) + 2; radius: height / 2
        anchors.verticalCenter: parent.verticalCenter
        color: root.checked ? Qt.rgba(0, 0.85, 1, 0.35) : Theme.surfaceSunken
        border.color: root.checked || root.activeFocus ? Theme.accent : Theme.border
        Behavior on color { ColorAnimation { duration: Theme.durFast } }
        Rectangle {
            width: parent.height - 6; height: width; radius: width / 2
            y: 3; x: root.checked ? parent.width - width - 3 : 3
            color: root.checked ? Theme.iceBlue : Theme.textMuted
            Behavior on x { NumberAnimation { duration: Theme.durFast; easing.type: Easing.OutCubic } }
        }
    }
    Column {
        id: labels
        anchors { left: track.right; leftMargin: Theme.sp(3); right: parent.right; verticalCenter: parent.verticalCenter }
        Text { text: root.text; color: Theme.textPrimary; font { family: Theme.uiFont; pixelSize: Theme.fontMd } }
        Text { text: root.description; visible: text !== ""; color: Theme.textMuted; width: parent.width; wrapMode: Text.Wrap
               font { family: Theme.uiFont; pixelSize: Theme.fontXs } }
    }
    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                onClicked: { root.forceActiveFocus(); root.checked = !root.checked; root.toggled(root.checked) } }
}

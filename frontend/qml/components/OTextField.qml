import QtQuick
import QtQuick.Controls
import "../themes"

TextField {
    id: root
    property bool error: false
    property string icon: ""
    color: Theme.textPrimary
    placeholderTextColor: Theme.textMuted
    selectionColor: Theme.steelBlue
    selectedTextColor: Theme.softWhite
    font { family: Theme.uiFont; pixelSize: Theme.fontMd }
    leftPadding: icon !== "" ? Theme.sp(9) : Theme.sp(3)
    rightPadding: Theme.sp(3)
    implicitHeight: Theme.sp(9)
    background: Rectangle {
        radius: Theme.radiusSm
        color: Theme.surfaceSunken
        border.width: Theme.borderWidth
        border.color: root.error ? Theme.red : root.activeFocus ? Theme.accent : Theme.border
        OIcon { name: root.icon; visible: root.icon !== ""; size: Theme.iconSm; dim: !root.activeFocus
                anchors { left: parent.left; leftMargin: Theme.sp(3); verticalCenter: parent.verticalCenter } }
    }
}

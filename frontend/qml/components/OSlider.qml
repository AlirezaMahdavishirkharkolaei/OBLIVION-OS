import QtQuick
import QtQuick.Controls
import "../themes"

Slider {
    id: root
    implicitHeight: Theme.sp(8)
    background: Rectangle {
        x: root.leftPadding; y: root.topPadding + root.availableHeight / 2 - height / 2
        width: root.availableWidth; height: 4; radius: 2; color: Theme.surfaceSunken; border.color: Theme.border
        Rectangle { width: root.visualPosition * parent.width; height: parent.height; radius: 2; color: Theme.accent }
    }
    handle: Rectangle {
        x: root.leftPadding + root.visualPosition * (root.availableWidth - width)
        y: root.topPadding + root.availableHeight / 2 - height / 2
        width: Theme.sp(4) + 2; height: width; radius: width / 2
        color: root.pressed ? Theme.softWhite : Theme.iceBlue
        border.color: Theme.accent; border.width: root.activeFocus ? 2 : 1
    }
}

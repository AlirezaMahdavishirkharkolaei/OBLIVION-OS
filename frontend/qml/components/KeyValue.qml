import QtQuick
import "../themes"

// "Label ........ value" row used in info panels.
Item {
    id: root
    property string label: ""
    property string value: ""
    property color valueColor: Theme.textPrimary
    property bool mono: false
    implicitHeight: Math.max(l.implicitHeight, v.implicitHeight) + Theme.sp(1)
    Text { id: l; text: root.label; color: Theme.textSecondary; font { family: Theme.uiFont; pixelSize: Theme.fontSm } width: parent.width * 0.4; elide: Text.ElideRight }
    Text { id: v; text: root.value === "" ? "N/A" : root.value; color: root.value === "" ? Theme.textMuted : root.valueColor
           anchors.right: parent.right; width: parent.width * 0.6; horizontalAlignment: Text.AlignRight; elide: Text.ElideMiddle
           font { family: root.mono ? Theme.monoFont : Theme.uiFont; pixelSize: root.mono ? Theme.fontXs + 1 : Theme.fontSm; weight: Font.DemiBold } }
}

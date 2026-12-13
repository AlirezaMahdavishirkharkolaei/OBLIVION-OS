import QtQuick
import QtQuick.Controls
import "../themes"

ToolTip {
    id: tip
    delay: 500
    contentItem: Text { text: tip.text; color: Theme.textPrimary; font { family: Theme.uiFont; pixelSize: Theme.fontSm } }
    background: Rectangle { color: Theme.surfaceRaised; border.color: Theme.border; radius: Theme.radiusSm }
}

import QtQuick
import QtQuick.Controls
import "../themes"

ComboBox {
    id: root
    implicitHeight: Theme.sp(9)
    font { family: Theme.uiFont; pixelSize: Theme.fontMd }
    contentItem: Text {
        leftPadding: Theme.sp(3); rightPadding: Theme.sp(8)
        text: root.displayText; color: Theme.textPrimary; font: root.font
        verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
    }
    indicator: OIcon { name: "chevron-down"; size: Theme.iconSm; x: root.width - width - Theme.sp(3); y: (root.height - height) / 2 }
    background: Rectangle { radius: Theme.radiusSm; color: Theme.surfaceSunken; border.color: root.activeFocus || root.hovered ? Theme.accent : Theme.border }
    delegate: ItemDelegate {
        width: root.width
        highlighted: root.highlightedIndex === index
        contentItem: Text { text: root.textRole ? (Array.isArray(root.model) ? modelData[root.textRole] : model[root.textRole]) : modelData
                            color: highlighted ? Theme.textPrimary : Theme.textSecondary; font: root.font; elide: Text.ElideRight
                            verticalAlignment: Text.AlignVCenter }
        background: Rectangle { color: highlighted ? Theme.selected : "transparent" }
    }
    popup: Popup {
        y: root.height + 2; width: root.width; padding: 1
        implicitHeight: Math.min(contentItem.implicitHeight + 2, Theme.sp(80))
        contentItem: ListView { clip: true; implicitHeight: contentHeight; model: root.popup.visible ? root.delegateModel : null
                                currentIndex: root.highlightedIndex; ScrollIndicator.vertical: ScrollIndicator {} }
        background: Rectangle { color: Theme.surfaceRaised; border.color: Theme.border; radius: Theme.radiusSm }
    }
}

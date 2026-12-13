import QtQuick
import QtQuick.Controls
import "../themes"

// Scrollable, selectable, read-only text output (scan output, logs).
ScrollView {
    id: root
    property alias text: area.text
    property alias textFormat: area.textFormat
    property bool autoScroll: true
    clip: true
    background: Rectangle { color: Theme.obsidian; radius: Theme.radiusSm; border.color: Theme.border }
    TextArea {
        id: area
        readOnly: true
        selectByMouse: true
        wrapMode: TextEdit.WrapAnywhere
        color: Theme.textPrimary
        selectionColor: Theme.steelBlue
        font { family: Theme.monoFont; pixelSize: Theme.fontXs + 1 }
        background: null
        onTextChanged: if (root.autoScroll) cursorPosition = length
    }
}

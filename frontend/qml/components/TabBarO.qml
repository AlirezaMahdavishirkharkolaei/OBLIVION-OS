import QtQuick
import "../themes"

// Segmented tab selector. model: list of strings.
Row {
    id: root
    property var model: []
    property int currentIndex: 0
    spacing: Theme.sp(1)
    Repeater {
        model: root.model
        NeonButton { text: modelData; compact: true; variant: "ghost"; checked: index === root.currentIndex; onClicked: root.currentIndex = index }
    }
}

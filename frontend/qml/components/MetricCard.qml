import QtQuick
import QtQuick.Layouts
import "../themes"

// Compact live metric: label, big value (or N/A), unit, sparkline.
GlassPanel {
    id: root
    property string label: ""
    property string icon: ""
    property var value: null           // number or null -> N/A
    property string unit: "%"
    property int decimals: 0
    property string valueText: ""      // overrides formatted value
    property string sub: ""
    property var history: []
    property real maxValue: 100
    property color tone: Theme.accent
    brackets: false
    padding: Theme.sp(3)
    implicitHeight: Theme.sp(22)

    readonly property bool available: valueText !== "" || (value !== null && value !== undefined && !isNaN(value))
    Accessible.name: label + " " + (available ? display.text : "not available")

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.sp(1)
        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.sp(2)
            OIcon { name: root.icon; size: Theme.iconSm; visible: root.icon !== "" }
            Text { text: root.label; color: Theme.textSecondary; font { family: Theme.uiFont; pixelSize: Theme.fontSm; weight: Font.DemiBold }
                   Layout.fillWidth: true; elide: Text.ElideRight }
            Text { text: root.sub; color: Theme.textMuted; font { family: Theme.uiFont; pixelSize: Theme.fontXs } visible: text !== "" }
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Theme.sp(2)
            Row {
                Layout.alignment: Qt.AlignBottom
                Text {
                    id: display
                    text: root.valueText !== "" ? root.valueText : (root.available ? Number(root.value).toFixed(root.decimals) : "N/A")
                    color: root.available ? root.tone : Theme.textMuted
                    font { family: Theme.displayFont; pixelSize: Theme.fontXl; weight: Font.Bold }
                }
                Text { text: root.available && root.valueText === "" ? root.unit : ""; color: root.tone; opacity: 0.8
                       font { family: Theme.uiFont; pixelSize: Theme.fontMd; weight: Font.DemiBold } anchors.baseline: display.baseline; leftPadding: 2 }
            }
            SystemGraph {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: Theme.sp(6)
                values: root.history
                maxValue: root.maxValue
                color: root.tone
                visible: root.history.length > 1 && root.available
                grid: false
            }
        }
    }
}

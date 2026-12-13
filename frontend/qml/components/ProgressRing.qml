import QtQuick
import QtQuick.Shapes
import "../themes"

// Circular gauge (value 0..100 or null -> N/A).
Item {
    id: root
    property var value: 0
    property string label: ""
    property color color: Theme.accent
    property int size: Theme.sp(24)
    property real thickness: Math.max(4, size / 14)
    readonly property bool available: value !== null && value !== undefined && !isNaN(value)
    property real shown: available ? Math.max(0, Math.min(100, value)) : 0
    Behavior on shown { NumberAnimation { duration: Theme.durSlow; easing.type: Easing.OutCubic } }
    width: size; height: size
    implicitWidth: size; implicitHeight: size
    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeColor: Qt.rgba(root.color.r, root.color.g, root.color.b, 0.15); strokeWidth: root.thickness; fillColor: "transparent"
            PathAngleArc { centerX: root.size / 2; centerY: root.size / 2; radiusX: root.size / 2 - root.thickness; radiusY: radiusX; startAngle: 0; sweepAngle: 360 } }
        ShapePath { strokeColor: root.color; strokeWidth: root.thickness; fillColor: "transparent"; capStyle: ShapePath.RoundCap
            PathAngleArc { centerX: root.size / 2; centerY: root.size / 2; radiusX: root.size / 2 - root.thickness; radiusY: radiusX; startAngle: -90; sweepAngle: 3.6 * root.shown } }
    }
    Column {
        anchors.centerIn: parent
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: root.available ? Math.round(root.shown) + "%" : "N/A"
               color: root.available ? Theme.textPrimary : Theme.textMuted; font { family: Theme.displayFont; pixelSize: root.size / 5; weight: Font.Bold } }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: root.label; visible: text !== ""; color: Theme.textSecondary
               font { family: Theme.uiFont; pixelSize: Math.max(Theme.fontXs, root.size / 10) } }
    }
}

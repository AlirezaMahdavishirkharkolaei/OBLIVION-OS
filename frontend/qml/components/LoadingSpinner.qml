import QtQuick
import QtQuick.Shapes
import "../themes"

// Loading state: rotating arc (static dashed ring when reduced motion is on).
Item {
    id: root
    property int size: Theme.iconMd
    property bool running: true
    property color color: Theme.accent
    width: size; height: size
    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        rotation: 0
        ShapePath {
            strokeColor: root.color; strokeWidth: Math.max(2, root.size / 10); fillColor: "transparent"; capStyle: ShapePath.RoundCap
            PathAngleArc { centerX: root.size / 2; centerY: root.size / 2; radiusX: root.size / 2 - 2; radiusY: radiusX; startAngle: 0; sweepAngle: 270 }
        }
        RotationAnimation on rotation { from: 0; to: 360; duration: 900; loops: Animation.Infinite; running: root.running && root.visible && !Theme.reducedMotion }
    }
}

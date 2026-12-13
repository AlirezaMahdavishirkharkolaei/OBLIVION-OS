import QtQuick
import QtQuick.Shapes
import "../themes"

// One animated ring: dashed/segmented arcs rotating at a given speed.
Item {
    id: root
    property real radius: 100
    property real thickness: 2
    property color color: Theme.accent
    property real opacityLevel: 0.8
    property int segments: 1            // number of arcs
    property real gap: 12               // degrees between arcs
    property real duration: 20000       // ms per revolution (0 = static)
    property bool clockwise: true
    property bool dashed: false
    property bool running: true
    width: radius * 2 + thickness * 2; height: width
    opacity: opacityLevel

    Item {
        id: spinner
        anchors.fill: parent
        Repeater {
            model: root.segments
            delegate: Shape {
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: root.color
                    strokeWidth: root.thickness
                    fillColor: "transparent"
                    capStyle: ShapePath.FlatCap
                    strokeStyle: root.dashed ? ShapePath.DashLine : ShapePath.SolidLine
                    dashPattern: [1, 3]
                    PathAngleArc {
                        centerX: root.width / 2; centerY: root.height / 2
                        radiusX: root.radius; radiusY: root.radius
                        startAngle: index * 360 / root.segments
                        sweepAngle: 360 / root.segments - (root.segments > 1 ? root.gap : 0)
                    }
                }
            }
        }
        RotationAnimation on rotation {
            from: 0; to: root.clockwise ? 360 : -360
            duration: Math.max(root.duration, 1000)
            loops: Animation.Infinite
            running: root.running && root.duration > 0 && root.visible && !Theme.reducedMotion
        }
    }
}

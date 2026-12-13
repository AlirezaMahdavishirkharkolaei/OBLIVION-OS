import QtQuick
import "../themes"

// Primary interactive control. variant: primary | ghost | danger | success
Rectangle {
    id: root
    property string text: ""
    property string icon: ""
    property string variant: "primary"
    property bool busy: false
    property bool compact: false
    property bool checked: false
    property string tooltip: ""
    signal clicked()

    readonly property color tone: variant === "danger" ? Theme.red : variant === "success" ? Theme.green
                                 : variant === "warning" ? Theme.orange : Theme.accent
    implicitHeight: compact ? Theme.sp(7) : Theme.sp(9)
    implicitWidth: Math.max(implicitHeight, row.implicitWidth + Theme.sp(compact ? 4 : 6))
    radius: Theme.radiusSm
    color: !enabled ? Qt.rgba(0.17, 0.24, 0.29, 0.35)
         : mouse.pressed ? Qt.rgba(tone.r, tone.g, tone.b, 0.32)
         : (mouse.containsMouse || checked) ? Qt.rgba(tone.r, tone.g, tone.b, 0.2)
         : variant === "ghost" ? "transparent" : Qt.rgba(tone.r, tone.g, tone.b, 0.1)
    border.width: Theme.borderWidth
    border.color: !enabled ? Theme.disabled : (mouse.containsMouse || activeFocus || checked) ? tone
                 : Qt.rgba(tone.r, tone.g, tone.b, variant === "ghost" ? 0.25 : 0.55)
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: text || tooltip || icon
    Keys.onReturnPressed: if (enabled) clicked()
    Keys.onSpacePressed: if (enabled) clicked()
    Behavior on color { ColorAnimation { duration: Theme.durFast } }

    // outer glow when hovered
    Rectangle {
        anchors.fill: parent; anchors.margins: -3
        radius: parent.radius + 3; color: "transparent"
        border.width: 3; border.color: Theme.glowColor(root.tone, 0.35)
        visible: root.enabled && (mouse.containsMouse || root.activeFocus)
    }
    Row {
        id: row
        anchors.centerIn: parent
        spacing: Theme.sp(2)
        OIcon { name: root.icon; size: Theme.iconSm; visible: root.icon !== "" && !root.busy; anchors.verticalCenter: parent.verticalCenter }
        LoadingSpinner { size: Theme.iconSm; visible: root.busy; running: root.busy; anchors.verticalCenter: parent.verticalCenter }
        Text {
            visible: root.text !== ""
            text: root.text
            color: root.enabled ? (root.variant === "primary" || root.variant === "ghost" ? Theme.textPrimary : root.tone) : Theme.textMuted
            font { family: Theme.uiFont; pixelSize: root.compact ? Theme.fontSm : Theme.fontMd; weight: Font.DemiBold; letterSpacing: 0.8 }
            anchors.verticalCenter: parent.verticalCenter
        }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: root.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: if (root.enabled && !root.busy) { root.forceActiveFocus(); root.clicked() }
    }
    OToolTip { text: root.tooltip; visible: root.tooltip !== "" && mouse.containsMouse }
}

import QtQuick
import "../themes"

// Toast notification with severity colour, auto-dismiss and slide-in.
Rectangle {
    id: root
    property string severity: "info"
    property string title: ""
    property string body: ""
    property int timeout: 6000
    signal dismissed()
    readonly property color tone: Theme.stateColor(severity === "ok" ? "ok" : severity)
    width: Theme.sp(90)
    height: col.implicitHeight + Theme.sp(6)
    radius: Theme.radiusMd
    color: Theme.surfaceRaised
    border.color: Qt.rgba(tone.r, tone.g, tone.b, 0.7)
    border.width: 1
    opacity: 0
    x: Theme.sp(6)
    Component.onCompleted: { opacity = 1; x = 0 }
    Behavior on opacity { NumberAnimation { duration: Theme.durMed } }
    Behavior on x { NumberAnimation { duration: Theme.durMed; easing.type: Easing.OutCubic } }
    Accessible.role: Accessible.AlertMessage
    Accessible.name: title + ". " + body
    Rectangle { width: 3; anchors { left: parent.left; top: parent.top; bottom: parent.bottom; margins: Theme.sp(2) } radius: 1.5; color: root.tone }
    Column {
        id: col
        anchors { left: parent.left; right: closeBtn.left; top: parent.top; margins: Theme.sp(3); leftMargin: Theme.sp(5) }
        spacing: Theme.sp(1)
        Row {
            spacing: Theme.sp(2)
            OIcon { name: root.severity === "critical" || root.severity === "warning" ? "warning" : root.severity === "ok" ? "check" : "info"; size: Theme.iconSm }
            Text { text: root.title; color: root.tone; font { family: Theme.uiFont; pixelSize: Theme.fontMd; weight: Font.Bold } }
        }
        Text { text: root.body; width: parent.width; wrapMode: Text.Wrap; color: Theme.textSecondary; visible: text !== ""
               font { family: Theme.uiFont; pixelSize: Theme.fontSm } maximumLineCount: 4; elide: Text.ElideRight }
    }
    Item {
        id: closeBtn
        width: Theme.sp(6); height: width
        anchors { right: parent.right; top: parent.top; margins: Theme.sp(2) }
        OIcon { anchors.centerIn: parent; name: "close"; size: Theme.iconSm; dim: true }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.dismissed() }
    }
    Timer { interval: root.timeout; running: root.timeout > 0; onTriggered: root.dismissed() }
}

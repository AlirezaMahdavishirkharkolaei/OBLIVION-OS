import QtQuick
import QtQuick.Layouts
import "../themes"

// Title strip at the top of every application screen.
RowLayout {
    id: root
    property string icon: ""
    property string title: ""
    property string subtitle: ""
    default property alias actions: actionRow.data
    spacing: Theme.sp(3)
    Rectangle {
        Layout.preferredWidth: Theme.sp(11); Layout.preferredHeight: Theme.sp(11)
        radius: Theme.radiusMd; color: Theme.accentSoft; border.color: Theme.borderStrong
        OIcon { anchors.centerIn: parent; name: root.icon; size: Theme.iconLg }
    }
    Column {
        Layout.fillWidth: true
        Text { text: root.title.toUpperCase(); color: Theme.textPrimary; font { family: Theme.displayFont; pixelSize: Theme.fontXl; weight: Font.Bold; letterSpacing: 2 } }
        Text { text: root.subtitle; color: Theme.textSecondary; visible: text !== ""; font { family: Theme.uiFont; pixelSize: Theme.fontSm } }
    }
    Row { id: actionRow; spacing: Theme.sp(2); Layout.alignment: Qt.AlignVCenter }
}

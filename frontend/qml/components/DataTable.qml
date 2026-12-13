import QtQuick
import QtQuick.Controls
import "../themes"

// Lightweight table. columns: [{title, role, width (fraction), mono, color(fn)}]
Item {
    id: root
    property var columns: []
    property var rows: []
    property int currentIndex: -1
    property string emptyText: "No data"
    signal activated(int index, var row)
    signal selected(int index, var row)
    clip: true
    Rectangle {
        id: header
        width: parent.width; height: Theme.sp(8)
        color: Theme.accentSoft
        Row {
            anchors.fill: parent; anchors.leftMargin: Theme.sp(2)
            Repeater {
                model: root.columns
                Text { width: (root.width - Theme.sp(4)) * modelData.width; anchors.verticalCenter: parent.verticalCenter
                       text: modelData.title; color: Theme.textSecondary; elide: Text.ElideRight
                       font { family: Theme.uiFont; pixelSize: Theme.fontXs; weight: Font.Bold; letterSpacing: 1.2; capitalization: Font.AllUppercase } }
            }
        }
    }
    ListView {
        id: list
        anchors { left: parent.left; right: parent.right; top: header.bottom; bottom: parent.bottom }
        model: root.rows
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        currentIndex: root.currentIndex
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        delegate: Rectangle {
            id: rowItem
            required property var modelData
            required property int index
            width: list.width; height: Theme.sp(8)
            color: index === root.currentIndex ? Theme.selected : rowMouse.containsMouse ? Theme.hover : index % 2 ? Qt.rgba(1, 1, 1, 0.015) : "transparent"
            Row {
                anchors.fill: parent; anchors.leftMargin: Theme.sp(2)
                Repeater {
                    model: root.columns
                    Text {
                        width: (root.width - Theme.sp(4)) * modelData.width
                        anchors.verticalCenter: parent.verticalCenter
                        readonly property var raw: rowItem.modelData[modelData.role]
                        text: modelData.format ? modelData.format(raw, rowItem.modelData) : (raw === null || raw === undefined || raw === "" ? "—" : String(raw))
                        color: modelData.color ? modelData.color(raw, rowItem.modelData) : Theme.textPrimary
                        elide: Text.ElideRight
                        font { family: modelData.mono ? Theme.monoFont : Theme.uiFont; pixelSize: modelData.mono ? Theme.fontXs + 1 : Theme.fontSm }
                    }
                }
            }
            MouseArea { id: rowMouse; anchors.fill: parent; hoverEnabled: true
                        onClicked: { root.currentIndex = rowItem.index; root.selected(rowItem.index, rowItem.modelData) }
                        onDoubleClicked: root.activated(rowItem.index, rowItem.modelData) }
        }
    }
    Text { anchors.centerIn: list; visible: (root.rows || []).length === 0; text: root.emptyText; color: Theme.textMuted
           font { family: Theme.uiFont; pixelSize: Theme.fontSm } }
}

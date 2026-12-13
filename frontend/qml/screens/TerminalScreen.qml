import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"
import "../widgets"

// Full-size terminal: tabs, shell selection, command history, shortcuts.
Item {
    id: root
    signal navigate(string screen)
    property var shells: Terminal.shells()
    property var history: []
    function refreshHistory() { history = Terminal.commandHistory(200) }
    Component.onCompleted: refreshHistory()

    RowLayout {
        anchors.fill: parent
        spacing: Theme.sp(3)
        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: Theme.sp(3)
            ScreenHeader {
                Layout.fillWidth: true
                icon: "terminal"; title: "Terminal"; subtitle: "Real shell sessions on pseudo-terminals · Ctrl+Shift+T new tab · Ctrl+Shift+C/V copy/paste"
                OComboBox { id: shellBox; width: Theme.sp(44); model: root.shells }
                NeonButton { text: "New session"; icon: "plus"; onClicked: ws.newTab(shellBox.currentText) }
                NeonButton { text: "Konsole"; icon: "terminal"; variant: "ghost"; visible: Apps.apps.length >= 0 && Apps.available("org.kde.konsole")
                             onClicked: Apps.launch("org.kde.konsole") }
            }
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                padding: Theme.sp(2); brackets: false
                TerminalWorkspace { id: ws; anchors.fill: parent; shell: shellBox.currentText
                                    onActivated: win.terminalTarget = ws
                                    Component.onCompleted: win.terminalTarget = ws }
            }
        }
        GlassPanel {
            Layout.preferredWidth: Theme.sp(70); Layout.fillWidth: false; Layout.fillHeight: true
            visible: !win.compact
            title: "Command history"; icon: "history"
            headerRight: [ NeonButton { icon: "refresh"; compact: true; variant: "ghost"; tooltip: "Reload"; onClicked: root.refreshHistory() } ]
            ColumnLayout {
                anchors.fill: parent
                BodyText { Layout.fillWidth: true; muted: true; font.pixelSize: Theme.fontXs
                           text: "From your shell history file. Click to insert into the active terminal (not executed)." }
                ListView {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    clip: true; model: root.history
                    delegate: Rectangle {
                        width: ListView.view.width; height: Theme.sp(7)
                        color: hm.containsMouse ? Theme.hover : "transparent"
                        Text { anchors.verticalCenter: parent.verticalCenter; x: Theme.sp(2); width: parent.width - Theme.sp(4)
                               text: modelData; color: Theme.textPrimary; elide: Text.ElideRight; font { family: Theme.monoFont; pixelSize: Theme.fontXs + 1 } }
                        MouseArea { id: hm; anchors.fill: parent; hoverEnabled: true; onClicked: ws.insertCommand(modelData) }
                    }
                    Text { anchors.centerIn: parent; visible: root.history.length === 0; text: "No history yet"; color: Theme.textMuted
                           font { family: Theme.uiFont; pixelSize: Theme.fontSm } }
                }
            }
        }
    }
}

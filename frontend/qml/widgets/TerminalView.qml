import QtQuick
import QtQuick.Controls
import "../themes"
import "../components"

// Renders one real PTY session (backend/terminal) and forwards keyboard input.
FocusScope {
    id: root
    property int sessionId: -1
    property bool alive: sessionId > 0 && Terminal.alive(sessionId)
    property int fontSize: Theme.fs(13)
    property bool followOutput: true
    signal exited(int code)
    signal restartRequested()

    FontMetrics { id: fm; font.family: Theme.monoFont; font.pixelSize: root.fontSize }
    readonly property int cols: Math.max(20, Math.floor((flick.width - 16) / Math.max(1, fm.averageCharacterWidth)))
    readonly property int rows: Math.max(5, Math.floor((flick.height - 8) / Math.max(1, fm.lineSpacing)))
    onColsChanged: resizeTimer.restart()
    onRowsChanged: resizeTimer.restart()
    Timer { id: resizeTimer; interval: 80; onTriggered: if (root.sessionId > 0) Terminal.resize(root.sessionId, root.cols, root.rows) }

    function refresh() {
        if (sessionId <= 0) return
        output.text = Terminal.html(sessionId)
        if (followOutput) Qt.callLater(function() { flick.contentY = Math.max(0, flick.contentHeight - flick.height) })
    }
    function copySelection() { if (output.selectedText.length) output.copy() }
    function pasteClipboard() { clip.text = ""; clip.paste(); if (clip.text.length) Terminal.paste(sessionId, clip.text) }
    function insertText(t) { Terminal.write(sessionId, t); root.forceActiveFocus() }

    Connections {
        target: Terminal
        function onSessionUpdated(id) { if (id === root.sessionId) root.refresh() }
        function onSessionClosed(id, code) { if (id === root.sessionId) { root.alive = false; root.exited(code) } }
    }
    Component.onCompleted: { refresh(); resizeTimer.start() }
    onSessionIdChanged: refresh()

    TextEdit { id: clip; visible: false }   // clipboard helper

    Rectangle { anchors.fill: parent; color: Qt.rgba(0.01, 0.025, 0.04, 0.92); radius: Theme.radiusSm
                border.color: root.activeFocus ? Theme.border : "transparent" }
    Flickable {
        id: flick
        anchors.fill: parent; anchors.margins: Theme.sp(2)
        contentWidth: width; contentHeight: output.paintedHeight + 8
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        onMovementEnded: root.followOutput = contentY >= contentHeight - height - fm.lineSpacing * 2
        TextEdit {
            id: output
            width: flick.width
            readOnly: true
            selectByMouse: true
            activeFocusOnPress: false
            textFormat: TextEdit.RichText
            color: Theme.textPrimary
            selectionColor: Theme.steelBlue
            selectedTextColor: Theme.softWhite
            font { family: Theme.monoFont; pixelSize: root.fontSize }
            wrapMode: TextEdit.NoWrap
        }
        WheelHandler { onWheel: (e) => { root.followOutput = false } }
    }
    Text {
        anchors.centerIn: parent
        visible: !root.alive && root.sessionId > 0
        text: "Session ended — press Enter to restart"
        color: Theme.orange
        font { family: Theme.uiFont; pixelSize: Theme.fontMd }
    }
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.MiddleButton | Qt.RightButton
        onClicked: (e) => { root.forceActiveFocus(); if (e.button === Qt.MiddleButton) root.pasteClipboard(); else menu.popup() }
    }
    TapHandler { onTapped: root.forceActiveFocus() }
    Menu {
        id: menu
        MenuItem { text: "Copy  (Ctrl+Shift+C)"; onTriggered: root.copySelection() }
        MenuItem { text: "Paste (Ctrl+Shift+V)"; onTriggered: root.pasteClipboard() }
        MenuItem { text: "Select all"; onTriggered: output.selectAll() }
        MenuItem { text: "Scroll to bottom"; onTriggered: { root.followOutput = true; root.refresh() } }
    }

    readonly property var keyNames: ({
        [Qt.Key_Up]: "Up", [Qt.Key_Down]: "Down", [Qt.Key_Left]: "Left", [Qt.Key_Right]: "Right",
        [Qt.Key_Home]: "Home", [Qt.Key_End]: "End", [Qt.Key_PageUp]: "PageUp", [Qt.Key_PageDown]: "PageDown",
        [Qt.Key_Insert]: "Insert", [Qt.Key_Delete]: "Delete", [Qt.Key_Backspace]: "Backspace", [Qt.Key_Tab]: "Tab",
        [Qt.Key_Backtab]: "Backtab", [Qt.Key_Return]: "Return", [Qt.Key_Enter]: "Enter", [Qt.Key_Escape]: "Escape",
        [Qt.Key_F1]: "F1", [Qt.Key_F2]: "F2", [Qt.Key_F3]: "F3", [Qt.Key_F4]: "F4", [Qt.Key_F5]: "F5", [Qt.Key_F6]: "F6",
        [Qt.Key_F7]: "F7", [Qt.Key_F8]: "F8", [Qt.Key_F9]: "F9", [Qt.Key_F10]: "F10", [Qt.Key_F11]: "F11", [Qt.Key_F12]: "F12"
    })
    Keys.onPressed: (event) => {
        if (root.sessionId <= 0) return
        if (!root.alive) { if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) { root.restartRequested(); event.accepted = true } return }
        var ctrl = event.modifiers & Qt.ControlModifier
        var shift = event.modifiers & Qt.ShiftModifier
        var alt = event.modifiers & Qt.AltModifier
        if (ctrl && shift && event.key === Qt.Key_C) { root.copySelection(); event.accepted = true; return }
        if (ctrl && shift && event.key === Qt.Key_V) { root.pasteClipboard(); event.accepted = true; return }
        if (shift && event.key === Qt.Key_PageUp) { flick.contentY = Math.max(0, flick.contentY - flick.height); root.followOutput = false; event.accepted = true; return }
        if (shift && event.key === Qt.Key_PageDown) { flick.contentY = Math.min(flick.contentHeight - flick.height, flick.contentY + flick.height); event.accepted = true; return }
        root.followOutput = true
        var name = root.keyNames[event.key] || ""
        var letter = (event.key >= Qt.Key_A && event.key <= Qt.Key_Z) ? String.fromCharCode(event.key) : ""
        if (ctrl && letter) { Terminal.sendKey(root.sessionId, letter, letter, true, !!alt); event.accepted = true; return }
        if (name || event.text.length) { Terminal.sendKey(root.sessionId, name, event.text, false, !!alt); event.accepted = true }
    }
}

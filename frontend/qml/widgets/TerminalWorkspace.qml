import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"

// Tabbed set of independent real shell sessions.
FocusScope {
    id: root
    property bool showWindowControls: false
    property bool expanded: false
    property string shell: ""
    signal expandRequested()
    signal minimizeRequested()
    signal activated()

    ListModel { id: tabs }       // {sid, title, alive}
    property int current: 0

    function newTab(sh) {
        var sid = Terminal.create(sh || root.shell, 100, 30)
        if (sid < 0) { App.postNotification("critical", "Terminal", "Could not start a shell"); return }
        tabs.append({ sid: sid, title: Terminal.title(sid) || "shell", alive: true })
        current = tabs.count - 1
    }
    function closeTab(i) {
        if (i < 0 || i >= tabs.count) return
        Terminal.close(tabs.get(i).sid)
        tabs.remove(i)
        if (tabs.count === 0) newTab()
        current = Math.min(current, tabs.count - 1)
    }
    function activeView() { return stack.children.length > current ? stack.children[current] : null }
    function insertCommand(cmd) {
        var v = activeView(); if (!v) return
        Terminal.write(v.sessionId, cmd)   // inserted, not executed: user presses Enter
        v.forceActiveFocus()
    }
    function focusTerminal() { var v = activeView(); if (v) v.forceActiveFocus() }
    Component.onCompleted: newTab()
    Component.onDestruction: { for (var i = 0; i < tabs.count; i++) Terminal.close(tabs.get(i).sid) }
    onActiveFocusChanged: if (activeFocus) activated()

    Connections {
        target: Terminal
        function onTitleChanged(id, title) { for (var i = 0; i < tabs.count; i++) if (tabs.get(i).sid === id) tabs.setProperty(i, "title", title) }
        function onSessionClosed(id, code) { for (var i = 0; i < tabs.count; i++) if (tabs.get(i).sid === id) tabs.setProperty(i, "alive", false) }
    }
    Shortcut { sequence: "Ctrl+Shift+T"; enabled: root.activeFocus || root.visible && root.focus; onActivated: root.newTab() }
    Shortcut { sequence: "Ctrl+Shift+W"; enabled: root.activeFocus; onActivated: root.closeTab(root.current) }
    Shortcut { sequence: "Ctrl+PgDown"; enabled: root.activeFocus; onActivated: root.current = (root.current + 1) % tabs.count }
    Shortcut { sequence: "Ctrl+PgUp"; enabled: root.activeFocus; onActivated: root.current = (root.current - 1 + tabs.count) % tabs.count }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.sp(1)
        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.sp(1)
            OIcon { name: "terminal"; size: Theme.iconSm; Layout.leftMargin: Theme.sp(1) }
            Text { text: "TERMINAL"; color: Theme.textSecondary; font { family: Theme.uiFont; pixelSize: Theme.fontXs; weight: Font.Bold; letterSpacing: 1.5 } Layout.rightMargin: Theme.sp(2) }
            Flickable {
                Layout.fillWidth: true; Layout.preferredHeight: Theme.sp(8)
                contentWidth: tabRow.width; clip: true; boundsBehavior: Flickable.StopAtBounds
                Row {
                    id: tabRow
                    spacing: Theme.sp(1)
                    Repeater {
                        model: tabs
                        TerminalTab {
                            title: model.title; alive: model.alive; active: index === root.current
                            onClicked: { root.current = index; root.focusTerminal() }
                            onCloseRequested: root.closeTab(index)
                        }
                    }
                }
            }
            NeonButton { icon: "plus"; compact: true; variant: "ghost"; tooltip: "New tab (Ctrl+Shift+T)"; onClicked: root.newTab() }
            NeonButton { icon: "copy"; compact: true; variant: "ghost"; tooltip: "Copy selection (Ctrl+Shift+C)"; onClicked: { var v = root.activeView(); if (v) v.copySelection() } }
            NeonButton { icon: "paste"; compact: true; variant: "ghost"; tooltip: "Paste (Ctrl+Shift+V)"; onClicked: { var v = root.activeView(); if (v) v.pasteClipboard() } }
            NeonButton { icon: "minimize"; compact: true; variant: "ghost"; visible: root.showWindowControls; tooltip: "Minimize terminal"; onClicked: root.minimizeRequested() }
            NeonButton { icon: root.expanded ? "chevron-down" : "chevron-up"; compact: true; variant: "ghost"; visible: root.showWindowControls
                         tooltip: root.expanded ? "Restore" : "Expand"; onClicked: root.expandRequested() }
        }
        Item {
            id: stack
            Layout.fillWidth: true
            Layout.fillHeight: true
            Repeater {
                model: tabs
                TerminalView {
                    anchors.fill: parent
                    sessionId: model.sid
                    visible: index === root.current
                    focus: index === root.current
                    onRestartRequested: {
                        var i = index; Terminal.close(model.sid); var sid = Terminal.create(root.shell, 100, 30)
                        tabs.set(i, { sid: sid, title: Terminal.title(sid) || "shell", alive: true })
                    }
                }
            }
        }
    }
}

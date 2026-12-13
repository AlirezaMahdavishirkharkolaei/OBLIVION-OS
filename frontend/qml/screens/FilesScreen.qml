import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"
import "../components"

// File system browser with safe operations (Trash instead of delete).
Item {
    id: root
    signal navigate(string screen)
    property string path: Files.home()
    property var listing: ({ entries: [] })
    property var selected: null
    property bool hidden: false
    property var results: null
    property var storage: Files.storage()
    property string clipboardPath: ""
    property var meta: selected ? Forensics.metadata(selected.path) : null
    function load(p) {
        var l = Files.list(p, hidden)
        if (l.error) { App.postNotification("warning", "File System", l.error); return }
        listing = l; path = l.path; selected = null; results = null
    }
    function notifyResult(err, okMsg) { if (err) App.postNotification("warning", "File operation", err); else { App.postNotification("ok", "File operation", okMsg); load(path) } }
    Component.onCompleted: load(path)

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.sp(3)
        ScreenHeader {
            Layout.fillWidth: true
            icon: "files"; title: "File System"; subtitle: "Browse, search and manage files safely"
            NeonButton { icon: "home"; variant: "ghost"; tooltip: "Home"; onClicked: root.load(Files.home()) }
            NeonButton { icon: "chevron-up"; variant: "ghost"; tooltip: "Parent folder"; onClicked: root.load(root.listing.parent) }
            NeonButton { icon: "refresh"; variant: "ghost"; tooltip: "Refresh"; onClicked: root.load(root.path) }
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.sp(2)
            OTextField { id: pathField; Layout.fillWidth: true; icon: "folder"; text: root.path; onAccepted: root.load(text) }
            OTextField { id: searchField; Layout.preferredWidth: Theme.sp(70); icon: "search"; placeholderText: "Search below this folder"
                         onAccepted: root.results = Files.search(root.path, text) }
            OSwitch { text: "Hidden"; checked: root.hidden; onToggled: (c) => { root.hidden = c; root.load(root.path) } }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: Theme.sp(3)
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                title: root.results ? "Search results (" + root.results.length + ")" : "Contents"
                icon: root.results ? "search" : "folder"
                headerRight: [ NeonButton { text: "Clear search"; compact: true; variant: "ghost"; visible: root.results !== null; onClicked: root.results = null } ]
                DataTable {
                    anchors.fill: parent
                    rows: root.results ? root.results : root.listing.entries
                    columns: root.results
                        ? [ { title: "Name", role: "name", width: 0.35 }, { title: "Path", role: "path", width: 0.65, mono: true } ]
                        : [ { title: "Name", role: "name", width: 0.42, format: (v, r) => (r.is_dir ? "▸ " : "  ") + v, color: (v, r) => r.is_dir ? Theme.iceBlue : Theme.textPrimary },
                            { title: "Size", role: "size_h", width: 0.14 }, { title: "Permissions", role: "mode", width: 0.18, mono: true },
                            { title: "Modified", role: "mtime", width: 0.26 } ]
                    emptyText: "Empty folder"
                    onSelected: (i, r) => root.selected = r
                    onActivated: (i, r) => { if (r.is_dir) root.load(r.path); else { var e = Files.open(r.path); if (e) App.postNotification("warning", "Open", e) } }
                }
            }
            ColumnLayout {
                Layout.preferredWidth: Theme.sp(80); Layout.fillWidth: false; Layout.fillHeight: true
                spacing: Theme.sp(3)
                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: false; Layout.preferredHeight: Theme.sp(80)
                    title: "File information"; icon: "info"
                    Column {
                        anchors.fill: parent; spacing: Theme.sp(1)
                        visible: root.meta !== null
                        KeyValue { width: parent.width; label: "Name"; value: root.selected ? root.selected.name : "" }
                        KeyValue { width: parent.width; label: "Type"; value: root.meta ? root.meta.type + " · " + root.meta.file_type : "" }
                        KeyValue { width: parent.width; label: "Size"; value: root.selected ? root.selected.size_h || "-" : "" }
                        KeyValue { width: parent.width; label: "Permissions"; mono: true; value: root.meta ? root.meta.mode : "" }
                        KeyValue { width: parent.width; label: "Owner / group"; value: root.meta ? root.meta.owner + " / " + root.meta.group : "" }
                        KeyValue { width: parent.width; label: "Modified"; value: root.meta ? root.meta.mtime : "" }
                        KeyValue { width: parent.width; label: "Changed"; value: root.meta ? root.meta.ctime : "" }
                        KeyValue { width: parent.width; label: "SUID / SGID"; value: root.meta ? (root.meta.suid ? "SUID " : "") + (root.meta.sgid ? "SGID" : "") || "none" : ""
                                   valueColor: root.meta && (root.meta.suid || root.meta.sgid) ? Theme.orange : Theme.textPrimary }
                    }
                    Text { anchors.centerIn: parent; visible: !root.selected; text: "Select a file"; color: Theme.textMuted; font.family: Theme.uiFont }
                }
                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: false; Layout.preferredHeight: Theme.sp(54)
                    title: "Operations"; icon: "settings"
                    Grid {
                        anchors.fill: parent; columns: 2; spacing: Theme.sp(2)
                        property real bw: (width - spacing) / 2
                        NeonButton { width: parent.bw; compact: true; text: "New folder"; icon: "plus"; enabled: root.listing.writable === true
                                     onClicked: { nameDlg.mode = "mkdir"; nameDlg.open() } }
                        NeonButton { width: parent.bw; compact: true; text: "Rename"; icon: "file"; enabled: root.selected !== null
                                     onClicked: { nameDlg.mode = "rename"; nameDlg.open() } }
                        NeonButton { width: parent.bw; compact: true; text: "Copy"; icon: "copy"; enabled: root.selected !== null
                                     onClicked: { root.clipboardPath = root.selected.path; App.postNotification("info", "Copied", root.selected.name) } }
                        NeonButton { width: parent.bw; compact: true; text: "Paste here"; icon: "paste"; enabled: root.clipboardPath !== ""
                                     onClicked: root.notifyResult(Files.copy(root.clipboardPath, root.path), "Copied into " + root.path) }
                        NeonButton { width: parent.bw; compact: true; text: "Open"; icon: "export"; enabled: root.selected !== null
                                     onClicked: { var e = Files.open(root.selected.path); if (e) App.postNotification("warning", "Open", e) } }
                        NeonButton { width: parent.bw; compact: true; text: "Move to Trash"; icon: "trash"; variant: "danger"; enabled: root.selected !== null
                                     onClicked: { trashDlg.message = "Move “" + root.selected.name + "” to the Trash? You can restore it from ~/.local/share/Trash."; trashDlg.open() } }
                        NeonButton { width: parent.bw; compact: true; text: "Hash / analyze"; icon: "hash"; enabled: root.selected !== null && !root.selected.is_dir
                                     onClicked: App.navigate("forensics", { path: root.selected.path }) }
                        NeonButton { width: parent.bw; compact: true; text: "Terminal here"; icon: "terminal"
                                     onClicked: App.sendToTerminal("cd " + JSON.stringify(root.path)) }
                    }
                }
                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    title: "Storage"; icon: "storage"
                    ListView {
                        anchors.fill: parent; clip: true; spacing: Theme.sp(2)
                        model: root.storage
                        delegate: Column {
                            width: ListView.view.width; spacing: 2
                            RowLayout { width: parent.width
                                Text { text: modelData.mount; color: Theme.textPrimary; Layout.fillWidth: true; elide: Text.ElideMiddle; font { family: Theme.monoFont; pixelSize: Theme.fontXs + 1 } }
                                Text { text: modelData.used_h + " / " + modelData.total_h; color: Theme.textSecondary; font { family: Theme.uiFont; pixelSize: Theme.fontXs } } }
                            Rectangle { width: parent.width; height: 4; radius: 2; color: Theme.surfaceSunken
                                Rectangle { width: parent.width * modelData.percent / 100; height: 4; radius: 2
                                            color: modelData.percent > 90 ? Theme.red : modelData.percent > 75 ? Theme.orange : Theme.accent } }
                        }
                    }
                }
            }
        }
    }
    ConfirmDialog { id: trashDlg; title: "Move to Trash"; confirmText: "Move to Trash"
                    onAccepted: root.notifyResult(Files.trash(root.selected.path), "Moved to Trash") }
    Popup {
        id: nameDlg
        property string mode: "mkdir"
        modal: true; anchors.centerIn: Overlay.overlay; padding: Theme.sp(5)
        background: Rectangle { color: Theme.surfaceRaised; radius: Theme.radiusMd; border.color: Theme.border }
        onOpened: { nameInput.text = mode === "rename" && root.selected ? root.selected.name : ""; nameInput.forceActiveFocus() }
        contentItem: ColumnLayout {
            spacing: Theme.sp(3)
            Text { text: nameDlg.mode === "mkdir" ? "New folder name" : "Rename to"; color: Theme.textPrimary; font { family: Theme.uiFont; pixelSize: Theme.fontLg } }
            OTextField { id: nameInput; Layout.preferredWidth: Theme.sp(100); onAccepted: okBtn.clicked() }
            RowLayout { Layout.alignment: Qt.AlignRight
                NeonButton { text: "Cancel"; variant: "ghost"; onClicked: nameDlg.close() }
                NeonButton { id: okBtn; text: "OK"; enabled: nameInput.text.length > 0
                    onClicked: { nameDlg.close()
                        if (nameDlg.mode === "mkdir") root.notifyResult(Files.mkdir(root.path, nameInput.text), "Folder created")
                        else root.notifyResult(Files.rename(root.selected.path, nameInput.text), "Renamed") } } }
        }
    }
}

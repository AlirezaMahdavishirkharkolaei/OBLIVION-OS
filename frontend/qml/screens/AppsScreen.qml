import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"

// Application launcher built from installed .desktop entries.
Item {
    id: root
    signal navigate(string screen)
    property string query: ""
    property string category: "All"
    readonly property var all: Apps.apps || []
    readonly property var categories: ["All", "Favorites"].concat(Array.from(new Set(all.map(a => a.category))).sort())
    readonly property var filtered: all.filter(a => (category === "All" || (category === "Favorites" ? a.favorite : a.category === category))
                                                && (query === "" || (a.name + " " + a.comment).toLowerCase().indexOf(query.toLowerCase()) >= 0))
    function launch(a) { var e = Apps.launch(a.id); App.postNotification(e ? "warning" : "ok", a.name, e || "Launched") }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.sp(3)
        ScreenHeader {
            Layout.fillWidth: true
            icon: "apps"; title: "Applications"; subtitle: root.all.length + " installed applications detected"
            NeonButton { icon: "refresh"; variant: "ghost"; tooltip: "Rescan"; onClicked: Apps.refresh() }
        }
        RowLayout {
            Layout.fillWidth: true
            OTextField { Layout.fillWidth: true; icon: "search"; placeholderText: "Search applications"; onTextChanged: root.query = text }
        }
        Flow { Layout.fillWidth: true; spacing: Theme.sp(1)
            Repeater { model: root.categories; NeonButton { compact: true; variant: "ghost"; text: modelData; checked: root.category === modelData; onClicked: root.category = modelData } } }
        GlassPanel {
            Layout.fillWidth: true; Layout.fillHeight: false; Layout.preferredHeight: Theme.sp(22)
            visible: (Apps.recent || []).length > 0
            title: "Recently used"; icon: "history"
            Row { anchors.fill: parent; spacing: Theme.sp(2)
                Repeater { model: Apps.recent; NeonButton { text: modelData.name; icon: "apps"; variant: "ghost"; onClicked: root.launch(modelData) } } }
        }
        GlassPanel {
            Layout.fillWidth: true; Layout.fillHeight: true
            title: root.category; icon: "apps"
            GridView {
                id: grid
                anchors.fill: parent; clip: true
                cellWidth: Math.max(Theme.sp(60), width / Math.floor(width / Theme.sp(60))); cellHeight: Theme.sp(20)
                model: root.filtered
                delegate: Item {
                    width: grid.cellWidth; height: grid.cellHeight
                    Rectangle {
                        anchors.fill: parent; anchors.margins: Theme.sp(1); radius: Theme.radiusSm
                        color: am.containsMouse ? Theme.hover : Theme.surfaceSunken; border.color: am.containsMouse ? Theme.borderStrong : Theme.border
                        RowLayout {
                            anchors.fill: parent; anchors.margins: Theme.sp(3); spacing: Theme.sp(3)
                            Image { Layout.preferredWidth: Theme.iconLg; Layout.preferredHeight: Theme.iconLg; sourceSize: Qt.size(64, 64)
                                    source: modelData.icon ? "image://appicon/" + encodeURIComponent(modelData.icon) : ""
                                    fillMode: Image.PreserveAspectFit
                                    OIcon { anchors.fill: parent; name: "apps"; visible: parent.status !== Image.Ready } }
                            Column { Layout.fillWidth: true
                                Text { text: modelData.name; color: Theme.textPrimary; width: parent.width; elide: Text.ElideRight; font { family: Theme.uiFont; pixelSize: Theme.fontMd; weight: Font.DemiBold } }
                                Text { text: modelData.comment || modelData.category; color: Theme.textSecondary; width: parent.width; elide: Text.ElideRight; font { family: Theme.uiFont; pixelSize: Theme.fontXs } } }
                            Item { Layout.preferredWidth: Theme.iconMd; Layout.preferredHeight: Theme.iconMd
                                   OIcon { anchors.fill: parent; name: "star"; opacity: modelData.favorite ? 1 : 0.25 }
                                   MouseArea { anchors.fill: parent; onClicked: Apps.toggleFavorite(modelData.id) } }
                        }
                        MouseArea { id: am; anchors.fill: parent; anchors.rightMargin: Theme.sp(10); hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.launch(modelData) }
                    }
                }
                Text { anchors.centerIn: parent; visible: root.filtered.length === 0; color: Theme.textMuted; font.family: Theme.uiFont
                       text: root.all.length === 0 ? "No .desktop applications found on this system" : "No matching applications" }
            }
        }
    }
}

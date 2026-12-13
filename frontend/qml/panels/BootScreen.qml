import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"

// Startup sequence. Each step is a REAL check run by App.runBootChecks().
Rectangle {
    id: root
    color: Theme.obsidian
    signal finished()
    property bool done: false
    property int completed: 0
    ListModel { id: steps }
    function start() { steps.clear(); completed = 0; done = false; App.runBootChecks() }
    Connections {
        target: App
        function onBootStep(i, name, state, detail) {
            if (i >= steps.count) steps.append({ name: name, state: state, detail: detail })
            else steps.set(i, { name: name, state: state, detail: detail })
            if (state !== "running") root.completed = i + 1
        }
        function onBootFinished() { root.done = true; exitTimer.start() }
    }
    Timer { id: exitTimer; interval: Theme.reducedMotion ? 300 : 900; onTriggered: root.finished() }

    Image { anchors.fill: parent; source: App.assetsUrl + "/assets/backgrounds/particles.png"; opacity: 0.35; fillMode: Image.PreserveAspectCrop }
    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(parent.width * 0.6, Theme.sp(160))
        spacing: Theme.sp(5)
        Item {
            Layout.alignment: Qt.AlignHCenter
            Layout.preferredWidth: Theme.sp(56); Layout.preferredHeight: Theme.sp(56)
            HolographicRing { anchors.centerIn: parent; radius: Theme.sp(27); thickness: 2; segments: 3; gap: 30; duration: 7000 }
            HolographicRing { anchors.centerIn: parent; radius: Theme.sp(24); thickness: 1; dashed: true; duration: 15000; clockwise: false; opacityLevel: 0.5 }
            Image { anchors.centerIn: parent; width: Theme.sp(40); height: width; source: App.assetsUrl + "/branding/logos/oblivion-mark.svg"; sourceSize: Qt.size(320, 320) }
        }
        Text {
            Layout.alignment: Qt.AlignHCenter
            text: "OBLIVION <font color='" + Theme.accent + "'>OS</font>"
            textFormat: Text.StyledText
            color: Theme.textPrimary
            font { family: Theme.displayFont; pixelSize: Theme.fontXxl; weight: Font.Bold; letterSpacing: 4 }
        }
        Text {
            Layout.alignment: Qt.AlignHCenter
            text: "ANALYZE • PROTECT • PREVAIL"
            color: Theme.iceBlue
            font { family: Theme.uiFont; pixelSize: Theme.fontMd; weight: Font.DemiBold; letterSpacing: 6 }
        }
        Rectangle {
            Layout.fillWidth: true; Layout.preferredHeight: 6; radius: 3
            color: Theme.surfaceSunken; border.color: Theme.border
            Rectangle {
                width: parent.width * Math.max(0.04, root.completed / Math.max(5, steps.count)); height: parent.height; radius: 3
                color: Theme.accent
                Behavior on width { NumberAnimation { duration: Theme.durMed; easing.type: Easing.OutCubic } }
            }
        }
        Column {
            Layout.fillWidth: true
            spacing: Theme.sp(2)
            Repeater {
                model: steps
                RowLayout {
                    width: parent.width
                    spacing: Theme.sp(3)
                    Item {
                        Layout.preferredWidth: Theme.iconSm; Layout.preferredHeight: Theme.iconSm
                        LoadingSpinner { anchors.fill: parent; size: Theme.iconSm; visible: model.state === "running" }
                        Rectangle { anchors.centerIn: parent; visible: model.state !== "running"; width: 8; height: 8; radius: 4; color: Theme.stateColor(model.state) }
                    }
                    Text { text: model.name; color: Theme.textPrimary; Layout.preferredWidth: Theme.sp(50)
                           font { family: Theme.uiFont; pixelSize: Theme.fontMd; weight: Font.DemiBold } }
                    Text { text: model.state === "running" ? "…" : model.detail; color: Theme.textSecondary; Layout.fillWidth: true; elide: Text.ElideRight
                           font { family: Theme.monoFont; pixelSize: Theme.fontXs + 1 } }
                }
            }
        }
        Text {
            Layout.alignment: Qt.AlignHCenter
            text: root.done ? "Command center ready" : "Initializing cyber environment…"
            color: Theme.textMuted; font { family: Theme.uiFont; pixelSize: Theme.fontSm; letterSpacing: 1 }
        }
    }
    MouseArea { anchors.fill: parent; onDoubleClicked: if (root.done) root.finished() }
    Keys.onEscapePressed: if (root.done) root.finished()
}

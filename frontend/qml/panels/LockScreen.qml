import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"

// Lock / login screen. Authentication is real (PAM via App.authenticate);
// the desktop is only revealed after App.authResult(true).
Rectangle {
    id: root
    color: Theme.obsidian
    signal unlocked()
    signal powerRequested()
    property string message: ""
    property bool busy: false
    property date now: new Date()
    Timer { interval: 1000; running: root.visible; repeat: true; onTriggered: root.now = new Date() }
    function reset() { pw.text = ""; message = ""; busy = false; pw.forceActiveFocus() }
    onVisibleChanged: if (visible) reset()

    Image {
        anchors.fill: parent; fillMode: Image.PreserveAspectCrop
        source: App.assetsUrl + "/assets/backgrounds/login-background-" + (root.width > 2000 ? "2560x1440" : "1920x1080") + ".jpg"
        asynchronous: true
    }
    Connections {
        target: App
        function onAuthResult(ok, msg) {
            root.busy = false
            pw.text = ""
            if (ok) root.unlocked()
            else { root.message = msg || "Authentication failed"; shake.start(); pw.forceActiveFocus() }
        }
    }
    Column {
        anchors { top: parent.top; topMargin: parent.height * 0.08; horizontalCenter: parent.horizontalCenter }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: Qt.formatTime(root.now, "hh:mm"); color: Theme.textPrimary
               font { family: Theme.displayFont; pixelSize: Theme.fontHero * 1.4; weight: Font.Bold } }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: Qt.formatDate(root.now, "dddd, d MMMM yyyy"); color: Theme.textSecondary
               font { family: Theme.uiFont; pixelSize: Theme.fontLg } }
    }
    GlassPanel {
        id: card
        width: Theme.sp(110); height: col.implicitHeight + Theme.sp(14)
        anchors.centerIn: parent
        anchors.verticalCenterOffset: parent.height * 0.06
        SequentialAnimation {
            id: shake
            NumberAnimation { target: card; property: "anchors.horizontalCenterOffset"; to: -12; duration: Theme.reducedMotion ? 0 : 50 }
            NumberAnimation { target: card; property: "anchors.horizontalCenterOffset"; to: 12; duration: Theme.reducedMotion ? 0 : 80 }
            NumberAnimation { target: card; property: "anchors.horizontalCenterOffset"; to: 0; duration: Theme.reducedMotion ? 0 : 50 }
        }
        ColumnLayout {
            id: col
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: Theme.sp(4) }
            spacing: Theme.sp(4)
            Image { Layout.alignment: Qt.AlignHCenter; source: App.assetsUrl + "/branding/logos/oblivion-mark.svg"
                    Layout.preferredWidth: Theme.sp(20); Layout.preferredHeight: Theme.sp(20); sourceSize: Qt.size(200, 200) }
            Text { Layout.alignment: Qt.AlignHCenter; text: "Welcome to OBLIVION OS"; color: Theme.textPrimary
                   font { family: Theme.displayFont; pixelSize: Theme.fontLg; weight: Font.Bold; letterSpacing: 1 } }
            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.sp(2)
                OIcon { name: "user"; size: Theme.iconMd }
                Text { text: App.userName; color: Theme.textSecondary; Layout.fillWidth: true; font { family: Theme.uiFont; pixelSize: Theme.fontMd; weight: Font.DemiBold } }
                Badge { text: App.pamAvailable ? "PAM" : "PAM UNAVAILABLE"; level: App.pamAvailable ? "ok" : "critical" }
            }
            RowLayout {
                Layout.fillWidth: true
                OTextField {
                    id: pw
                    Layout.fillWidth: true
                    icon: "lock"
                    echoMode: TextInput.Password
                    placeholderText: "Enter password"
                    enabled: !root.busy && App.pamAvailable
                    error: root.message !== ""
                    Accessible.name: "Password"
                    onAccepted: go.clicked()
                    Component.onCompleted: forceActiveFocus()
                }
                NeonButton {
                    id: go
                    icon: "chevron-right"; busy: root.busy
                    enabled: pw.text.length > 0 && App.pamAvailable
                    tooltip: "Unlock"
                    onClicked: { root.busy = true; root.message = ""; App.authenticate(pw.text); pw.text = "" }
                }
            }
            Text { Layout.fillWidth: true; text: root.message; visible: text !== ""; color: Theme.red; wrapMode: Text.Wrap
                   font { family: Theme.uiFont; pixelSize: Theme.fontSm } }
        }
    }
    Row {
        anchors { right: parent.right; bottom: parent.bottom; margins: Theme.sp(6) }
        spacing: Theme.sp(3)
        StatusIndicator { level: Network.status.connected ? "ok" : "warning"; label: "Network"; value: Network.status.connected ? "Connected" : "Offline" }
        StatusIndicator { level: (Monitor.snapshot.health || 0) >= 80 ? "ok" : "warning"; label: "System"; value: Monitor.snapshot.health === null ? "N/A" : (Monitor.snapshot.health + "%") }
        NeonButton { icon: "power"; variant: "ghost"; tooltip: "Power options"; onClicked: root.powerRequested() }
    }
}

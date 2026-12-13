// OBLIVION OS greeter theme for SDDM (Qt 6). Authentication is performed by
// SDDM through PAM via sddm.login(); this file never sees stored credentials.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    width: 1920; height: 1080
    color: "#05090D"
    readonly property color cyan: "#00D9FF"
    readonly property color ice: "#73E8FF"
    readonly property color soft: "#EAF7FC"
    readonly property color muted: "#8FB3C4"
    property string errorText: ""
    property bool busy: false
    property int sessionIdx: sessionModel && sessionModel.lastIndex !== undefined ? sessionModel.lastIndex : 0

    FontLoader { id: display; source: "fonts/Orbitron.ttf" }
    FontLoader { id: ui; source: "fonts/Rajdhani-SemiBold.ttf" }

    Connections {
        target: sddm
        function onLoginFailed() { root.busy = false; root.errorText = "Login failed. Check your username and password."; pw.text = ""; pw.forceActiveFocus() }
        function onLoginSucceeded() { root.busy = false }
    }
    function doLogin() {
        if (!user.text.length) return
        root.busy = true; root.errorText = ""
        sddm.login(user.text, pw.text, root.sessionIdx)
    }

    Image { anchors.fill: parent; source: config.background || "background.jpg"; fillMode: Image.PreserveAspectCrop; asynchronous: false }
    property date now: new Date()
    Timer { interval: 1000; running: true; repeat: true; onTriggered: root.now = new Date() }
    Column {
        anchors { top: parent.top; topMargin: parent.height * 0.08; horizontalCenter: parent.horizontalCenter }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: Qt.formatTime(root.now, "hh:mm"); color: root.soft; font { family: display.name; pixelSize: 96; bold: true } }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: Qt.formatDate(root.now, "dddd, d MMMM yyyy"); color: root.muted; font { family: ui.name; pixelSize: 22 } }
    }
    Rectangle {
        id: card
        width: 460; height: col.implicitHeight + 56
        anchors.centerIn: parent; anchors.verticalCenterOffset: parent.height * 0.06
        color: Qt.rgba(0.043, 0.071, 0.098, 0.82); radius: 8
        border.color: Qt.rgba(0, 0.85, 1, 0.3)
        ColumnLayout {
            id: col
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 28 }
            spacing: 14
            Image { Layout.alignment: Qt.AlignHCenter; source: "logo.png"; Layout.preferredWidth: 96; Layout.preferredHeight: 96 }
            Text { Layout.alignment: Qt.AlignHCenter; text: "OBLIVION <font color='#00D9FF'>OS</font>"; textFormat: Text.StyledText; color: root.soft
                   font { family: display.name; pixelSize: 26; bold: true; letterSpacing: 3 } }
            Text { Layout.alignment: Qt.AlignHCenter; text: "ANALYZE • PROTECT • PREVAIL"; color: root.ice; font { family: ui.name; pixelSize: 13; letterSpacing: 5 } }
            Field { id: user; Layout.fillWidth: true; placeholderText: "Username"; text: userModel && userModel.lastUser ? userModel.lastUser : ""
                    KeyNavigation.tab: pw; onAccepted: pw.forceActiveFocus() }
            Field { id: pw; Layout.fillWidth: true; placeholderText: "Password"; echoMode: TextInput.Password; onAccepted: root.doLogin()
                    Component.onCompleted: if (user.text.length) forceActiveFocus(); else user.forceActiveFocus() }
            Rectangle {
                Layout.fillWidth: true; Layout.preferredHeight: 44; radius: 4
                color: loginMouse.containsMouse ? Qt.rgba(0, 0.85, 1, 0.25) : Qt.rgba(0, 0.85, 1, 0.12)
                border.color: root.cyan
                Text { anchors.centerIn: parent; text: root.busy ? "Authenticating…" : "Log in"; color: root.soft; font { family: ui.name; pixelSize: 18 } }
                MouseArea { id: loginMouse; anchors.fill: parent; hoverEnabled: true; onClicked: root.doLogin() }
            }
            Text { Layout.fillWidth: true; text: root.errorText; visible: text !== ""; color: "#FF394F"; wrapMode: Text.Wrap; font { family: ui.name; pixelSize: 15 } }
            RowLayout {
                Layout.fillWidth: true
                Text { text: "Session"; color: root.muted; font { family: ui.name; pixelSize: 14 } }
                ComboBox {
                    id: session
                    Layout.fillWidth: true
                    model: sessionModel; textRole: "name"; currentIndex: root.sessionIdx
                    onActivated: (i) => root.sessionIdx = i
                    implicitHeight: 36
                    font { family: ui.name; pixelSize: 15 }
                    contentItem: Text { leftPadding: 10; text: session.displayText; color: root.soft; font: session.font; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
                    background: Rectangle { radius: 4; color: Qt.rgba(0.01, 0.03, 0.05, 0.85); border.color: session.activeFocus ? root.cyan : Qt.rgba(0, 0.85, 1, 0.28) }
                }
            }
        }
    }
    Row {
        anchors { right: parent.right; bottom: parent.bottom; margins: 28 }
        spacing: 12
        PowerButton { label: "Suspend"; visible: sddm.canSuspend; onClicked: sddm.suspend() }
        PowerButton { label: "Restart"; visible: sddm.canReboot; onClicked: sddm.reboot() }
        PowerButton { label: "Shut down"; visible: sddm.canPowerOff; onClicked: sddm.powerOff() }
    }
    Text { anchors { left: parent.left; bottom: parent.bottom; margins: 28 } text: sddm.hostName; color: root.muted; font { family: ui.name; pixelSize: 16 } }

    component Field: TextField {
        color: root.soft; placeholderTextColor: "#56788A"; font { family: ui.name; pixelSize: 18 }
        implicitHeight: 44; leftPadding: 14
        background: Rectangle { radius: 4; color: Qt.rgba(0.01, 0.03, 0.05, 0.85); border.color: parent.activeFocus ? root.cyan : Qt.rgba(0, 0.85, 1, 0.28) }
    }
    component PowerButton: Rectangle {
        property string label
        signal clicked()
        width: t.implicitWidth + 28; height: 38; radius: 4
        color: m.containsMouse ? Qt.rgba(0, 0.85, 1, 0.18) : Qt.rgba(0.043, 0.071, 0.098, 0.7)
        border.color: Qt.rgba(0, 0.85, 1, 0.35)
        Text { id: t; anchors.centerIn: parent; text: parent.label; color: root.soft; font { family: ui.name; pixelSize: 15 } }
        MouseArea { id: m; anchors.fill: parent; hoverEnabled: true; onClicked: parent.clicked() }
    }
}

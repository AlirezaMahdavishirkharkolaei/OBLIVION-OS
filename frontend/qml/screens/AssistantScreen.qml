import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"
import "../components"
import "../widgets"

// AI assistant chat. Read-only answers run automatically; anything that would
// change the system becomes a proposal that needs explicit confirmation.
Item {
    id: root
    signal navigate(string screen)
    ListModel { id: chat }
    property var pendingAction: null
    property string mode: "idle"
    Component.onCompleted: chat.append({ role: "assistant", text: "Hello. I'm the NYXOR assistant (" + AI.providerName + " mode). Ask about system health, network, security posture, commands, or the documentation.", category: "information", meta: "" })
    function send(t) {
        if (!t.trim().length || AI.busy) return
        chat.append({ role: "user", text: t, category: "", meta: "" })
        AI.ask(t)
    }
    property string partial: ""
    property real micLevel: 0
    Connections {
        target: AI
        function onFinalTranscript(t) { root.partial = ""; chat.append({ role: "user", text: t, category: "", meta: "voice" }) }
        function onPartialTranscript(t) { root.partial = t }
        function onVoiceLevel(l) { root.micLevel = l }
        function onVoiceError(m) { root.partial = ""; App.postNotification("warning", "Voice", m) }
        function onReply(r) {
            chat.append({ role: "assistant", text: r.text, category: r.category, meta: (r.source || "offline") + (r.tool ? " · " + r.tool : "") })
            root.mode = r.text.indexOf("unavailable") >= 0 || r.text.indexOf("error") === 0 ? "error" : "idle"
            if (r.action) {
                if (r.action.type === "navigate") { root.pendingAction = r.action; navDlg.open() }
                else if (r.action.type === "confirm_command") { root.pendingAction = r.action
                    cmdDlg.command = r.action.command
                    cmdDlg.level = r.action.destructive || r.action.risk === "privileged" ? "critical" : "warning"
                    cmdDlg.open() }
            }
        }
    }
    readonly property var suggestions: ["Analyze this system", "Show security status", "Recommend defensive actions", "Show network information",
                                        "Which security tools are installed?", "Explain ss", "How do I build the ISO?", "Enable the firewall"]

    RowLayout {
        anchors.fill: parent
        spacing: Theme.sp(3)
        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: Theme.sp(3)
            ScreenHeader {
                Layout.fillWidth: true
                icon: "ai"; title: "AI Assistant"; subtitle: "Provider: " + AI.providerName + " · never executes privileged commands · confirmation required for changes"
                NeonButton { icon: "trash"; variant: "ghost"; tooltip: "Clear conversation"; onClicked: { chat.clear(); AI.clearHistory() } }
            }
            GlassPanel {
                Layout.fillWidth: true; Layout.fillHeight: true
                brackets: false
                ListView {
                    id: list
                    anchors.fill: parent
                    clip: true; spacing: Theme.sp(3)
                    model: chat
                    onCountChanged: Qt.callLater(positionViewAtEnd)
                    ScrollBar.vertical: ScrollBar {}
                    delegate: Item {
                        width: list.width
                        height: bubble.height
                        Rectangle {
                            id: bubble
                            readonly property bool mine: model.role === "user"
                            anchors.right: mine ? parent.right : undefined
                            width: Math.min(list.width * 0.8, msg.implicitWidth + Theme.sp(8))
                            height: msg.implicitHeight + metaText.implicitHeight + Theme.sp(6)
                            radius: Theme.radiusMd
                            color: mine ? Theme.selected : Theme.surfaceRaised
                            border.color: mine ? Theme.borderStrong : Theme.border
                            TextEdit {
                                id: msg
                                x: Theme.sp(4); y: Theme.sp(3)
                                width: Math.min(list.width * 0.8 - Theme.sp(8), implicitWidth)
                                text: model.text; readOnly: true; selectByMouse: true; wrapMode: TextEdit.Wrap
                                color: Theme.textPrimary; selectionColor: Theme.steelBlue
                                font { family: model.text.indexOf("\n") >= 0 && !bubble.mine ? Theme.monoFont : Theme.uiFont; pixelSize: model.text.indexOf("\n") >= 0 && !bubble.mine ? Theme.fontSm : Theme.fontMd }
                            }
                            Text { id: metaText; anchors { left: msg.left; top: msg.bottom; topMargin: Theme.sp(1) }
                                   text: bubble.mine ? "" : (model.category ? model.category.replace("_", " ") : "") + (model.meta ? " · " + model.meta : "")
                                   color: Theme.textMuted; font { family: Theme.uiFont; pixelSize: Theme.fontXs } }
                            Row {
                                anchors { right: parent.right; top: parent.top; margins: Theme.sp(1) }
                                visible: !bubble.mine && AI.ttsAvailable
                                NeonButton { icon: "speaker"; compact: true; variant: "ghost"; tooltip: "Read aloud (espeak-ng)"; onClicked: AI.speak(model.text) }
                            }
                        }
                    }
                }
            }
            Flow {
                Layout.fillWidth: true; spacing: Theme.sp(2)
                Repeater { model: root.suggestions; NeonButton { compact: true; variant: "ghost"; text: modelData; onClicked: root.send(modelData) } }
            }
            RowLayout {
                Layout.fillWidth: true
                visible: AI.listening || AI.speaking || root.partial !== ""
                spacing: Theme.sp(2)
                StatusIndicator { level: AI.speaking ? "ok" : AI.listening ? "ok" : "info"; dot: 5 }
                VoiceVisualizer { Layout.preferredWidth: Theme.sp(34); Layout.preferredHeight: Theme.sp(7)
                                  active: AI.listening; speaking: AI.speaking; level: root.micLevel }
                Text { Layout.fillWidth: true; elide: Text.ElideRight
                       text: AI.speaking ? (AI.voiceLanguage === "fa" ? "در حال صحبت…" : "Speaking…")
                             : root.partial !== "" ? root.partial
                             : (AI.voiceLanguage === "fa" ? "در حال گوش دادن… صحبت کنید" : "Listening… speak now")
                       color: Theme.textSecondary; font { family: Theme.uiFont; pixelSize: Theme.fontMd } }
                NeonButton { visible: AI.speaking; icon: "stop"; compact: true; variant: "ghost"; text: "Stop speaking"; onClicked: AI.stopSpeaking() }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.sp(2)
                NeonButton { compact: true; variant: AI.voiceLanguage === "en" ? "primary" : "ghost"; text: "EN"; tooltip: "Speak and listen in English"; onClicked: AI.setVoiceLanguage("en") }
                NeonButton { compact: true; variant: AI.voiceLanguage === "fa" ? "primary" : "ghost"; text: "FA"; tooltip: "Speak and listen in Persian (فارسی)"; onClicked: AI.setVoiceLanguage("fa") }
                OSwitch { text: "Voice conversation"; checked: AI.conversation; onToggled: (on) => AI.setConversation(on)
                          description: "Answer aloud, then listen again" }
                Item { Layout.fillWidth: true }
            }
            RowLayout {
                Layout.fillWidth: true
                OTextField { id: input; Layout.fillWidth: true; icon: "ai"; placeholderText: "Type your command or question…"
                             onAccepted: { root.send(text); text = "" } onActiveFocusChanged: root.mode = activeFocus ? "listening" : "idle" }
                NeonButton { icon: AI.listening ? "stop" : "mic"; variant: AI.listening ? "danger" : "primary"; checked: AI.listening
                             enabled: AI.voiceInputAvailable || AI.listening
                             tooltip: AI.listening ? "Stop listening" : AI.voiceInputAvailable ? "Talk to the assistant (offline speech recognition)" : "Voice input not available: " + AI.voiceReason
                             onClicked: AI.toggleListening() }
                NeonButton { icon: "send"; text: "Send"; busy: AI.busy; enabled: input.text.trim().length > 0; onClicked: { root.send(input.text); input.text = "" } }
            }
        }
        GlassPanel {
            Layout.preferredWidth: Theme.sp(80); Layout.fillWidth: false; Layout.fillHeight: true
            visible: !win.compact
            title: "Assistant core"; icon: "ai"
            ColumnLayout {
                anchors.fill: parent; spacing: Theme.sp(3)
                AICore { Layout.fillWidth: true; Layout.preferredHeight: width
                         mode: AI.speaking ? "speaking" : AI.busy ? "processing" : AI.listening ? "listening" : root.mode
                         activity: AI.listening ? (0.3 + root.micLevel) : (Monitor.snapshot.cpu_percent || 0) / 100 }
                SectionLabel { text: "Permission model" }
                Repeater {
                    model: [ ["information", "ok", "Answered directly"], ["read only", "ok", "Reads local state automatically"],
                             ["system change", "warning", "Proposed, needs confirmation"], ["privileged", "critical", "Proposed, inserted into terminal only"],
                             ["security testing", "warning", "Routed to authorized Pentest workspace"] ]
                    RowLayout { Layout.fillWidth: true
                        StatusIndicator { level: modelData[1]; dot: 4 }
                        Text { text: modelData[0]; color: Theme.textPrimary; Layout.preferredWidth: Theme.sp(30); font { family: Theme.uiFont; pixelSize: Theme.fontSm; weight: Font.DemiBold } }
                        Text { text: modelData[2]; color: Theme.textSecondary; Layout.fillWidth: true; wrapMode: Text.Wrap; font { family: Theme.uiFont; pixelSize: Theme.fontXs } } }
                }
                Item { Layout.fillHeight: true }
                NeonButton { Layout.fillWidth: true; text: "AI provider settings"; icon: "settings"; variant: "ghost"; onClicked: root.navigate("settings") }
            }
        }
    }
    ConfirmDialog {
        id: cmdDlg
        title: "Confirm proposed command"
        message: "The assistant proposes the command below. It will be inserted into the terminal; review it and press Enter yourself to run it."
        confirmText: "Insert into terminal"
        onAccepted: App.sendToTerminal(root.pendingAction.command)
    }
    ConfirmDialog {
        id: navDlg
        title: "Security testing request"; level: "info"
        message: "Active testing requires target authorization. Open the Penetration Testing workspace" + (root.pendingAction && root.pendingAction.target ? " with target " + root.pendingAction.target : "") + "?"
        confirmText: "Open workspace"
        onAccepted: App.navigate("pentest", { target: root.pendingAction.target })
    }
}

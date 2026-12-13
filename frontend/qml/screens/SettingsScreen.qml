import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"

// Settings: appearance, wallpaper, accessibility, startup, privacy, AI provider, system info.
Item {
    id: root
    signal navigate(string screen)
    property int section: 0
    property var hw: Monitor.hardware()
    readonly property var sections: [ ["Appearance", "palette"], ["Display", "display"], ["Accessibility", "accessibility"], ["Startup", "power"],
                                      ["Privacy", "eye"], ["AI provider", "ai"], ["Shortcuts", "keyboard"], ["System", "info"] ]
    function set(k, v) { if (!App.setCfg(k, v)) App.postNotification("warning", "Settings", "Could not save " + k) }
    function launchOrWarn(id, label) { if (!Apps.available(id)) { App.postNotification("info", label, id + " is not installed on this system"); return } Apps.launch(id) }

    RowLayout {
        anchors.fill: parent
        spacing: Theme.sp(3)
        GlassPanel {
            Layout.preferredWidth: Theme.sp(60); Layout.fillWidth: false; Layout.fillHeight: true
            padding: Theme.sp(2)
            Column {
                anchors.fill: parent; spacing: Theme.sp(1)
                Repeater { model: root.sections
                    NavigationItem { width: parent.width; compact: true; icon: modelData[1]; title: modelData[0]; active: root.section === index; onClicked: root.section = index } }
            }
        }
        GlassPanel {
            Layout.fillWidth: true; Layout.fillHeight: true
            title: root.sections[root.section][0]; icon: root.sections[root.section][1]
            Flickable {
                anchors.fill: parent; clip: true
                contentHeight: pages.children[root.section] ? pages.children[root.section].implicitHeight : 0
                Item {
                    id: pages
                    width: parent.width
                    // 0 Appearance
                    ColumnLayout {
                        width: parent.width; visible: root.section === 0; spacing: Theme.sp(3)
                        SectionLabel { text: "Theme" }
                        Row { spacing: Theme.sp(2)
                            Repeater { model: [["oblivion-dark", "Oblivion Dark"], ["oblivion-midnight", "Oblivion Midnight"], ["high-contrast", "High Contrast"]]
                                NeonButton { text: modelData[1]; variant: "ghost"; checked: Theme.name === modelData[0]; onClicked: root.set("appearance.theme", modelData[0]) } } }
                        SectionLabel { text: "Wallpaper" }
                        Flow { Layout.fillWidth: true; spacing: Theme.sp(2)
                            Repeater { model: ["earth-horizon", "cyber-grid", "digital-city", "neural-network", "deep-space"]
                                Rectangle { width: Theme.sp(48); height: width * 9 / 16 + Theme.sp(6); radius: Theme.radiusSm; color: "transparent"
                                    border.color: App.cfg("appearance.wallpaper") === modelData ? Theme.accent : Theme.border; border.width: 2
                                    Image { anchors { fill: parent; margins: 3; bottomMargin: Theme.sp(6) } source: App.assetsUrl + "/branding/wallpapers/thumbs/" + modelData + ".jpg"; fillMode: Image.PreserveAspectCrop }
                                    Text { anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; bottomMargin: 4 } text: modelData; color: Theme.textSecondary; font { family: Theme.uiFont; pixelSize: Theme.fontXs } }
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.set("appearance.wallpaper", modelData) } } } }
                        SectionLabel { text: "Glow intensity" }
                        OSlider { Layout.preferredWidth: Theme.sp(100); from: 0; to: 1; value: Theme.glow; onMoved: root.set("appearance.glow_intensity", Math.round(value * 100) / 100) }
                        SectionLabel { text: "Panel opacity" }
                        OSlider { Layout.preferredWidth: Theme.sp(100); from: 0.5; to: 1; value: Theme.panelOpacity; onMoved: root.set("appearance.panel_opacity", Math.round(value * 100) / 100) }
                        NeonButton { text: "Reset all settings to defaults"; variant: "danger"; icon: "refresh"; onClicked: resetDlg.open() }
                    }
                    // 1 Display
                    ColumnLayout {
                        width: parent.width; visible: root.section === 1; spacing: Theme.sp(3)
                        SectionLabel { text: "Interface scale" }
                        OSlider { Layout.preferredWidth: Theme.sp(100); from: 0.8; to: 1.5; stepSize: 0.05; value: App.cfg("appearance.ui_scale"); onMoved: root.set("appearance.ui_scale", Math.round(value * 100) / 100) }
                        BodyText { muted: true; Layout.fillWidth: true; text: "Current window " + win.width + "×" + win.height + " · layout " + (win.compact ? "compact (≤1500 px)" : "standard") + ". Supported: 1366×768, 1920×1080, 2560×1440 and above." }
                        SectionLabel { text: "System display, network and audio" }
                        Row { spacing: Theme.sp(2)
                            NeonButton { text: "Display (KScreen)"; icon: "display"; variant: "ghost"; onClicked: root.launchOrWarn("kcm_kscreen", "Display settings") }
                            NeonButton { text: "Network"; icon: "network"; variant: "ghost"; onClicked: root.launchOrWarn("kcm_networkmanagement", "Network settings") }
                            NeonButton { text: "Audio"; icon: "speaker"; variant: "ghost"; onClicked: root.launchOrWarn("kcm_pulseaudio", "Audio settings") }
                            NeonButton { text: "KDE System Settings"; icon: "settings"; variant: "ghost"; onClicked: root.launchOrWarn("systemsettings", "System Settings") } }
                    }
                    // 2 Accessibility
                    ColumnLayout {
                        width: parent.width; visible: root.section === 2; spacing: Theme.sp(3)
                        OSwitch { Layout.fillWidth: true; text: "Reduced motion"; description: "Stops ring rotation, particles, pulses and transitions."
                                  checked: Theme.reducedMotion; onToggled: (c) => root.set("accessibility.reduced_motion", c) }
                        OSwitch { Layout.fillWidth: true; text: "High contrast"; description: "Opaque panels, stronger borders and brighter secondary text."
                                  checked: App.cfg("accessibility.high_contrast"); onToggled: (c) => root.set("accessibility.high_contrast", c) }
                        SectionLabel { text: "Text size" }
                        OSlider { Layout.preferredWidth: Theme.sp(100); from: 0.85; to: 1.5; stepSize: 0.05; value: Theme.fontScale; onMoved: root.set("accessibility.font_scale", Math.round(value * 100) / 100) }
                    }
                    // 3 Startup
                    ColumnLayout {
                        width: parent.width; visible: root.section === 3; spacing: Theme.sp(3)
                        OSwitch { Layout.fillWidth: true; text: "Show boot sequence"; description: "Runs and displays the real startup checks."
                                  checked: App.cfg("startup.show_boot_sequence"); onToggled: (c) => root.set("startup.show_boot_sequence", c) }
                        OSwitch { Layout.fillWidth: true; text: "Require unlock on start"; description: "Show the PAM lock screen before the desktop."
                                  checked: App.cfg("startup.require_unlock"); onToggled: (c) => root.set("startup.require_unlock", c) }
                        OSwitch { Layout.fillWidth: true; text: "Start fullscreen"; checked: App.cfg("startup.fullscreen"); onToggled: (c) => root.set("startup.fullscreen", c) }
                        SectionLabel { text: "Data source" }
                        Row { spacing: Theme.sp(2)
                            NeonButton { text: "Live system"; variant: "ghost"; checked: App.cfg("mode.data_source") === "live"; onClicked: root.set("mode.data_source", "live") }
                            NeonButton { text: "Simulation (development)"; variant: "ghost"; checked: App.cfg("mode.data_source") === "simulation"; onClicked: root.set("mode.data_source", "simulation") } }
                        BodyText { muted: true; Layout.fillWidth: true; text: "Data source changes apply at next start. Currently: " + (App.simulation ? "SIMULATION" : "live") + "." }
                    }
                    // 4 Privacy
                    ColumnLayout {
                        width: parent.width; visible: root.section === 4; spacing: Theme.sp(3)
                        OSwitch { Layout.fillWidth: true; text: "Save AI conversation history"; description: "Stored locally in ~/.local/share/oblivion-os/oblivion.db (mode 600)."
                                  checked: App.cfg("privacy.save_ai_history"); onToggled: (c) => root.set("privacy.save_ai_history", c) }
                        NeonButton { text: "Delete AI history"; icon: "trash"; variant: "danger"; onClicked: { AI.clearHistory(); App.postNotification("ok", "Privacy", "AI history deleted") } }
                        BodyText { muted: true; Layout.fillWidth: true; text: "OBLIVION OS sends no telemetry. Network AI providers are only contacted when you disable offline-only mode." }
                    }
                    // 5 AI provider
                    ColumnLayout {
                        width: parent.width; visible: root.section === 5; spacing: Theme.sp(3)
                        OSwitch { Layout.fillWidth: true; text: "Offline only"; description: "Never contact a network AI provider. The built-in engine answers from local data."
                                  checked: App.cfg("ai.offline_only"); onToggled: (c) => { root.set("ai.offline_only", c); AI.providerChanged() } }
                        SectionLabel { text: "Provider" }
                        Row { spacing: Theme.sp(2)
                            Repeater { model: [["offline", "Built-in offline"], ["openai_compatible", "OpenAI-compatible / Ollama"], ["anthropic", "Anthropic"]]
                                NeonButton { text: modelData[1]; variant: "ghost"; checked: App.cfg("ai.provider") === modelData[0]
                                             onClicked: { root.set("ai.provider", modelData[0]); AI.providerChanged() } } } }
                        GridLayout {
                            columns: 2; columnSpacing: Theme.sp(3); rowSpacing: Theme.sp(2); Layout.fillWidth: true
                            visible: App.cfg("ai.provider") !== "offline"
                            property string p: App.cfg("ai.provider")
                            SectionLabel { text: "Base URL" }
                            OTextField { Layout.fillWidth: true; text: App.cfg("ai." + parent.p + ".base_url") || ""; onEditingFinished: root.set("ai." + parent.p + ".base_url", text) }
                            SectionLabel { text: "Model" }
                            OTextField { Layout.fillWidth: true; text: App.cfg("ai." + parent.p + ".model") || ""; onEditingFinished: root.set("ai." + parent.p + ".model", text) }
                            SectionLabel { text: "API key env var" }
                            OTextField { id: envName; Layout.fillWidth: true; text: App.cfg("ai." + parent.p + ".api_key_env") || ""; onEditingFinished: root.set("ai." + parent.p + ".api_key_env", text) }
                            SectionLabel { text: "API key" }
                            RowLayout { Layout.fillWidth: true
                                OTextField { id: keyField; Layout.fillWidth: true; echoMode: TextInput.Password
                                             placeholderText: AI.hasApiKey(envName.text) ? "•••• stored / set in environment" : "Paste key (saved to ~/.config/oblivion-os/secrets, mode 600)" }
                                NeonButton { text: "Save key"; enabled: keyField.text.length > 0
                                             onClicked: { var ok = AI.saveApiKey(envName.text, keyField.text); keyField.text = ""; App.postNotification(ok ? "ok" : "warning", "API key", ok ? "Saved outside the config file" : "Could not save") } } }
                        }
                        BodyText { muted: true; Layout.fillWidth: true; text: "Keys are never written to config.yaml or logs. Provider failures fall back to the offline engine automatically." }
                    }
                    // 6 Shortcuts
                    ColumnLayout {
                        width: parent.width; visible: root.section === 6; spacing: Theme.sp(2)
                        Repeater { model: [["Ctrl+1 … Ctrl+0", "Open screens 1–10 from the navigation list"], ["Ctrl+`", "Show / hide bottom terminal"], ["Ctrl+Shift+T", "New terminal tab"],
                                           ["Ctrl+Shift+W", "Close terminal tab"], ["Ctrl+Shift+C / V", "Copy / paste in terminal"], ["Shift+PgUp / PgDn", "Scroll terminal history"],
                                           ["Ctrl+PgUp / PgDn", "Previous / next terminal tab"], ["Ctrl+Alt+L", "Lock screen"], ["F11", "Toggle fullscreen"], ["Tab / Enter / Space", "Keyboard navigation of controls"]]
                            KeyValue { Layout.fillWidth: true; label: modelData[1]; value: modelData[0]; mono: true } }
                    }
                    // 7 System
                    ColumnLayout {
                        width: parent.width; visible: root.section === 7; spacing: Theme.sp(1)
                        Image { source: App.assetsUrl + "/branding/logos/oblivion-logo.svg"; Layout.preferredWidth: Theme.sp(110); Layout.preferredHeight: Theme.sp(30); fillMode: Image.PreserveAspectFit; sourceSize.width: 900 }
                        KeyValue { Layout.fillWidth: true; label: "OBLIVION OS version"; value: App.version }
                        KeyValue { Layout.fillWidth: true; label: "Mode"; value: App.simulation ? "SIMULATION" : "Live" }
                        KeyValue { Layout.fillWidth: true; label: "Host"; value: root.hw.hostname || "" }
                        KeyValue { Layout.fillWidth: true; label: "Operating system"; value: root.hw.os || "" }
                        KeyValue { Layout.fillWidth: true; label: "Kernel"; value: root.hw.kernel || "" }
                        KeyValue { Layout.fillWidth: true; label: "Desktop session"; value: App.desktopSession }
                        KeyValue { Layout.fillWidth: true; label: "CPU"; value: root.hw.cpu_model || "" }
                        KeyValue { Layout.fillWidth: true; label: "Live medium"; value: root.hw.live_session ? "yes" : "no" }
                        KeyValue { Layout.fillWidth: true; label: "PAM authentication"; value: App.pamAvailable ? "available" : "unavailable" }
                    }
                }
            }
        }
    }
    ConfirmDialog { id: resetDlg; title: "Reset settings"; message: "Restore every OBLIVION OS setting to its default value?"; confirmText: "Reset"; onAccepted: App.resetConfig() }
}

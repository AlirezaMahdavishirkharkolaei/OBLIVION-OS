import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window
import "themes"
import "components"
import "panels"
import "widgets"
import "screens"

ApplicationWindow {
    id: win
    title: "NYXOR"
    width: LaunchOptions.width
    height: LaunchOptions.height
    minimumWidth: 1280
    minimumHeight: 720
    color: Theme.obsidian
    visible: true
    visibility: LaunchOptions.windowed ? Window.Windowed : Window.FullScreen

    property string currentScreen: LaunchOptions.screen || "desktop"
    property string phase: LaunchOptions.boot ? "boot" : (LaunchOptions.lock ? "lock" : "desktop")
    readonly property bool compact: width < Theme.bpCompact || height < 860
    property var terminalTarget: bottomTerminal
    property bool terminalExpanded: false
    property bool terminalMinimized: currentScreen !== "desktop"

    // ---------------------------------------------------------------- config
    function syncTheme() {
        Theme.name = App.cfg("appearance.theme") || "nyxor-dark"
        Theme.glow = App.cfg("appearance.glow_intensity")
        Theme.panelOpacity = App.cfg("appearance.panel_opacity")
        Theme.reducedMotion = App.cfg("accessibility.reduced_motion")
        Theme.fontScale = App.cfg("accessibility.font_scale")
        var s = App.cfg("appearance.ui_scale")
        Theme.scale = (win.width < 1500 ? 0.85 : win.width > 2200 ? 1.25 : 1.0) * s
        if (App.cfg("accessibility.high_contrast")) Theme.name = "high-contrast"
    }
    Component.onCompleted: { syncTheme(); if (phase === "boot") boot.start() }
    onWidthChanged: syncTheme()
    Connections { target: App; function onConfigChanged() { win.syncTheme() } }

    // ------------------------------------------------------------ navigation
    readonly property var screenFiles: ({
        desktop: "screens/DesktopHome.qml", terminal: "screens/TerminalScreen.qml", files: "screens/FilesScreen.qml",
        network: "screens/NetworkScreen.qml", security: "screens/SecurityScreen.qml", pentest: "screens/PentestScreen.qml", analysis: "screens/AnalysisScreen.qml",
        forensics: "screens/ForensicsScreen.qml", monitor: "screens/MonitorScreen.qml", assistant: "screens/AssistantScreen.qml",
        apps: "screens/AppsScreen.qml", settings: "screens/SettingsScreen.qml"
    })
    property var pendingParams: ({})
    function navigate(name, params) {
        if (!screenFiles[name]) return
        pendingParams = params || ({})
        if (name !== currentScreen) { terminalMinimized = (name !== "desktop" && name !== "terminal"); terminalExpanded = false }
        currentScreen = name
        var item = screens.itemFor(name)
        if (item && item.applyParams) item.applyParams(pendingParams)
    }
    // used by the screenshot tool and tests
    function showScreen(name) {
        if (name === "__boot") { phase = "boot"; boot.start(); return }
        if (name === "__lock") { phase = "lock"; return }
        phase = "desktop"
        navigate(name)
    }
    Connections {
        target: App
        function onNavigateRequested(screen, params) { win.navigate(screen, params) }
        function onInsertTerminalCommand(cmd) {
            win.terminalMinimized = false
            if (win.terminalTarget) win.terminalTarget.insertCommand(cmd)
        }
        function onNotify(sev, title, body) { notifications.push(sev, title, body) }
    }
    Connections { target: Pentest; function onOpenInTerminal(cmd) { App.sendToTerminal(cmd) } }

    Shortcut { sequence: "F11"; onActivated: win.visibility = (win.visibility === Window.FullScreen ? Window.Windowed : Window.FullScreen) }
    Shortcut { sequence: "Ctrl+Alt+L"; onActivated: win.phase = "lock" }
    Shortcut { sequence: "Ctrl+Shift+A"; onActivated: win.navigate("analysis") }
    Shortcut { sequence: "Ctrl+`"; onActivated: { win.terminalMinimized = !win.terminalMinimized; if (!win.terminalMinimized) bottomTerminal.focusTerminal() } }
    Repeater {
        model: ["terminal", "files", "network", "security", "pentest", "forensics", "monitor", "assistant", "apps", "settings"]
        Item { Shortcut { sequence: "Ctrl+" + ((index + 1) % 10); onActivated: win.navigate(modelData) } }
    }

    // -------------------------------------------------------------- backdrop
    Image {
        id: wallpaper
        anchors.fill: parent
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        source: App.assetsUrl + "/branding/wallpapers/" + (App.cfg("appearance.wallpaper") || "earth-horizon")
                + (win.width > 2000 ? "-2560x1440.jpg" : "-1920x1080.jpg")
        Connections { target: App; function onConfigChanged() {
            wallpaper.source = App.assetsUrl + "/branding/wallpapers/" + App.cfg("appearance.wallpaper") + (win.width > 2000 ? "-2560x1440.jpg" : "-1920x1080.jpg") } }
        Behavior on source { enabled: false }
    }
    Image { anchors.fill: parent; fillMode: Image.Tile; source: App.assetsUrl + "/assets/backgrounds/tech-grid-tile.png"; opacity: 0.5 }
    Rectangle { anchors.fill: parent; color: Theme.obsidian; opacity: win.currentScreen === "desktop" ? 0.15 : 0.55
                Behavior on opacity { NumberAnimation { duration: Theme.durMed } } }

    // --------------------------------------------------------------- desktop
    Item {
        id: desktop
        anchors.fill: parent
        visible: win.phase === "desktop"
        opacity: visible ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.durSlow } }

        TopBar {
            id: topBar
            anchors { left: parent.left; right: parent.right; top: parent.top }
            compact: win.compact
            onSettingsRequested: win.navigate("settings")
            onFullscreenToggled: win.visibility = (win.visibility === Window.FullScreen ? Window.Windowed : Window.FullScreen)
            onPowerRequested: powerMenu.open()
            onLockRequested: win.phase = "lock"
            onStatusClicked: (s) => win.navigate(s)
        }
        RowLayout {
            anchors { left: parent.left; right: parent.right; top: topBar.bottom; bottom: parent.bottom; margins: Theme.sp(3) }
            spacing: Theme.sp(3)
            NavPanel {
                Layout.fillHeight: true
                Layout.preferredWidth: win.compact ? Theme.sp(62) : Theme.sp(72); Layout.fillWidth: false
                current: win.currentScreen
                compact: win.compact
                badges: ({ security: (Security.checks || []).filter(c => c.state === "warning" || c.state === "critical").length })
                onNavigate: (s) => win.navigate(s)
            }
            SplitView {
                id: centerSplit
                Layout.fillWidth: true
                Layout.fillHeight: true
                orientation: Qt.Vertical
                handle: Rectangle {
                    implicitHeight: Theme.sp(2)
                    color: SplitHandle.pressed ? Theme.accent : SplitHandle.hovered ? Theme.borderStrong : "transparent"
                    Rectangle { anchors.centerIn: parent; width: Theme.sp(12); height: 2; radius: 1; color: Theme.border }
                }
                Item {
                    id: screenArea
                    SplitView.fillHeight: true
                    SplitView.minimumHeight: Theme.sp(60)
                    visible: !win.terminalExpanded
                    Repeater {
                        id: screens
                        model: Object.keys(win.screenFiles)
                        function itemFor(name) {
                            for (var i = 0; i < count; i++) { var l = itemAt(i); if (l && l.name === name) return l.item }
                            return null
                        }
                        Loader {
                            required property string modelData
                            readonly property string name: modelData
                            readonly property bool current: win.currentScreen === name
                            anchors.fill: parent
                            active: current || item !== null      // lazily created, then kept alive
                            visible: opacity > 0
                            opacity: current ? 1 : 0
                            property real shift: current ? 0 : Theme.sp(4)
                            transform: Translate { y: shift }
                            Behavior on opacity { NumberAnimation { duration: Theme.durMed; easing.type: Easing.OutCubic } }
                            Behavior on shift { NumberAnimation { duration: Theme.durMed; easing.type: Easing.OutCubic } }
                            source: win.screenFiles[name]
                            asynchronous: false
                            onLoaded: { if (item.navigate) item.navigate.connect(win.navigate); if (item.applyParams) item.applyParams(win.pendingParams) }
                        }
                    }
                }
                GlassPanel {
                    id: termPanel
                    SplitView.preferredHeight: win.terminalMinimized ? Theme.sp(13) : (win.terminalExpanded ? centerSplit.height : centerSplit.height * (win.compact ? 0.30 : 0.32))
                    SplitView.minimumHeight: Theme.sp(13)
                    visible: win.currentScreen !== "terminal"
                    padding: Theme.sp(2)
                    brackets: false
                    TerminalWorkspace {
                        id: bottomTerminal
                        anchors.fill: parent
                        showWindowControls: true
                        expanded: win.terminalExpanded
                        onExpandRequested: { win.terminalExpanded = !win.terminalExpanded; win.terminalMinimized = false }
                        onMinimizeRequested: { win.terminalMinimized = !win.terminalMinimized; win.terminalExpanded = false }
                        onActivated: win.terminalTarget = bottomTerminal
                    }
                }
            }
            MonitorPanel {
                Layout.fillHeight: true
                Layout.preferredWidth: win.compact ? Theme.sp(64) : Theme.sp(76); Layout.fillWidth: false
                compact: win.compact
                onOpenMonitor: win.navigate("monitor")
            }
        }
    }

    // --------------------------------------------------------------- overlays
    NotificationLayer {
        id: notifications
        anchors { right: parent.right; top: parent.top; topMargin: Theme.sp(18); rightMargin: Theme.sp(4) }
        z: 50
    }
    LockScreen {
        id: lock
        anchors.fill: parent
        visible: win.phase === "lock"
        z: 80
        onUnlocked: win.phase = "desktop"
        onPowerRequested: powerMenu.open()
    }
    BootScreen {
        id: boot
        anchors.fill: parent
        visible: win.phase === "boot"
        z: 90
        onFinished: win.phase = LaunchOptions.lock ? "lock" : "desktop"
    }

    PowerMenu { id: powerMenu }
}

pragma Singleton
import QtQuick

// OBLIVION OS design tokens. Every colour, size and duration used by the UI
// comes from here. main.qml syncs the user-tunable values from the config.
QtObject {
    id: theme

    // ---- user-tunable (synced from config) --------------------------------
    property string name: "oblivion-dark"          // oblivion-dark | oblivion-midnight | high-contrast
    property real glow: 0.6                         // 0..1
    property real scale: 1.0                        // UI scale
    property real fontScale: 1.0
    property real panelOpacity: 0.78
    property bool reducedMotion: false
    readonly property bool highContrast: name === "high-contrast"

    // ---- brand palette ----------------------------------------------------
    readonly property color obsidian:   "#05090D"
    readonly property color graphite:   name === "oblivion-midnight" ? "#08101F" : "#0B1219"
    readonly property color cyan:       highContrast ? "#33E6FF" : "#00D9FF"
    readonly property color iceBlue:    "#73E8FF"
    readonly property color steelBlue:  "#126B91"
    readonly property color softWhite:  "#EAF7FC"
    readonly property color green:      "#00E59B"
    readonly property color orange:     "#FF9B42"
    readonly property color red:        "#FF394F"

    // ---- semantic colours -------------------------------------------------
    readonly property color background:    obsidian
    readonly property color surface:       Qt.rgba(graphite.r, graphite.g, graphite.b, highContrast ? 0.97 : panelOpacity)
    readonly property color surfaceRaised:  Qt.lighter(graphite, 1.45)
    readonly property color surfaceSunken: Qt.rgba(0.01, 0.03, 0.05, 0.85)
    readonly property color border:        Qt.rgba(cyan.r, cyan.g, cyan.b, highContrast ? 0.85 : 0.28)
    readonly property color borderStrong:  Qt.rgba(cyan.r, cyan.g, cyan.b, highContrast ? 1.0 : 0.6)
    readonly property color textPrimary:   softWhite
    readonly property color textSecondary: highContrast ? "#D6EEF7" : "#8FB3C4"
    readonly property color textMuted:     highContrast ? "#B5D3DF" : "#56788A"
    readonly property color accent:        cyan
    readonly property color accentSoft:    Qt.rgba(cyan.r, cyan.g, cyan.b, 0.14)
    readonly property color hover:         Qt.rgba(cyan.r, cyan.g, cyan.b, 0.08)
    readonly property color selected:      Qt.rgba(cyan.r, cyan.g, cyan.b, 0.18)
    readonly property color disabled:      "#2C3E4A"
    readonly property color simulation:    "#C38BFF"

    function stateColor(s) {
        switch (s) {
        case "ok": case "online": case "healthy": return green
        case "warning": case "medium": return orange
        case "critical": case "error": case "high": return red
        case "info": return cyan
        default: return textMuted
        }
    }
    function glowColor(c, strength) {
        return Qt.rgba(c.r, c.g, c.b, (strength === undefined ? 0.5 : strength) * glow)
    }

    // ---- typography -------------------------------------------------------
    readonly property string displayFont: "Orbitron"
    readonly property string uiFont: "Rajdhani"
    readonly property string monoFont: "JetBrains Mono"
    function fs(px) { return Math.round(px * scale * fontScale) }
    readonly property int fontXs: fs(11)
    readonly property int fontSm: fs(13)
    readonly property int fontMd: fs(15)
    readonly property int fontLg: fs(18)
    readonly property int fontXl: fs(24)
    readonly property int fontXxl: fs(34)
    readonly property int fontHero: fs(52)

    // ---- spacing / shape --------------------------------------------------
    function sp(n) { return Math.round(n * 4 * scale) }    // 4px grid
    readonly property int radiusSm: Math.round(3 * scale)
    readonly property int radiusMd: Math.round(6 * scale)
    readonly property int radiusLg: Math.round(10 * scale)
    readonly property int borderWidth: highContrast ? 2 : 1
    readonly property int iconSm: Math.round(16 * scale)
    readonly property int iconMd: Math.round(22 * scale)
    readonly property int iconLg: Math.round(32 * scale)
    readonly property int iconXl: Math.round(48 * scale)

    // ---- motion -----------------------------------------------------------
    readonly property int durFast: reducedMotion ? 0 : 120
    readonly property int durMed: reducedMotion ? 0 : 240
    readonly property int durSlow: reducedMotion ? 0 : 480
    readonly property int easing: Easing.OutCubic

    // ---- breakpoints ------------------------------------------------------
    readonly property int bpCompact: 1500      // 1366x768 class
    readonly property int bpWide: 2200         // 2560x1440 class
}

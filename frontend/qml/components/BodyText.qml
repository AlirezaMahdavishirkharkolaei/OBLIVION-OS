import QtQuick
import "../themes"

Text {
    property bool mono: false
    property bool muted: false
    color: muted ? Theme.textSecondary : Theme.textPrimary
    wrapMode: Text.Wrap
    font { family: mono ? Theme.monoFont : Theme.uiFont; pixelSize: mono ? Theme.fontSm : Theme.fontMd }
}

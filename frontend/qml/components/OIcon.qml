import QtQuick
import "../themes"

// SVG glyph from branding/icons. Colour is baked (Electric Cyan); "tint"
// switches to a colourised copy via opacity/state colours when needed.
Image {
    id: root
    property string name: "info"
    property int size: Theme.iconMd
    property bool dim: false
    width: size; height: size
    sourceSize: Qt.size(size * 2, size * 2)
    source: name !== "" ? App.assetsUrl + "/branding/icons/" + name + ".svg" : ""
    fillMode: Image.PreserveAspectFit
    smooth: true
    opacity: !enabled ? 0.35 : (dim ? 0.55 : 1.0)
}

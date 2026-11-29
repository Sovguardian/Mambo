pragma Singleton
import QtQuick

QtObject {
    readonly property color bg0: "#08080a"
    readonly property color bg1: "#0e0e11"
    readonly property color bg2: "#141418"
    readonly property color bg3: "#1b1b21"
    readonly property color bg4: "#24242c"
    readonly property color line: "#2a2a33"
    readonly property color lineHi: "#3b3b48"
    readonly property color text: "#f1f1f5"
    readonly property color text2: "#a3a3b0"
    readonly property color text3: "#6a6a78"
    readonly property color accent: S.get("ui.accent", "#ff3b4e")
    readonly property color accentDim: Qt.rgba(accent.r, accent.g, accent.b, 0.14)
    readonly property color accentMid: Qt.rgba(accent.r, accent.g, accent.b, 0.38)
    readonly property color link: "#5ab0ff"
    readonly property color good: "#35e08a"
    readonly property color warn: "#ffb02e"
    readonly property color bad: "#ff5360"
    readonly property bool anim: S.get("ui.animations", true)
    readonly property string font: uiFont
    readonly property int fs: 13
    readonly property int cut: 10
    function dur(ms) { return anim ? ms : 0 }
    function hue(name) {
        var h = 0
        for (var i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) % 360
        return Qt.hsla(h / 360, 0.55, 0.42, 1)
    }
}

import QtQuick

// Click, then press a key combination.
Item {
    id: k
    property string value
    signal captured(string v)
    property bool capturing: false
    implicitWidth: 210; implicitHeight: 36
    focus: capturing

    function keyName(key, text) {
        if (key >= Qt.Key_A && key <= Qt.Key_Z) return String.fromCharCode(key).toLowerCase()
        if (key >= Qt.Key_0 && key <= Qt.Key_9) return String.fromCharCode(key)
        if (key >= Qt.Key_F1 && key <= Qt.Key_F24) return "f" + (key - Qt.Key_F1 + 1)
        var map = {}
        map[Qt.Key_Space] = "space"; map[Qt.Key_Tab] = "tab"; map[Qt.Key_Return] = "enter"; map[Qt.Key_Enter] = "enter"
        map[Qt.Key_Up] = "up"; map[Qt.Key_Down] = "down"; map[Qt.Key_Left] = "left"; map[Qt.Key_Right] = "right"
        map[Qt.Key_Home] = "home"; map[Qt.Key_End] = "end"; map[Qt.Key_PageUp] = "page_up"; map[Qt.Key_PageDown] = "page_down"
        map[Qt.Key_Insert] = "insert"
        if (map[key]) return map[key]
        return text && text.length === 1 && text.charCodeAt(0) > 32 ? text.toLowerCase() : ""
    }
    Keys.onPressed: (ev) => {
        if (!capturing) return
        ev.accepted = true
        if (ev.key === Qt.Key_Escape) { capturing = false; return }
        if (ev.key === Qt.Key_Backspace || ev.key === Qt.Key_Delete) { capturing = false; k.captured(""); return }
        if ([Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta, Qt.Key_AltGr].indexOf(ev.key) >= 0) return
        var name = keyName(ev.key, ev.text)
        if (name === "") return
        var mods = []
        if (ev.modifiers & Qt.ControlModifier) mods.push("ctrl")
        if (ev.modifiers & Qt.ShiftModifier) mods.push("shift")
        if (ev.modifiers & Qt.AltModifier) mods.push("alt")
        if (ev.modifiers & Qt.MetaModifier) mods.push("cmd")
        capturing = false
        k.captured(mods.concat([name]).join("+"))
    }
    Rectangle {
        anchors.fill: parent; radius: 3; color: Theme.bg3
        border.color: k.capturing ? Theme.accent : Theme.line
    }
    Text {
        anchors.centerIn: parent
        text: k.capturing ? L.t("keys.press") : (k.value !== "" ? k.value.toUpperCase() : L.t("keys.none"))
        color: k.capturing ? Theme.accent : (k.value !== "" ? Theme.text : Theme.text3)
        font.family: "Consolas"; font.pixelSize: 13; font.weight: Font.Bold
    }
    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { k.capturing = true; k.forceActiveFocus() } }
    onActiveFocusChanged: if (!activeFocus) capturing = false
}

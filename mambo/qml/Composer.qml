import QtQuick
import QtQuick.Layouts

Item {
    id: c
    implicitHeight: col.implicitHeight + 24
    property var suggestions: []

    function insert(name) {
        var t = field.text, pos = field.input.cursorPosition
        var m = /:([A-Za-z0-9_+\-]*)$/.exec(t.substring(0, pos))
        var start = m ? pos - m[0].length : pos
        var ins = ":" + name + ": "
        field.text = t.substring(0, start) + ins + t.substring(pos)
        field.input.cursorPosition = start + ins.length
        field.input.forceActiveFocus()
        suggestions = []
    }
    function send() { if (field.text.trim() !== "") { app.sendMessage(field.text); field.text = ""; suggestions = [] } }
    function updateSuggestions() {
        var m = /:([A-Za-z0-9_+\-]{2,})$/.exec(field.text.substring(0, field.input.cursorPosition))
        suggestions = m ? app.emojiSearch(m[1]).slice(0, 12) : []
    }

    Rectangle { anchors { left: parent.left; right: parent.right; top: parent.top } height: 1; color: Theme.line }
    ColumnLayout {
        id: col
        anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; leftMargin: 20; rightMargin: 20 }
        spacing: 8

        Rectangle {   // private message target
            visible: app.chatTargetSession >= 0
            Layout.fillWidth: true; height: 32; radius: 3; color: Theme.accentDim
            RowLayout {
                anchors { fill: parent; leftMargin: 10; rightMargin: 4 }
                Icon { name: "lock"; size: 16; color: Theme.accent }
                Text { Layout.fillWidth: true; text: L.t1("chat.pm_to", app.chatTarget); color: Theme.text; font.family: Theme.font; font.pixelSize: 12 }
                IconBtn { width: 26; height: 26; size: 16; name: "close"; onClicked: app.setChatTarget(-1, "") }
            }
        }
        Item {    // emoji suggestions
            visible: c.suggestions.length > 0
            Layout.fillWidth: true; height: 42
            ListView {
                anchors.fill: parent; orientation: ListView.Horizontal; spacing: 4; clip: true; model: c.suggestions
                delegate: Item {
                    width: row.implicitWidth + 16; height: 42
                    Rectangle { anchors.fill: parent; radius: 3; color: ma.containsMouse || index === 0 ? Theme.bg4 : Theme.bg3 }
                    Row { id: row; anchors.centerIn: parent; spacing: 6
                        AnimatedImage { height: 26; width: implicitHeight > 0 ? Math.min(52, 26 * implicitWidth / implicitHeight) : 26
                                        source: modelData.path; fillMode: Image.PreserveAspectFit; paused: true; anchors.verticalCenter: parent.verticalCenter }
                        Text { text: ":" + modelData.name + ":"; color: Theme.text2; font.family: Theme.font; font.pixelSize: 12; anchors.verticalCenter: parent.verticalCenter } }
                    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onClicked: c.insert(modelData.name) }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true; spacing: 8
            IconBtn { id: emojiBtn; name: "sentiment_satisfied"; tip: L.t("chat.emoji"); active: picker.visible
                      onClicked: picker.visible = !picker.visible }
            Field {
                id: field; Layout.fillWidth: true; icon: app.encryptOn ? "lock" : ""
                placeholder: app.encryptOn ? L.t1("crypto.type_enc", app.sendKeyName) : (app.chatTargetSession >= 0 ? L.t1("chat.pm_to", app.chatTarget) : L.t("chat.placeholder"))
                onAccepted: c.send(); onEdited: c.updateSuggestions()
                input.Keys.onTabPressed: (ev) => { if (c.suggestions.length) c.insert(c.suggestions[0].name); else ev.accepted = false }
            }
            Btn { icon: "send"; kind: "primary"; implicitWidth: 44; onClicked: c.send() }
        }
    }
    EmojiPicker {
        id: picker; visible: false
        anchors { left: parent.left; leftMargin: 20; bottom: parent.top; bottomMargin: 6 }
        z: 50
        onPicked: (name) => { c.insert(name) }
    }
}

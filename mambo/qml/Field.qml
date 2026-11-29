import QtQuick

Item {
    id: f
    property alias text: ti.text
    property alias input: ti
    property string placeholder
    property bool password: false
    property bool mono: false
    property string icon
    signal accepted
    signal edited
    implicitHeight: 38
    implicitWidth: 200
    Rectangle {
        anchors.fill: parent; radius: 3; color: Theme.bg3
        border.color: ti.activeFocus ? Theme.accent : Theme.line; border.width: 1
        Behavior on border.color { ColorAnimation { duration: Theme.dur(120) } }
    }
    Icon { id: ic; visible: f.icon !== ""; name: f.icon; size: 18; x: 10; anchors.verticalCenter: parent.verticalCenter; color: Theme.text3 }
    TextInput {
        id: ti
        anchors { left: ic.visible ? ic.right : parent.left; right: parent.right; verticalCenter: parent.verticalCenter
                  leftMargin: ic.visible ? 8 : 12; rightMargin: 12 }
        color: Theme.text
        selectionColor: Theme.accent
        selectedTextColor: "white"
        font.family: f.mono ? "Consolas" : Theme.font
        font.pixelSize: 13
        echoMode: f.password ? TextInput.Password : TextInput.Normal
        selectByMouse: true
        clip: true
        onAccepted: f.accepted()
        onTextEdited: f.edited()
        Text {
            visible: !ti.text && !ti.activeFocus
            text: f.placeholder
            color: Theme.text3
            font: ti.font
        }
    }
}

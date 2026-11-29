import QtQuick

Item {
    id: c
    property bool checked: false
    property string text
    signal toggled(bool value)
    implicitHeight: 28
    implicitWidth: sw.width + (c.text ? lbl.implicitWidth + 12 : 0)
    opacity: enabled ? 1 : 0.4

    Rectangle {
        id: sw
        width: 38; height: 20; radius: 3
        anchors.verticalCenter: parent.verticalCenter
        color: c.checked ? Theme.accent : Theme.bg4
        border.color: c.checked ? Theme.accent : Theme.lineHi
        Behavior on color { ColorAnimation { duration: Theme.dur(140) } }
        Rectangle {
            width: 14; height: 14; radius: 2; y: 3
            x: c.checked ? parent.width - width - 3 : 3
            color: "white"
            Behavior on x { NumberAnimation { duration: Theme.dur(140); easing.type: Easing.OutCubic } }
        }
    }
    Text {
        id: lbl
        visible: c.text !== ""
        anchors { left: sw.right; leftMargin: 12; verticalCenter: parent.verticalCenter }
        text: c.text; color: Theme.text; font.family: Theme.font; font.pixelSize: 13
    }
    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: c.toggled(!c.checked) }
}

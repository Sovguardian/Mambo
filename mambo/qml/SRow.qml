import QtQuick
import QtQuick.Layouts

// Settings row: label (+hint) on the left, control on the right.
Item {
    id: r
    property string label
    property string hint
    default property alias ctl: slot.data
    Layout.fillWidth: true
    implicitHeight: Math.max(48, txt.implicitHeight + 16)
    Column {
        id: txt
        anchors { left: parent.left; right: slot.left; rightMargin: 20; verticalCenter: parent.verticalCenter } spacing: 2
        Text { width: parent.width; text: r.label; color: Theme.text; wrapMode: Text.Wrap; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.Medium }
        Text { visible: r.hint !== ""; width: parent.width; text: r.hint; color: Theme.text3; wrapMode: Text.Wrap; font.family: Theme.font; font.pixelSize: 11 }
    }
    Item { id: slot; anchors { right: parent.right; verticalCenter: parent.verticalCenter } width: childrenRect.width; height: childrenRect.height }
    Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 1; color: Theme.line; opacity: 0.6 }
}

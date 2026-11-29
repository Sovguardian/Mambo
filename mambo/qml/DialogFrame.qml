import QtQuick

// Base card for in-window dialogs.
Item {
    id: f
    property string title
    property int dialogWidth: 520
    property int dialogHeight: 0
    property bool closable: true
    default property alias content: body.data
    signal done(var result)

    readonly property int maxH: (Ui.window ? Ui.window.height : 800) - 48
    width: Math.min(dialogWidth, (Ui.window ? Ui.window.width : 900) - 48)
    height: Math.min(maxH, dialogHeight > 0 ? dialogHeight : head.height + body.implicitHeight + 28)
    opacity: 0
    scale: 0.96
    Component.onCompleted: { opacity = 1; scale = 1 }
    Behavior on opacity { NumberAnimation { duration: Theme.dur(160) } }
    Behavior on scale { NumberAnimation { duration: Theme.dur(180); easing.type: Easing.OutCubic } }

    Cut { anchors.fill: parent; fill: Theme.bg2; stroke: Theme.lineHi; cut: 16 }
    Rectangle { x: 1; y: 1; width: 64; height: 2; color: Theme.accent }
    MouseArea { anchors.fill: parent }      // swallow clicks so the dim layer does not close us

    Item {
        id: head
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: 58
        Text {
            anchors { left: parent.left; leftMargin: 22; verticalCenter: parent.verticalCenter }
            text: f.title; color: Theme.text; font.family: Theme.font; font.pixelSize: 15
            font.weight: Font.Bold; font.letterSpacing: 1.2; font.capitalization: Font.AllUppercase
        }
        IconBtn {
            visible: f.closable
            anchors { right: parent.right; rightMargin: 18; verticalCenter: parent.verticalCenter }
            name: "close"; onClicked: f.done(null)
        }
        Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 1; color: Theme.line }
    }
    Item {
        id: body
        anchors { left: parent.left; right: parent.right; top: head.bottom; bottom: parent.bottom
                  leftMargin: 22; rightMargin: 22; topMargin: 18; bottomMargin: 18 }
        implicitHeight: childrenRect.height
    }
}

import QtQuick

Item {
    id: b
    property string name
    property string tip
    property bool active: false
    property color tint: Theme.text2
    property int size: 20
    property alias hovered: ma.containsMouse
    signal clicked
    implicitWidth: 36; implicitHeight: 36
    opacity: enabled ? 1 : 0.35

    Rectangle {
        anchors.fill: parent; radius: 3
        color: b.active ? Theme.accentDim : Qt.rgba(1, 1, 1, ma.containsMouse ? 0.07 : 0)
        Behavior on color { ColorAnimation { duration: Theme.dur(120) } }
    }
    Icon { anchors.centerIn: parent; name: b.name; size: b.size; color: b.active ? Theme.accent : b.tint }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
    Tip { visible: ma.containsMouse && b.tip !== ""; text: b.tip }
}

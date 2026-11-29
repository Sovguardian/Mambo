import QtQuick

Item {
    id: a
    property string name: "?"
    property int size: 32
    property bool talking: false
    width: size; height: size

    Rectangle {
        id: ring
        anchors.centerIn: parent
        width: a.size + 8; height: width; radius: width / 2
        color: "transparent"; border.color: Theme.good; border.width: 2
        visible: a.talking
        opacity: 0.9
        SequentialAnimation on scale {
            running: a.talking && Theme.anim; loops: Animation.Infinite
            NumberAnimation { from: 0.92; to: 1.08; duration: 520; easing.type: Easing.InOutSine }
            NumberAnimation { from: 1.08; to: 0.92; duration: 520; easing.type: Easing.InOutSine }
        }
    }
    Rectangle {
        anchors.fill: parent; radius: width / 2
        color: Theme.hue(a.name)
        border.color: a.talking ? Theme.good : Qt.rgba(1, 1, 1, 0.12); border.width: a.talking ? 2 : 1
        Text {
            anchors.centerIn: parent
            text: (a.name.charAt(0) || "?").toUpperCase()
            color: "white"; font.family: Theme.font; font.weight: Font.Bold; font.pixelSize: a.size * 0.45
        }
    }
}

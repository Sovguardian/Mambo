import QtQuick

Item {
    id: b
    property string text
    property string icon
    property string kind: "secondary"      // primary | secondary | ghost | danger
    property alias hovered: ma.containsMouse
    signal clicked
    implicitHeight: 38
    implicitWidth: row.implicitWidth + 30
    opacity: enabled ? 1 : 0.4

    Cut {
        anchors.fill: parent
        cut: 8
        fill: b.kind === "primary" ? Theme.accent : b.kind === "danger" ? Qt.rgba(1, 0.33, 0.38, 0.16)
            : b.kind === "ghost" ? "transparent" : Theme.bg4
        stroke: b.kind === "secondary" ? Theme.lineHi : b.kind === "danger" ? Theme.bad : "transparent"
    }
    Cut {
        anchors.fill: parent
        cut: 8
        fill: Qt.rgba(1, 1, 1, ma.pressed ? 0.14 : 0.07)
        visible: ma.containsMouse
        opacity: ma.containsMouse ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.dur(120) } }
    }
    Row {
        id: row
        anchors.centerIn: parent
        spacing: 8
        Icon { visible: b.icon !== ""; name: b.icon; size: 18; anchors.verticalCenter: parent.verticalCenter
               color: b.kind === "primary" ? "white" : b.kind === "danger" ? Theme.bad : Theme.text }
        Text {
            visible: b.text !== ""
            text: b.text
            anchors.verticalCenter: parent.verticalCenter
            color: b.kind === "primary" ? "white" : b.kind === "danger" ? Theme.bad : Theme.text
            font.family: Theme.font; font.pixelSize: 13; font.weight: Font.DemiBold
        }
    }
    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: b.clicked()
    }
}

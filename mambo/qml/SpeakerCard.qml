import QtQuick

Item {
    id: c
    property var u            // {session, name, me, talking, muted, deaf, srvMuted, volume, localMuted}
    property bool compact: false
    width: compact ? 112 : 156; height: compact ? 96 : 138
    opacity: u.talking || u.me ? 1 : 0.8
    Behavior on opacity { NumberAnimation { duration: Theme.dur(160) } }

    Cut {
        anchors.fill: parent; cut: 12
        fill: u.talking ? Qt.rgba(0.2, 0.88, 0.54, 0.09) : (u.me ? Theme.accentDim : Theme.bg2)
        stroke: u.talking ? Theme.good : (u.me ? Theme.accentMid : Theme.line)
        strokeWidth: u.talking ? 2 : 1
        Behavior on fill { ColorAnimation { duration: Theme.dur(140) } }
    }
    Rectangle { visible: u.me; x: 1; y: 1; width: 40; height: 2; color: Theme.accent }

    Avatar { id: av; anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: compact ? 12 : 20 }
             size: compact ? 40 : 58; name: u.name; talking: u.talking }
    Text {
        anchors { horizontalCenter: parent.horizontalCenter; top: av.bottom; topMargin: compact ? 8 : 12 }
        width: parent.width - 16; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
        text: u.name; color: u.talking ? Theme.good : Theme.text; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.DemiBold
    }
    Row {
        anchors { left: parent.left; bottom: parent.bottom; margins: 8 } spacing: 2
        Icon { visible: u.srvMuted; name: "block"; size: 15; color: Theme.warn }
        Icon { visible: u.muted && !u.deaf; name: "mic_off"; size: 15; color: Theme.bad }
        Icon { visible: u.deaf; name: "headset_off"; size: 15; color: Theme.bad }
        Icon { visible: u.localMuted; name: "volume_off"; size: 15; color: Theme.text3 }
        Icon { visible: u.crypto === "ok"; name: "lock"; size: 15; color: Theme.good }
        Icon { visible: u.crypto === "locked"; name: "lock"; size: 15; color: Theme.bad }
        Icon { visible: u.crypto === "plain" && app.encryptOn; name: "lock_open"; size: 15; color: Theme.text3 }
    }
    Text {
        visible: u.crypto === "locked"; anchors { left: parent.left; leftMargin: 10; top: parent.top; topMargin: 8 }
        text: L.t("crypto.no_key"); color: Theme.bad; font.family: Theme.font; font.pixelSize: 10; font.weight: Font.DemiBold
    }
    Rectangle {   // "you" tag
        visible: u.me; anchors { right: parent.right; rightMargin: 16; top: parent.top; topMargin: 8 }
        width: you.implicitWidth + 10; height: 16; radius: 2; color: Theme.accent
        Text { id: you; anchors.centerIn: parent; text: L.t("common.you"); color: "white"; font.family: Theme.font; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1 }
    }
    Row {   // equalizer while talking
        visible: u.talking; anchors { right: parent.right; bottom: parent.bottom; margins: 10 } spacing: 2; height: 14
        Repeater {
            model: 4
            delegate: Rectangle {
                width: 3; anchors.bottom: parent.bottom; color: Theme.good; radius: 1; height: 5
                SequentialAnimation on height {
                    running: u.talking && Theme.anim; loops: Animation.Infinite
                    NumberAnimation { to: 6 + (index * 5 % 9); duration: 200 + index * 70 }
                    NumberAnimation { to: 14 - (index * 3 % 8); duration: 260 + index * 50 }
                }
            }
        }
    }
    MouseArea {
        anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; cursorShape: u.me ? Qt.ArrowCursor : Qt.PointingHandCursor
        onClicked: (m) => { var p = mapToItem(null, m.x, m.y); Actions.userMenu(u, p.x, p.y) }
    }
}

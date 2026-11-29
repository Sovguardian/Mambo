import QtQuick
import QtQuick.Controls.Basic

Item {
    id: chat
    Rectangle { anchors.fill: parent; color: Theme.bg1 }

    ListView {
        id: lv
        anchors { left: parent.left; right: parent.right; top: parent.top; bottom: composer.top }
        clip: true
        model: app.chatModel
        delegate: MessageDelegate {}
        topMargin: 8; bottomMargin: 8
        boundsBehavior: Flickable.StopAtBounds
        property bool follow: true
        onMovingChanged: if (!moving) follow = atYEnd
        onCountChanged: if (follow) snap.restart()
        onContentHeightChanged: if (follow) snap.restart()
        Timer { id: snap; interval: 30; onTriggered: lv.positionViewAtEnd() }
        ScrollBar.vertical: ScrollBar {
            id: sb; width: 8; policy: ScrollBar.AsNeeded
            contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Theme.lineHi; opacity: sb.active ? 1 : 0.5 }
            background: Item {}
        }
        Text {
            visible: lv.count === 0; anchors.centerIn: parent
            text: L.t("chat.empty"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 13
        }
    }
    Btn {
        visible: !lv.follow && lv.count > 0
        anchors { horizontalCenter: lv.horizontalCenter; bottom: composer.top; bottomMargin: 12 }
        kind: "primary"; icon: "arrow_downward"; text: L.t("chat.latest")
        onClicked: { lv.follow = true; lv.positionViewAtEnd() }
    }
    Composer { id: composer; anchors { left: parent.left; right: parent.right; bottom: parent.bottom } }
}

import QtQuick

Item {
    id: d
    property url source
    property string link
    signal done(var r)
    width: Ui.window.width - 80; height: Ui.window.height - 80
    AnimatedImage {
        anchors.centerIn: parent
        source: d.source; fillMode: Image.PreserveAspectFit; asynchronous: true
        readonly property real k: implicitWidth > 0 ? Math.min(1, d.width / implicitWidth, d.height / implicitHeight) : 1
        width: implicitWidth * k; height: implicitHeight * k
        paused: !Window.active || !Theme.anim
    }
    Row {
        anchors { right: parent.right; top: parent.top } spacing: 4
        IconBtn { visible: d.link !== ""; name: "open_in_new"; onClicked: app.openUrl(d.link) }
        IconBtn { visible: d.link !== ""; name: "content_copy"; onClicked: app.copyText(d.link) }
        IconBtn { name: "close"; onClicked: d.done(null) }
    }
    MouseArea { anchors.fill: parent; z: -1; onClicked: d.done(null) }
}

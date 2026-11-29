import QtQuick
import QtQuick.Layouts

// Popup grid of all emoji from the active packs (priority already applied).
Item {
    id: p
    signal picked(string name)
    signal closed
    width: 380; height: 340
    property var list: []
    function refresh() { list = app.emojiSearch(search.text) }
    Component.onCompleted: { refresh(); search.input.forceActiveFocus() }
    Connections { target: app; function onEmojiRevChanged() { p.refresh() } }

    Cut { anchors.fill: parent; fill: Theme.bg3; stroke: Theme.lineHi; cut: 12; cutTR: true }
    ColumnLayout {
        anchors { fill: parent; margins: 12 }
        spacing: 10
        Field { id: search; Layout.fillWidth: true; icon: "search"; placeholder: L.t("emoji.search"); onEdited: p.refresh() }
        GridView {
            id: grid
            Layout.fillWidth: true; Layout.fillHeight: true
            cellWidth: 56; cellHeight: 56; clip: true; model: p.list
            delegate: Item {
                width: 56; height: 56
                Rectangle { anchors.fill: parent; anchors.margins: 2; radius: 3; color: ma.containsMouse ? Theme.bg4 : "transparent" }
                AnimatedImage {
                    anchors.centerIn: parent
                    height: 36; width: implicitHeight > 0 ? Math.min(52, 36 * implicitWidth / implicitHeight) : 36
                    source: modelData.path; fillMode: Image.PreserveAspectFit; smooth: true; asynchronous: true
                    paused: !ma.containsMouse
                }
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: p.picked(modelData.name) }
                Tip { visible: ma.containsMouse; text: ":" + modelData.name + ":" }
            }
            Text {
                visible: p.list.length === 0; anchors.centerIn: parent; width: parent.width - 30
                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap
                text: L.t("emoji.none"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 12
            }
        }
    }
}

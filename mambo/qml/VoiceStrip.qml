import QtQuick

// The people in the current channel, as cards. Talking ones light up.
Item {
    id: v
    property bool collapsed: false
    readonly property bool compact: app.speakersModel.count > 8
    readonly property real wanted: flow.implicitHeight + 24
    clip: true

    Rectangle { anchors.fill: parent; color: Theme.bg0 }
    Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 1; color: Theme.line }

    Flickable {
        id: fl
        anchors.fill: parent; anchors.margins: 12
        contentWidth: width; contentHeight: flow.implicitHeight
        boundsBehavior: Flickable.StopAtBounds; clip: true
        Flow {
            id: flow
            width: fl.width; spacing: 10
            Repeater {
                model: app.speakersModel
                delegate: SpeakerCard {
                    u: ({ session: model.session, name: model.name, me: model.me, talking: model.talking, muted: model.muted,
                          deaf: model.deaf, srvMuted: model.srvMuted, volume: model.volume, localMuted: model.localMuted, crypto: model.crypto })
                    compact: v.compact || v.collapsed
                    scale: 1
                }
            }
        }
    }
    Text {
        visible: app.speakersModel.count === 0; anchors.centerIn: parent
        text: L.t("voice.empty"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 13
    }
}

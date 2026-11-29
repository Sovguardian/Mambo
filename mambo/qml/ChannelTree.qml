import QtQuick
import QtQuick.Controls.Basic

ListView {
    id: tree
    model: app.treeModel
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { width: 6; contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Theme.lineHi } background: Item {} }

    delegate: Item {
        id: row
        readonly property bool isChannel: model.kind === "channel"
        width: tree.width
        height: isChannel ? 38 : 34
        z: drag.active ? 20 : 0

        // ----- channel row -----
        DropArea {
            id: drop
            anchors.fill: parent
            enabled: row.isChannel
            onDropped: (d) => { if (d.source && d.source.userSession !== undefined) app.moveUser(d.source.userSession, model.id) }
        }
        Rectangle {
            visible: row.isChannel
            anchors.fill: parent; anchors.leftMargin: 6; anchors.rightMargin: 6; radius: 3
            color: model.current ? Theme.accentDim : (cma.containsMouse ? Theme.bg3 : "transparent")
            border.color: drop.containsDrag ? Theme.accent : "transparent"
            Rectangle { visible: model.current; width: 3; height: parent.height - 10; y: 5; x: 0; color: Theme.accent }
            Row {
                x: 12 + model.depth * 12; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                Icon { name: model.current ? "graphic_eq" : "tag"; size: 18; color: model.current ? Theme.accent : Theme.text3
                       anchors.verticalCenter: parent.verticalCenter }
                Text { text: model.name; color: model.current ? Theme.text : Theme.text2; font.family: Theme.font; font.pixelSize: 13
                       font.weight: model.current ? Font.Bold : Font.Medium; anchors.verticalCenter: parent.verticalCenter
                       elide: Text.ElideRight; width: Math.min(implicitWidth, tree.width - 90 - model.depth * 12) }
            }
            Rectangle {
                visible: model.count > 0
                anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                width: Math.max(20, cnt.implicitWidth + 10); height: 18; radius: 2; color: model.current ? Theme.accent : Theme.bg4
                Text { id: cnt; anchors.centerIn: parent; text: model.count; color: model.current ? "white" : Theme.text2
                       font.family: Theme.font; font.pixelSize: 11; font.weight: Font.DemiBold }
            }
            MouseArea {
                id: cma; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton
                cursorShape: Qt.PointingHandCursor
                onClicked: (m) => {
                    if (m.button === Qt.RightButton) {
                        var p = mapToItem(null, m.x, m.y)
                        Actions.channelMenu({ id: model.id, name: model.name, root: model.depth === 0 }, p.x, p.y)
                    } else app.joinChannel(model.id)
                }
            }
        }

        // ----- user row -----
        Item {
            id: ur
            visible: !row.isChannel
            property int userSession: model.id
            width: parent.width; height: parent.height
            x: 0; y: 0
            Drag.active: drag.active
            Drag.source: ur
            Drag.hotSpot.x: 30; Drag.hotSpot.y: 15
            states: State { when: drag.active; PropertyChanges { target: ur; opacity: 0.85 } }

            Rectangle {
                anchors.fill: parent; anchors.leftMargin: 6; anchors.rightMargin: 6; radius: 3
                color: model.me ? Theme.accentDim : (uma.containsMouse ? Theme.bg3 : "transparent")
                border.color: model.me ? Theme.accentMid : "transparent"
            }
            Row {
                x: 14 + (model.depth - 1) * 12 + 14; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                Avatar { size: 22; name: model.name; talking: model.talking; anchors.verticalCenter: parent.verticalCenter }
                Text { text: model.name; font.family: Theme.font; font.pixelSize: 13; anchors.verticalCenter: parent.verticalCenter
                       color: model.talking ? Theme.good : (model.me ? Theme.accent : Theme.text)
                       font.weight: model.me ? Font.Bold : Font.Normal
                       elide: Text.ElideRight; width: Math.min(implicitWidth, tree.width - 140 - model.depth * 12) }
                Rectangle { visible: model.me; width: you.implicitWidth + 10; height: 16; radius: 2; color: Theme.accent
                            anchors.verticalCenter: parent.verticalCenter
                            Text { id: you; anchors.centerIn: parent; text: L.t("common.you"); color: "white"; font.family: Theme.font
                                   font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1 } }
            }
            Row {
                anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } spacing: 2
                Icon { visible: model.srvMuted; name: "block"; size: 15; color: Theme.warn }
                Icon { visible: model.muted && !model.deaf; name: "mic_off"; size: 15; color: Theme.bad }
                Icon { visible: model.deaf; name: "headset_off"; size: 15; color: Theme.bad }
            }
            MouseArea {
                id: uma; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.RightButton
                onClicked: (m) => { var p = mapToItem(null, m.x, m.y); Actions.userMenu({ session: model.id, name: model.name, me: model.me, srvMuted: model.srvMuted }, p.x, p.y) }
            }
            DragHandler {
                id: drag
                enabled: !model.me
                target: ur
                yAxis.enabled: true; xAxis.enabled: false
                onActiveChanged: if (!active) { ur.Drag.drop(); ur.y = 0; ur.x = 0 }
            }
        }
    }
}

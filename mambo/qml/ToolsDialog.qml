import QtQuick
import QtQuick.Layouts

DialogFrame {
    id: d
    dialogWidth: 700; dialogHeight: 560
    title: L.t("tools.title")
    property string tab: "bans"
    function refresh() { d.tab === "bans" ? app.loadBans() : app.loadRegistered() }
    Component.onCompleted: refresh()

    ColumnLayout {
        anchors.fill: parent; spacing: 12
        RowLayout { spacing: 8
            Seg { options: [{ v: "bans", label: L.t("tools.bans") }, { v: "users", label: L.t("tools.users") }]; value: d.tab
                  onPicked: (v) => { d.tab = v; d.refresh() } }
            Item { Layout.fillWidth: true }
            Btn { icon: "refresh"; text: L.t("browser.refresh"); onClicked: d.refresh() } }
        Text { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text3; font.family: Theme.font; font.pixelSize: 12; text: L.t("tools.hint") }

        ListView {
            id: bl; visible: d.tab === "bans"; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; model: app.bansModel; spacing: 2
            delegate: Item { width: bl.width; height: 50
                Rectangle { anchors.fill: parent; color: ma.containsMouse ? Theme.bg3 : "transparent"; radius: 3 }
                Column { x: 12; width: parent.width - 70; anchors.verticalCenter: parent.verticalCenter
                    Text { text: (model.name || model.address) + "  /" + model.mask; color: Theme.text; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                    Text { width: parent.width; elide: Text.ElideRight; text: model.address + "   " + model.start + "   " + model.reason; color: Theme.text3; font.family: Theme.font; font.pixelSize: 11 } }
                IconBtn { anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter } name: "delete"; tint: Theme.bad
                          tip: L.t("tools.unban"); onClicked: app.removeBan(model.idx) }
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton } }
            Text { visible: bl.count === 0; anchors.centerIn: parent; text: L.t("tools.none"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 13 }
        }
        ListView {
            id: ul; visible: d.tab === "users"; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; model: app.registeredModel; spacing: 2
            delegate: Item { width: ul.width; height: 44
                Rectangle { anchors.fill: parent; color: ma2.containsMouse ? Theme.bg3 : "transparent"; radius: 3 }
                Avatar { x: 10; anchors.verticalCenter: parent.verticalCenter; size: 28; name: model.name }
                Text { x: 50; anchors.verticalCenter: parent.verticalCenter; text: model.name; color: Theme.text; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                Text { x: parent.width * 0.5; anchors.verticalCenter: parent.verticalCenter; text: "#" + model.user_id; color: Theme.text3; font.family: "Consolas"; font.pixelSize: 12 }
                IconBtn { anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter } name: "person_remove"; tint: Theme.bad
                          tip: L.t("tools.unregister"); onClicked: Ui.dialogs.confirm(L.t("tools.unregister"), L.t1("tools.unregister_q", model.name), function () { app.deleteRegistered(model.user_id) }, true) }
                MouseArea { id: ma2; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton } }
            Text { visible: ul.count === 0; anchors.centerIn: parent; text: L.t("tools.none"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 13 }
        }
    }
}

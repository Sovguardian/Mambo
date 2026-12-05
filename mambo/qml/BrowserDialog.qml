import QtQuick
import QtQuick.Layouts

DialogFrame {
    id: d
    dialogWidth: 760; dialogHeight: 600
    title: L.t("nav.browser")
    property string tab: "public"
    Component.onCompleted: if (app.browserState === "idle") app.loadBrowser()
    onTabChanged: if (tab === "lan" && app.lanState !== "loading") app.scanLan()

    ColumnLayout {
        anchors.fill: parent; spacing: 12
        Seg { options: [{ v: "public", label: L.t("browser.public") }, { v: "lan", label: L.t("browser.lan") }, { v: "favs", label: L.t("browser.favorites") }, { v: "manual", label: L.t("browser.manual") }]
              value: d.tab; onPicked: (v) => d.tab = v }

        // public list
        ColumnLayout { visible: d.tab === "public"; Layout.fillWidth: true; Layout.fillHeight: true; spacing: 10
            RowLayout { spacing: 8
                Field { id: filter; Layout.fillWidth: true; icon: "search"; placeholder: L.t("browser.filter") }
                Btn { icon: "refresh"; text: L.t("browser.refresh"); onClicked: app.loadBrowser() } }
            Item { Layout.fillWidth: true; Layout.fillHeight: true
                ListView { id: pub; anchors.fill: parent; clip: true; model: app.browserModel; spacing: 2
                    delegate: Item {
                        readonly property bool match: filter.text === "" || (model.name + model.host + model.country).toLowerCase().indexOf(filter.text.toLowerCase()) >= 0
                        width: pub.width; height: match ? 46 : 0; visible: match
                        Rectangle { anchors.fill: parent; color: ma.containsMouse ? Theme.bg3 : "transparent"; radius: 3 }
                        Text { x: 12; width: parent.width * 0.42; anchors.verticalCenter: parent.verticalCenter; text: model.name; elide: Text.ElideRight
                               color: Theme.text; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                        Text { x: parent.width * 0.44; width: parent.width * 0.25; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight
                               text: model.host + ":" + model.port; color: Theme.text3; font.family: Theme.font; font.pixelSize: 12 }
                        Text { x: parent.width * 0.70; width: 50; anchors.verticalCenter: parent.verticalCenter; text: model.country; color: Theme.text3; font.family: Theme.font; font.pixelSize: 12 }
                        Text { x: parent.width * 0.78; width: 60; anchors.verticalCenter: parent.verticalCenter; text: model.users; color: Theme.text2; font.family: Theme.font; font.pixelSize: 12 }
                        Row { anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
                            IconBtn { name: "star_border"; tip: L.t("browser.add_fav"); onClicked: app.addFavorite(model.name, model.host, model.port) }
                            IconBtn { name: "login"; tip: L.t("nav.connect"); onClicked: { app.connectServer(model.host, model.port); d.done(true) } } }
                        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton }
                    }
                }
                Text { anchors.centerIn: parent; visible: app.browserState !== "ready"
                       text: app.browserState === "loading" ? L.t("browser.loading") : app.browserState === "error" ? L.t("browser.error") : ""
                       color: Theme.text3; font.family: Theme.font; font.pixelSize: 13 }
            }
        }

        // local network
        ColumnLayout { visible: d.tab === "lan"; Layout.fillWidth: true; Layout.fillHeight: true; spacing: 10
            RowLayout { spacing: 8
                Item { Layout.fillWidth: true }
                Btn { icon: "refresh"; text: L.t("browser.refresh"); onClicked: app.scanLan() } }
            Item { Layout.fillWidth: true; Layout.fillHeight: true
                ListView { id: lanList; anchors.fill: parent; clip: true; model: app.lanModel; spacing: 2
                    delegate: Item { width: lanList.width; height: 46
                        Rectangle { anchors.fill: parent; color: lma.containsMouse ? Theme.bg3 : "transparent"; radius: 3 }
                        Text { x: 12; width: parent.width * 0.40; anchors.verticalCenter: parent.verticalCenter; text: model.name; elide: Text.ElideRight
                               color: Theme.text; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                        Text { x: parent.width * 0.44; width: parent.width * 0.28; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight
                               text: model.host + ":" + model.port; color: Theme.text3; font.family: Theme.font; font.pixelSize: 12 }
                        Text { x: parent.width * 0.74; width: 60; anchors.verticalCenter: parent.verticalCenter; text: model.users; color: Theme.text2; font.family: Theme.font; font.pixelSize: 12 }
                        Row { anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
                            IconBtn { name: "star_border"; tip: L.t("browser.add_fav"); onClicked: app.addFavorite(model.name, model.host, model.port) }
                            IconBtn { name: "login"; tip: L.t("nav.connect"); onClicked: { app.connectServer(model.host, model.port); d.done(true) } } }
                        MouseArea { id: lma; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton } } }
                Text { anchors.centerIn: parent; visible: app.lanState === "loading" || (app.lanState === "ready" && lanList.count === 0)
                       width: parent.width - 40; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                       text: app.lanState === "loading" ? L.t("browser.scanning") : L.t("browser.lan_empty")
                       color: Theme.text3; font.family: Theme.font; font.pixelSize: 13 } }
        }

        // favorites
        ListView {
            id: favs; visible: d.tab === "favs"; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; model: app.favoritesModel; spacing: 2
            delegate: Item { width: favs.width; height: 46
                Rectangle { anchors.fill: parent; color: fma.containsMouse ? Theme.bg3 : "transparent"; radius: 3 }
                Text { x: 12; anchors.verticalCenter: parent.verticalCenter; text: model.name; color: Theme.text; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                Text { x: parent.width * 0.4; anchors.verticalCenter: parent.verticalCenter; text: model.host + ":" + model.port; color: Theme.text3; font.family: Theme.font; font.pixelSize: 12 }
                Row { anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
                    IconBtn { name: "delete"; tip: L.t("common.delete"); onClicked: app.removeFavorite(model.host, model.port) }
                    IconBtn { name: "login"; tip: L.t("nav.connect"); onClicked: { app.connectServer(model.host, model.port); d.done(true) } } }
                MouseArea { id: fma; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton } }
            Text { visible: favs.count === 0; anchors.centerIn: parent; text: L.t("nav.no_favorites"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 13 }
        }

        // manual
        ColumnLayout { visible: d.tab === "manual"; Layout.fillWidth: true; Layout.fillHeight: true; spacing: 10
            Field { id: mName; Layout.fillWidth: true; icon: "label"; placeholder: L.t("browser.name") }
            RowLayout { spacing: 10
                Field { id: mHost; Layout.fillWidth: true; icon: "dns"; placeholder: L.t("home.address") }
                Field { id: mPort; Layout.preferredWidth: 100; placeholder: "64738" } }
            RowLayout { spacing: 8
                Btn { icon: "star"; text: L.t("browser.add_fav"); onClicked: if (mHost.text.trim() !== "") app.addFavorite(mName.text, mHost.text.trim(), parseInt(mPort.text) || 64738) }
                Btn { kind: "primary"; icon: "login"; text: L.t("nav.connect"); onClicked: if (mHost.text.trim() !== "") { app.connectServer(mHost.text.trim(), parseInt(mPort.text) || 64738); d.done(true) } } }
            Item { Layout.fillHeight: true }
        }
    }
}

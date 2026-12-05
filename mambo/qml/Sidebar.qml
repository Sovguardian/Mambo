import QtQuick
import QtQuick.Layouts

Item {
    id: sb
    width: 280
    component NavItem: Item {
        id: n
        property string icon
        property string label
        property bool active: false
        property int badge: 0
        signal clicked
        Layout.fillWidth: true; height: 40
        Rectangle { anchors.fill: parent; anchors.leftMargin: 8; anchors.rightMargin: 8; radius: 3
                    color: n.active ? Theme.accentDim : (ma.containsMouse ? Theme.bg3 : "transparent") }
        Rectangle { visible: n.active; x: 8; y: 8; width: 3; height: parent.height - 16; color: Theme.accent }
        Icon { x: 24; anchors.verticalCenter: parent.verticalCenter; name: n.icon; size: 20; color: n.active ? Theme.accent : Theme.text2 }
        Text { x: 56; width: parent.width - 100; anchors.verticalCenter: parent.verticalCenter; text: n.label; elide: Text.ElideRight
               color: n.active ? Theme.text : Theme.text2; font.family: Theme.font; font.pixelSize: 13; font.weight: n.active ? Font.DemiBold : Font.Medium }
        Rectangle { visible: n.badge > 0; anchors { right: parent.right; rightMargin: 20; verticalCenter: parent.verticalCenter }
                    width: Math.max(20, bt.implicitWidth + 10); height: 18; radius: 2; color: Theme.accent
                    Text { id: bt; anchors.centerIn: parent; text: n.badge > 99 ? "99+" : n.badge; color: "white"; font.family: Theme.font; font.pixelSize: 11; font.weight: Font.Bold } }
        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: n.clicked() }
    }

    Rectangle { anchors.fill: parent; color: Theme.bg1 }
    Rectangle { anchors { right: parent.right; top: parent.top; bottom: parent.bottom } width: 1; color: Theme.line }

    ColumnLayout {
        anchors.fill: parent; spacing: 0

        // logo: the mark (or the custom picture, fitted into the same slot) + the word
        Item {
            id: logoBox
            readonly property bool egg: app.eggOn && app.eggImage !== ""
            Layout.fillWidth: true; Layout.preferredHeight: 74
            Rectangle { anchors.fill: parent
                gradient: Gradient { GradientStop { position: 0; color: Theme.accentDim } GradientStop { position: 1; color: "transparent" } } }
            Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 1; color: Theme.line }
            MouseArea { anchors.fill: parent; z: 5; onClicked: app.logoClicked() }
            Row {
                anchors { left: parent.left; leftMargin: 24; verticalCenter: parent.verticalCenter } spacing: 12
                Item {
                    width: logoBox.egg ? Math.max(30, Math.min(120, 56 * pic.implicitWidth / Math.max(1, pic.implicitHeight))) : 52
                    height: 56; anchors.verticalCenter: parent.verticalCenter
                    // the mark, painted in the accent colour by the "logo" image provider (python side)
                    Image { visible: !logoBox.egg; anchors.fill: parent; fillMode: Image.PreserveAspectFit; smooth: true
                            source: "image://logo/" + String(S.get("ui.accent", "#ff3b4e")).replace("#", "")
                            sourceSize.height: 112 }
                    AnimatedImage { id: pic; visible: logoBox.egg; anchors.fill: parent; source: logoBox.egg ? app.eggImage : ""
                                    fillMode: Image.PreserveAspectFit; smooth: true; mipmap: true }
                }
                Text { text: "MAMBO"; color: Theme.text; font.family: Theme.font; font.pixelSize: 19; font.weight: Font.Black; font.letterSpacing: 4
                       anchors.verticalCenter: parent.verticalCenter }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true; Layout.topMargin: 10; spacing: 2
            NavItem { icon: "home"; label: L.t("nav.home"); active: app.page === "home"; onClicked: app.page = "home" }
            NavItem { visible: app.connected; icon: "dns"; label: app.serverLabel; active: app.page === "channel"
                      badge: app.unread; onClicked: { app.page = "channel"; app.markRead() } }
            NavItem { icon: "bar_chart"; label: L.t("nav.stats"); active: app.page === "stats"; onClicked: app.page = "stats" }
            NavItem { icon: "emoji_events"; label: L.t("nav.achievements") + (app.achievementsTotal > 0 ? "  " + app.achievementsDone + "/" + app.achievementsTotal : "")
                      active: app.page === "achievements"; onClicked: app.page = "achievements" }
            NavItem { icon: "login"; label: L.t("nav.connect"); onClicked: Ui.dialogs.open("Connect", {}) }
            NavItem { icon: "public"; label: L.t("nav.browser"); onClicked: Ui.dialogs.open("Browser", {}) }
        }

        SectionLabel { Layout.leftMargin: 24; Layout.topMargin: 18; Layout.bottomMargin: 6
                       text: app.connected ? L.t("nav.channels") : L.t("nav.favorites") }

        Item {
            Layout.fillWidth: true; Layout.fillHeight: true
            ChannelTree { anchors.fill: parent; visible: app.connected }
            ListView {
                id: favs
                anchors.fill: parent; visible: !app.connected; clip: true; model: app.favoritesModel
                delegate: NavItem {
                    width: favs.width; icon: "star"; label: model.name
                    onClicked: app.connectServer(model.host, model.port)
                }
                Text { visible: favs.count === 0; x: 24; width: parent.width - 48; wrapMode: Text.Wrap
                       text: L.t("nav.no_favorites"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 12 }
            }
        }

        // local server card
        Item {
            Layout.fillWidth: true; Layout.preferredHeight: 92; Layout.margins: 12
            Cut {
                anchors.fill: parent; fill: Theme.bg2; stroke: Theme.line; cut: 10
            }
            Column {
                anchors { fill: parent; margins: 12 } spacing: 8
                Row { spacing: 8
                    Rectangle { width: 8; height: 8; radius: 4; anchors.verticalCenter: parent.verticalCenter; color: app.localRunning ? Theme.good : Theme.text3 }
                    Text { text: L.t("server.title") + (app.localRunning ? " · " + app.localPort : ""); color: Theme.text; font.family: Theme.font
                           font.pixelSize: 12; font.weight: Font.DemiBold; font.capitalization: Font.AllUppercase; font.letterSpacing: 1 } }
                Row { spacing: 6
                    Btn { height: 32; width: 112; kind: app.localRunning ? "secondary" : "primary"; icon: app.localRunning ? "stop" : "play_arrow"
                          text: app.localRunning ? L.t("server.stop") : L.t("server.start")
                          onClicked: app.localRunning ? app.stopServer() : app.startServer() }
                    Btn { height: 32; width: 112; icon: "tune"; text: L.t("server.settings"); onClicked: Ui.dialogs.open("Server", {}) } }
            }
        }
    }
}

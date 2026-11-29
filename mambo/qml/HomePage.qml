import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Flickable {
    id: home
    contentWidth: width; contentHeight: col.implicitHeight + 70
    clip: true; boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { width: 8; contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Theme.lineHi } background: Item {} }

    component Card: Item {
        id: c
        property string title
        default property alias content: inner.data
        Layout.fillWidth: true
        implicitHeight: inner.implicitHeight + 70
        Cut { anchors.fill: parent; fill: Theme.bg2; stroke: Theme.line; cut: 14 }
        Rectangle { x: 1; y: 1; width: 44; height: 2; color: Theme.accent }
        Text { x: 22; y: 20; text: c.title; color: Theme.text; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.Bold
               font.letterSpacing: 1.2; font.capitalization: Font.AllUppercase }
        Item { id: inner; x: 22; y: 52; width: parent.width - 44; implicitHeight: childrenRect.height }
    }

    ColumnLayout {
        id: col
        x: Math.max(32, (home.width - 940) / 2); y: 34
        width: Math.min(940, home.width - 64)
        spacing: 22

        ColumnLayout {
            spacing: 4
            RowLayout { spacing: 12
                Rectangle { width: 5; height: 34; color: Theme.accent }
                Text { text: L.t("home.title"); color: Theme.text; font.family: Theme.font; font.pixelSize: 34; font.weight: Font.Black
                       font.letterSpacing: 2; font.capitalization: Font.AllUppercase } }
            Text { text: L.t("home.subtitle"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 13 }
        }

        RowLayout {
            Layout.fillWidth: true; spacing: 22
            Card {
                title: L.t("home.quick"); Layout.alignment: Qt.AlignTop
                ColumnLayout {
                    width: parent.width; spacing: 10
                    Field { id: addr; Layout.fillWidth: true; icon: "link"; placeholder: L.t("home.address"); onAccepted: go.clicked() }
                    Field { id: nick; Layout.fillWidth: true; icon: "person"; placeholder: L.t("home.nick")
                            text: (S.get("last_server", null) || {}).username || ""; onAccepted: go.clicked() }
                    Btn { id: go; Layout.fillWidth: true; kind: "primary"; icon: "login"; text: L.t("nav.connect")
                          onClicked: if (addr.text.trim() !== "") app.quickConnect(addr.text, nick.text) }
                }
            }
            Card {
                title: L.t("server.title"); Layout.alignment: Qt.AlignTop
                ColumnLayout {
                    width: parent.width; spacing: 10
                    Row { spacing: 8
                        Rectangle { width: 10; height: 10; radius: 5; anchors.verticalCenter: parent.verticalCenter; color: app.localRunning ? Theme.good : Theme.text3 }
                        Text { text: app.localRunning ? L.t1("server.running", app.localPort) : L.t("server.stopped")
                               color: app.localRunning ? Theme.good : Theme.text2; font.family: Theme.font; font.pixelSize: 15; font.weight: Font.DemiBold } }
                    Text { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text3; font.family: Theme.font; font.pixelSize: 12
                           text: app.localRunning ? L.t("home.invite") + "\n" + app.localLink : L.t("home.start_hint") }
                    Flow { Layout.fillWidth: true; spacing: 8
                        Btn { kind: app.localRunning ? "secondary" : "primary"; icon: app.localRunning ? "stop" : "play_arrow"
                              text: app.localRunning ? L.t("server.stop") : L.t("server.start")
                              onClicked: app.localRunning ? app.stopServer() : app.startServer() }
                        Btn { icon: "content_copy"; text: L.t("server.copy_link"); enabled: app.localRunning; onClicked: app.copyText(app.localLink) }
                        Btn { kind: "ghost"; icon: "tune"; text: L.t("server.settings"); onClicked: Ui.dialogs.open("Server", {}) } }
                }
            }
        }

        SectionLabel { text: L.t("home.recent") }
        Flow {
            Layout.fillWidth: true; spacing: 12
            Repeater {
                model: app.recentModel
                delegate: Item {
                    width: Math.min(col.width, 300); height: 64
                    Cut { anchors.fill: parent; fill: ma.containsMouse ? Theme.bg3 : Theme.bg2; stroke: Theme.line; cut: 10 }
                    Avatar { x: 14; anchors.verticalCenter: parent.verticalCenter; size: 36; name: model.name }
                    Column { x: 62; width: parent.width - 100; anchors.verticalCenter: parent.verticalCenter
                        Text { width: parent.width; text: model.name; elide: Text.ElideRight; color: Theme.text; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                        Text { text: model.host + ":" + model.port; color: Theme.text3; font.family: Theme.font; font.pixelSize: 11 } }
                    Icon { anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } name: "arrow_forward"; size: 18; color: ma.containsMouse ? Theme.accent : Theme.text3 }
                    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: app.connectServer(model.host, model.port) }
                }
            }
            Text { visible: app.recentModel.count === 0; text: L.t("home.no_recent"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 12 }
        }

        SectionLabel { text: L.t("home.keys") }
        Flow {
            Layout.fillWidth: true; spacing: 12
            Repeater {
                model: [{ k: "hotkeys.ptt", l: "home.k_ptt" }, { k: "hotkeys.mute", l: "home.k_mute" }, { k: "hotkeys.deafen", l: "home.k_deafen" }, { k: "hotkeys.disconnect", l: "home.k_disc" }]
                delegate: Row {
                    spacing: 10; height: 30
                    Rectangle { height: 28; width: kt.implicitWidth + 20; radius: 3; color: Theme.bg3; border.color: Theme.lineHi
                        Text { id: kt; anchors.centerIn: parent; text: (S.get(modelData.k, "") || "—").toUpperCase(); color: Theme.text
                               font.family: "Consolas"; font.pixelSize: 12; font.weight: Font.Bold } }
                    Text { anchors.verticalCenter: parent.verticalCenter; text: L.t(modelData.l); color: Theme.text2; font.family: Theme.font; font.pixelSize: 12 }
                    Item { width: 12; height: 1 }
                }
            }
            Btn { kind: "ghost"; icon: "settings"; text: L.t("home.audio_settings"); onClicked: Ui.dialogs.open("Settings", { page: 0 }) }
        }
    }
}

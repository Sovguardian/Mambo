import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

DialogFrame {
    id: d
    dialogWidth: 700; dialogHeight: 760
    title: L.t("server.title")
    property var ips: app.localIps()

    Flickable {
        anchors.fill: parent; contentWidth: width; contentHeight: col.implicitHeight; clip: true; boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { width: 8; contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Theme.lineHi } background: Item {} }
        ColumnLayout {
            id: col
            width: parent.width - 14; spacing: 12

            RowLayout { Layout.fillWidth: true; spacing: 12
                Rectangle { width: 12; height: 12; radius: 6; color: app.localRunning ? Theme.good : Theme.text3 }
                Text { Layout.fillWidth: true; text: app.localRunning ? L.t1("server.running", app.localPort) : L.t("server.stopped")
                       color: app.localRunning ? Theme.good : Theme.text2; font.family: Theme.font; font.pixelSize: 17; font.weight: Font.Bold }
                Btn { kind: app.localRunning ? "secondary" : "primary"; icon: app.localRunning ? "stop" : "play_arrow"
                      text: app.localRunning ? L.t("server.stop") : L.t("server.start"); onClicked: app.localRunning ? app.stopServer() : app.startServer() } }

            SectionLabel { text: L.t("server.settings"); Layout.topMargin: 6 }
            GridLayout { columns: 2; columnSpacing: 12; rowSpacing: 8; Layout.fillWidth: true
                Text { text: L.t("server.name"); color: Theme.text2; font.family: Theme.font; font.pixelSize: 12 }
                Field { Layout.fillWidth: true; text: S.get("server.name", "Mambo"); onEdited: S.set("server.name", text) }
                Text { text: L.t("server.port"); color: Theme.text2; font.family: Theme.font; font.pixelSize: 12 }
                Field { Layout.preferredWidth: 120; text: String(S.get("server.port", 64738)); onEdited: { var n = parseInt(text); if (n > 0 && n < 65536) S.set("server.port", n) } }
                Text { text: L.t("server.password"); color: Theme.text2; font.family: Theme.font; font.pixelSize: 12 }
                Field { Layout.fillWidth: true; placeholder: L.t("server.password_hint"); text: S.get("server.password", ""); onEdited: S.set("server.password", text) }
                Text { text: L.t("server.welcome"); color: Theme.text2; font.family: Theme.font; font.pixelSize: 12 }
                Field { Layout.fillWidth: true; text: S.get("server.welcome", ""); onEdited: S.set("server.welcome", text) }
                Text { text: L.t("server.max"); color: Theme.text2; font.family: Theme.font; font.pixelSize: 12 }
                Field { Layout.preferredWidth: 120; text: String(S.get("server.max_users", 20)); onEdited: { var n = parseInt(text); if (n > 0) S.set("server.max_users", n) } }
                Text { text: L.t("server.binary"); color: Theme.text2; font.family: Theme.font; font.pixelSize: 12 }
                RowLayout { Layout.fillWidth: true; spacing: 8
                    Field { Layout.fillWidth: true; mono: true; placeholder: "mumble-server.exe / murmur.exe"; text: S.get("server.binary", "") || app.serverBinary; onEdited: S.set("server.binary", text || null) }
                    IconBtn { name: "folder_open"; onClicked: { var f = app.pickExe(""); if (f !== "") S.set("server.binary", f) } } }
            }
            Check { text: L.t("server.autostart"); checked: S.get("server.autostart", false); onToggled: (v) => S.set("server.autostart", v) }
            Text { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text3; font.family: Theme.font; font.pixelSize: 11; text: L.t("server.restart_hint") }

            SectionLabel { text: L.t("server.how"); Layout.topMargin: 10 }
            Cut { Layout.fillWidth: true; implicitHeight: info.implicitHeight + 28; fill: Theme.bg3; cut: 10
                Column { id: info; x: 16; y: 14; width: parent.width - 32; spacing: 6
                    Text { width: parent.width; wrapMode: Text.Wrap; color: Theme.text; font.family: Theme.font; font.pixelSize: 13; textFormat: Text.PlainText
                           text: L.t("server.lan") + ": " + (d.ips.length ? d.ips.join(", ") : "—") + "\n" + L.t("server.ext") + ": " + (app.externalIp || "—")
                                 + "\n" + L.t("server.link") + ": " + app.localLink }
                    Row { spacing: 8
                        Btn { height: 32; icon: "public"; text: L.t("server.get_ip"); onClicked: app.fetchExternalIp() }
                        Btn { height: 32; icon: "content_copy"; text: L.t("server.copy_link"); onClicked: app.copyText(app.localLink) } } } }
            Text { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text3; font.family: Theme.font; font.pixelSize: 12; lineHeight: 1.2; text: L.t1("server.help", app.localPort) }

            RowLayout { Layout.topMargin: 10; spacing: 8
                Btn { kind: "primary"; icon: "login"; text: L.t("server.join"); onClicked: { app.connectLocal(false); d.done(true) } }
                Btn { icon: "backup"; text: L.t("server.backup"); onClicked: app.backupServer() }
                Btn { icon: "admin_panel_settings"; text: L.t("server.join_admin"); onClicked: { app.connectLocal(true); d.done(true) } } }
            Text { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text3; font.family: Theme.font; font.pixelSize: 11; textFormat: Text.PlainText
                   text: L.t("server.su") + ": SuperUser / " + app.superuserPassword }
        }
    }
}

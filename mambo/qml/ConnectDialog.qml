import QtQuick
import QtQuick.Layouts

DialogFrame {
    id: d
    dialogWidth: 460
    property string host: ""
    property int port: 64738
    title: L.t("nav.connect")
    function go() {
        var h = fHost.text.trim()
        if (h === "") return
        if (h.indexOf("mumble://") === 0) app.quickConnect(h, fUser.text)
        else app.connectTo(h, parseInt(fPort.text) || 64738, fUser.text, fPass.text, remember.checked)
        d.done(true)
    }
    Component.onCompleted: {
        var last = S.get("last_server", null) || {}
        var h = host !== "" ? host : (last.host || ""), p = host !== "" ? port : (last.port || 64738)
        var cr = h !== "" ? app.savedCreds(h, p) : {}
        fHost.text = h; fPort.text = String(p)
        fUser.text = cr.username || last.username || ""; fPass.text = cr.password || ""
        remember.checked = !!cr.username || host === ""
    }
    ColumnLayout {
        anchors { left: parent.left; right: parent.right } spacing: 10
        RowLayout { spacing: 10; Layout.fillWidth: true
            Field { id: fHost; Layout.fillWidth: true; icon: "dns"; placeholder: L.t("home.address"); onAccepted: d.go() }
            Field { id: fPort; Layout.preferredWidth: 90; placeholder: "64738"; onAccepted: d.go() } }
        Field { id: fUser; Layout.fillWidth: true; icon: "person"; placeholder: L.t("home.nick"); onAccepted: d.go() }
        Field { id: fPass; Layout.fillWidth: true; icon: "lock"; placeholder: L.t("connect.password"); password: true; onAccepted: d.go() }
        Check { id: remember; text: L.t("connect.remember") }
        RowLayout { Layout.alignment: Qt.AlignRight; Layout.topMargin: 8; spacing: 8
            Btn { text: L.t("common.cancel"); onClicked: d.done(null) }
            Btn { text: L.t("nav.connect"); kind: "primary"; icon: "login"; onClicked: d.go() } }
    }
}

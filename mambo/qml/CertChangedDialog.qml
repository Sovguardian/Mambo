import QtQuick
import QtQuick.Layouts

DialogFrame {
    id: d
    dialogWidth: 560
    property string hostport
    property string oldFp
    property string newFp
    title: L.t("cert.title")
    onDone: (r) => { if (r === true) app.trustAndConnect(); else app.cancelPending() }
    ColumnLayout {
        anchors { left: parent.left; right: parent.right } spacing: 14
        RowLayout { spacing: 14; Layout.fillWidth: true
            Icon { name: "shield"; size: 44; color: Theme.bad; Layout.alignment: Qt.AlignTop }
            Text { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text2; font.family: Theme.font; font.pixelSize: 13; lineHeight: 1.25
                   text: L.t1("cert.text", d.hostport) } }
        Text { text: L.t("cert.old"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 11 }
        Text { text: d.oldFp; color: Theme.text; font.family: "Consolas"; font.pixelSize: 12; Layout.fillWidth: true; wrapMode: Text.WrapAnywhere }
        Text { text: L.t("cert.new"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 11 }
        Text { text: d.newFp; color: Theme.bad; font.family: "Consolas"; font.pixelSize: 12; Layout.fillWidth: true; wrapMode: Text.WrapAnywhere }
        RowLayout { Layout.alignment: Qt.AlignRight; spacing: 8
            Btn { text: L.t("common.cancel"); kind: "primary"; onClicked: d.done(null) }
            Btn { text: L.t("cert.trust"); kind: "danger"; onClicked: d.done(true) } }
    }
}

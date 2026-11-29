import QtQuick
import QtQuick.Layouts

DialogFrame {
    id: d
    dialogWidth: 520
    property string domain
    property string url
    title: L.t("embed.warn_title")
    ColumnLayout {
        anchors { left: parent.left; right: parent.right } spacing: 14
        RowLayout { spacing: 14; Layout.fillWidth: true
            Icon { name: "gpp_maybe"; size: 44; color: Theme.warn; Layout.alignment: Qt.AlignTop }
            Text { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text2; font.family: Theme.font; font.pixelSize: 13; lineHeight: 1.25
                   text: L.t("embed.warn_text") } }
        Cut { Layout.fillWidth: true; height: 44; fill: Theme.bg3; cut: 8
            Text { anchors { fill: parent; leftMargin: 14; rightMargin: 14 } verticalAlignment: Text.AlignVCenter; elide: Text.ElideMiddle
                   text: d.url; color: Theme.text; font.family: "Consolas"; font.pixelSize: 12 } }
        RowLayout { Layout.alignment: Qt.AlignRight; spacing: 8
            Btn { text: L.t("common.cancel"); onClicked: d.done(null) }
            Btn { text: L.t1("embed.trust", d.domain); onClicked: d.done("trust") }
            Btn { text: L.t("embed.load"); kind: "primary"; icon: "download"; onClicked: d.done("load") } }
    }
}

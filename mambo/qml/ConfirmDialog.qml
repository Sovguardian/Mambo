import QtQuick
import QtQuick.Layouts

DialogFrame {
    id: d
    dialogWidth: 440
    property string text
    property bool danger: false
    ColumnLayout {
        anchors { left: parent.left; right: parent.right } spacing: 18
        Text { text: d.text; color: Theme.text2; wrapMode: Text.Wrap; Layout.fillWidth: true; font.family: Theme.font; font.pixelSize: 13 }
        RowLayout { Layout.alignment: Qt.AlignRight; spacing: 8
            Btn { text: L.t("common.cancel"); onClicked: d.done(null) }
            Btn { text: L.t("common.ok"); kind: d.danger ? "danger" : "primary"; onClicked: d.done(true) } }
    }
}

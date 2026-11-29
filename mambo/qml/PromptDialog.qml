import QtQuick
import QtQuick.Layouts

DialogFrame {
    id: d
    dialogWidth: 440
    property string label
    property string text
    property string okText
    ColumnLayout {
        anchors { left: parent.left; right: parent.right } spacing: 12
        Text { text: d.label; color: Theme.text2; font.family: Theme.font; font.pixelSize: 13; Layout.fillWidth: true; wrapMode: Text.Wrap }
        Field { id: fld; Layout.fillWidth: true; text: d.text; onAccepted: d.done(fld.text); Component.onCompleted: input.forceActiveFocus() }
        RowLayout { Layout.alignment: Qt.AlignRight; spacing: 8
            Btn { text: L.t("common.cancel"); onClicked: d.done(null) }
            Btn { text: d.okText || L.t("common.ok"); kind: "primary"; onClicked: d.done(fld.text) } }
    }
}

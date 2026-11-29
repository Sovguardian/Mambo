import QtQuick
import QtQuick.Layouts

DialogFrame {
    id: d
    dialogWidth: 420
    property string name
    property real volume: 1
    title: L.t("menu.volume")
    ColumnLayout {
        anchors { left: parent.left; right: parent.right } spacing: 14
        Text { text: d.name; color: Theme.text; font.family: Theme.font; font.pixelSize: 15; font.weight: Font.Bold }
        RowLayout { Layout.fillWidth: true; spacing: 12
            Slide { Layout.fillWidth: true; from: 0; to: 2; step: 0.05; value: d.volume
                    onMoved: (v) => { d.volume = v; app.setUserVolume(d.name, v) } }
            Text { text: Math.round(d.volume * 100) + "%"; color: Theme.text; font.family: "Consolas"; font.pixelSize: 14; Layout.preferredWidth: 52 } }
        Text { text: L.t("menu.volume_hint"); color: Theme.text3; wrapMode: Text.Wrap; Layout.fillWidth: true; font.family: Theme.font; font.pixelSize: 12 }
        RowLayout { Layout.alignment: Qt.AlignRight; spacing: 8
            Btn { text: L.t("common.reset"); onClicked: { d.volume = 1; app.setUserVolume(d.name, 1) } }
            Btn { text: L.t("common.close"); kind: "primary"; onClicked: d.done(null) } }
    }
}

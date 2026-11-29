import QtQuick
import QtQuick.Layouts

DialogFrame {
    id: d
    dialogWidth: 980; dialogHeight: 700
    title: L.t("user.settings")
    property int page: 0
    readonly property var pages: [
        { icon: "graphic_eq", key: "set.audio", src: "SetAudio.qml" }, { icon: "keyboard", key: "set.keys", src: "SetKeys.qml" },
        { icon: "enhanced_encryption", key: "set.crypto", src: "SetCrypto.qml" },
        { icon: "palette", key: "set.ui", src: "SetUi.qml" }, { icon: "forum", key: "set.chat", src: "SetChat.qml" },
        { icon: "emoji_emotions", key: "set.emoji", src: "SetEmoji.qml" }, { icon: "shield", key: "set.security", src: "SetSecurity.qml" },
        { icon: "info", key: "set.about", src: "SetAbout.qml" }]
    onDone: app.micTest(false)

    RowLayout {
        anchors.fill: parent; spacing: 18
        Column {
            Layout.preferredWidth: 190; Layout.fillHeight: true; spacing: 2
            Repeater {
                model: d.pages
                delegate: Item {
                    width: 190; height: 40
                    Rectangle { anchors.fill: parent; radius: 3; color: d.page === index ? Theme.accentDim : (ma.containsMouse ? Theme.bg3 : "transparent") }
                    Rectangle { visible: d.page === index; width: 3; height: parent.height - 12; y: 6; color: Theme.accent }
                    Icon { x: 14; anchors.verticalCenter: parent.verticalCenter; name: modelData.icon; size: 20; color: d.page === index ? Theme.accent : Theme.text2 }
                    Text { x: 46; anchors.verticalCenter: parent.verticalCenter; text: L.t(modelData.key); color: d.page === index ? Theme.text : Theme.text2
                           font.family: Theme.font; font.pixelSize: 13; font.weight: d.page === index ? Font.DemiBold : Font.Medium }
                    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: d.page = index }
                }
            }
        }
        Rectangle { Layout.fillHeight: true; width: 1; color: Theme.line }
        Loader { Layout.fillWidth: true; Layout.fillHeight: true; source: d.pages[d.page].src }
    }
}

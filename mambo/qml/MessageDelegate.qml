import QtQuick

Item {
    id: m
    width: ListView.view ? ListView.view.width : 600
    readonly property bool sys: model.kind === "sys"
    readonly property bool grouped: model.grouped
    readonly property var msgEmbeds: model.embeds
    readonly property string msgKey: model.key
    readonly property string who: (model.author || "").split(" → ")[0]
    implicitHeight: sys ? sysText.implicitHeight + 16 : bodyCol.y + bodyCol.implicitHeight + 8
    height: implicitHeight

    HoverHandler { id: hh }
    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: (pt) => {
            var p = m.mapToItem(null, pt.position.x, pt.position.y)
            Ui.menu.show([{ text: L.t("chat.copy_text"), icon: "content_copy", id: "copy" }],
                         function (id) { app.copyText(model.text) }, p.x, p.y)
        }
    }
    Rectangle { anchors.fill: parent; color: Qt.rgba(1, 1, 1, 0.025); visible: hh.hovered && !sys }

    // system line
    Text {
        id: sysText
        visible: sys
        anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; leftMargin: 70; rightMargin: 24 }
        text: model.time + "   " + model.text
        color: Theme.text3; font.family: Theme.font; font.pixelSize: 12; wrapMode: Text.Wrap
    }

    // normal message
    Avatar { visible: !sys && !grouped; x: 20; y: 8; size: 36; name: m.who }
    Text {
        visible: !sys && grouped && hh.hovered
        x: 20; width: 36; y: 4; horizontalAlignment: Text.AlignHCenter
        text: model.time; color: Theme.text3; font.family: Theme.font; font.pixelSize: 10
    }
    Column {
        id: bodyCol
        visible: !sys
        x: 68; y: grouped ? 1 : 6
        width: parent.width - 68 - 26
        spacing: 1
        Row {
            visible: !grouped
            spacing: 8; height: 22
            Text { text: model.author; color: model.me ? Theme.accent : Theme.text; font.family: Theme.font
                   font.pixelSize: 14; font.weight: Font.Bold; anchors.verticalCenter: parent.verticalCenter }
            Rectangle {
                visible: model.private; height: 16; width: pm.implicitWidth + 12; radius: 2; color: Theme.accentDim
                anchors.verticalCenter: parent.verticalCenter
                Text { id: pm; anchors.centerIn: parent; text: L.t("chat.private"); color: Theme.accent
                       font.family: Theme.font; font.pixelSize: 10; font.weight: Font.DemiBold; font.capitalization: Font.AllUppercase }
            }
            Text { text: model.time; color: Theme.text3; font.family: Theme.font; font.pixelSize: 11; anchors.verticalCenter: parent.verticalCenter }
            Item { visible: model.lock !== ""; width: 16; height: 16; anchors.verticalCenter: parent.verticalCenter
                Icon { anchors.centerIn: parent; name: "lock"; size: 14; color: model.lock === "ok" ? Theme.good : Theme.bad }
                MouseArea { id: lma; anchors.fill: parent; hoverEnabled: true }
                Tip { visible: lma.containsMouse; text: model.lock === "ok" ? L.t1("crypto.msg_ok", model.lockName) : L.t("crypto.no_key_long") } }
        }
        Text { visible: model.lock === "locked"; width: parent.width; wrapMode: Text.Wrap; text: L.t("crypto.locked_msg"); color: Theme.bad
               font.family: Theme.font; font.pixelSize: 13; font.italic: true }
        MessageBody { width: parent.width; tokens: model.tokens; jumbo: model.jumbo }
        Repeater {
            model: m.sys ? [] : m.msgEmbeds
            delegate: EmbedView { emb: modelData; msgKey: m.msgKey; idx: index; maxW: bodyCol.width }
        }
    }
}

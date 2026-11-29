import QtQuick
import QtQuick.Layouts

SPage {
    id: pg
    title: L.t("set.crypto")
    property bool reveal: false
    readonly property var strengthNames: ["crypto.weak", "crypto.fair", "crypto.good", "crypto.strong"]
    readonly property var strengthColors: ["#ff5360", "#ffb02e", "#9bd65a", "#35e08a"]

    Text { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text3; font.family: Theme.font; font.pixelSize: 12; Layout.bottomMargin: 8; text: L.t("crypto.intro") }
    Cut { Layout.fillWidth: true; Layout.bottomMargin: 14; implicitHeight: lim.implicitHeight + 24; fill: Theme.bg3; cut: 8
        Text { id: lim; x: 14; y: 12; width: parent.width - 28; wrapMode: Text.Wrap; color: Theme.warn; font.family: Theme.font; font.pixelSize: 12; text: L.t("crypto.limits") } }

    SectionLabel { text: L.t("crypto.keys"); Layout.bottomMargin: 6 }
    Repeater {
        model: app.cryptoKeys
        delegate: Item {
            Layout.fillWidth: true; implicitHeight: 54
            Rectangle { anchors.fill: parent; color: modelData.active && app.encryptOn ? Theme.accentDim : "transparent"; radius: 3 }
            Icon { x: 10; anchors.verticalCenter: parent.verticalCenter; name: modelData.active ? "radio_button_checked" : "radio_button_unchecked"; size: 22
                   color: modelData.active ? Theme.accent : Theme.text3
                   MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: app.setSendKey(modelData.id) } }
            Column { x: 46; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 170; spacing: 1
                Text { text: modelData.name + (modelData.builtin ? "  ·  " + L.t("crypto.builtin") : ""); color: Theme.text; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                Text { text: "id " + modelData.kid; color: Theme.text3; font.family: "Consolas"; font.pixelSize: 11 } }
            Row { anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
                IconBtn { visible: !modelData.builtin; name: "content_copy"; tip: L.t("crypto.copy_pass"); onClicked: app.copyText(app.keyPassphrase(modelData.id)) }
                IconBtn { visible: !modelData.builtin; name: "delete"; tint: Theme.bad; tip: L.t("common.delete")
                          onClicked: Ui.dialogs.confirm(L.t("common.delete"), L.t1("crypto.delete_q", modelData.name), function () { app.removeKey(modelData.id) }, true) } }
            Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 1; color: Theme.line; opacity: 0.6 }
        }
    }

    SectionLabel { text: L.t("crypto.add"); Layout.topMargin: 16; Layout.bottomMargin: 6 }
    Text { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text3; font.family: Theme.font; font.pixelSize: 11; Layout.bottomMargin: 6; text: L.t("crypto.add_hint") }
    Field { id: kname; Layout.fillWidth: true; icon: "label"; placeholder: L.t("crypto.name") }
    RowLayout { Layout.fillWidth: true; Layout.topMargin: 8; spacing: 8
        Field { id: kpass; Layout.fillWidth: true; icon: "vpn_key"; placeholder: L.t("crypto.pass"); password: !pg.reveal }
        IconBtn { name: pg.reveal ? "visibility_off" : "visibility"; onClicked: pg.reveal = !pg.reveal }
        Btn { icon: "casino"; text: L.t("crypto.generate"); onClicked: { kpass.text = app.generatePassphrase(); pg.reveal = true } } }
    RowLayout { Layout.fillWidth: true; Layout.topMargin: 6; spacing: 4
        Repeater { model: 4
            delegate: Rectangle { Layout.preferredWidth: 46; height: 4; radius: 2
                color: kpass.text !== "" && index <= app.passphraseStrength(kpass.text) ? pg.strengthColors[app.passphraseStrength(kpass.text)] : Theme.bg4 } }
        Text { Layout.leftMargin: 8; visible: kpass.text !== ""; text: L.t(pg.strengthNames[app.passphraseStrength(kpass.text)]); color: Theme.text2; font.family: Theme.font; font.pixelSize: 11 }
        Item { Layout.fillWidth: true }
        Btn { kind: "primary"; icon: "add"; text: L.t("crypto.add_btn")
              onClicked: { if (app.addKey(kname.text, kpass.text) === "") { kname.text = ""; kpass.text = ""; pg.reveal = false } } } }

    SectionLabel { text: L.t("crypto.options"); Layout.topMargin: 18; Layout.bottomMargin: 4 }
    SRow { label: L.t("crypto.prefix"); hint: L.t("crypto.prefix_hint"); Check { checked: S.get("crypto.prefix_on", true); onToggled: (v) => S.set("crypto.prefix_on", v) } }
    SRow { label: L.t("crypto.prefix_text"); enabled: S.get("crypto.prefix_on", true); opacity: enabled ? 1 : 0.4
        Field { width: 320; text: S.get("crypto.prefix_text", "message is encrypted, this is not spam"); onEdited: S.set("crypto.prefix_text", text) } }
    SRow { label: L.t("crypto.mute_noise"); hint: L.t("crypto.mute_noise_hint"); Check { checked: S.get("crypto.mute_noise", true); onToggled: (v) => S.set("crypto.mute_noise", v) } }
    SRow { label: L.t("crypto.meme"); hint: app.memeFound ? L.t("crypto.meme_found") : L.t("crypto.meme_missing")
        Check { checked: S.get("crypto.meme", false); onToggled: (v) => S.set("crypto.meme", v) } }
    SRow { label: L.t("crypto.frame"); hint: L.t("crypto.frame_hint")
        Seg { options: [{ v: 20, label: "20 ms" }, { v: 40, label: "40 ms" }]; value: S.get("audio.frame_ms", 20); onPicked: (v) => S.set("audio.frame_ms", v) } }
}

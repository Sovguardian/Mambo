import QtQuick
import QtQuick.Layouts

Item {
    id: ub
    implicitHeight: 64
    Rectangle { anchors.fill: parent; color: Theme.bg2 }
    Rectangle { anchors { left: parent.left; right: parent.right; top: parent.top } height: 1; color: Theme.line }

    // arrow next to mic / headset: pick the audio device (the list is live, see Controller.refreshDevices)
    function deviceMenu(anchor, input) {
        app.refreshDevices()
        var key = input ? "audio.input_device" : "audio.output_device", icon = input ? "mic" : "volume_up"
        var list = input ? app.audioInputs : app.audioOutputs, cur = S.get(key, null)
        var items = [{ text: L.t(input ? "audio.input" : "audio.output"), header: true },
                     { text: L.t("audio.default_device"), icon: "computer", id: "__default", checked: !cur }]
        for (var i = 0; i < list.length; i++)
            items.push({ text: list[i], icon: icon, id: list[i], checked: list[i] === cur })
        if (cur && list.indexOf(cur) < 0)
            items.push({ text: cur + " — " + L.t("audio.missing"), icon: icon, id: cur, checked: true, disabled: true })
        items.push({ sep: true }); items.push({ text: L.t("audio.settings"), icon: "settings", id: "__settings" })
        var h = 12
        for (var j = 0; j < items.length; j++) h += items[j].sep ? 9 : 34
        var p = anchor.mapToItem(null, 0, 0)
        Ui.menu.show(items, function (id) {
            if (id === "__settings") Ui.dialogs.open("Settings", { page: 0 })
            else S.set(key, id === "__default" ? null : id)
        }, p.x - 280, p.y - h - 6, 320)
    }

    RowLayout {
        anchors { fill: parent; leftMargin: 18; rightMargin: 14 } spacing: 12
        Avatar { size: 38; name: app.connected ? app.username : "?"; talking: false }
        Column {
            Layout.preferredWidth: 220; spacing: 1
            Text { width: parent.width; elide: Text.ElideRight; text: app.connected ? app.username : L.t("user.not_connected")
                   color: Theme.text; font.family: Theme.font; font.pixelSize: 14; font.weight: Font.Bold }
            Text { width: parent.width; elide: Text.ElideRight
                   text: app.statusText !== "" ? app.statusText : (app.connected ? app.serverLabel : L.t("user.pick"))
                   color: app.statusText !== "" ? Theme.warn : Theme.text3; font.family: Theme.font; font.pixelSize: 11 }
        }
        Item { Layout.fillWidth: true }
        // mic level
        Item {
            Layout.preferredWidth: 140; Layout.preferredHeight: 14
            visible: app.connected || app.testing
            Rectangle { anchors.fill: parent; color: Theme.bg4; radius: 2 }
            Rectangle { height: parent.height; radius: 2; width: parent.width * Math.min(1, app.micLevel)
                        color: app.micLevel > 0.85 ? Theme.bad : app.micLevel > 0.6 ? Theme.warn : Theme.good }
            Rectangle { visible: S.get("audio.vad_enabled", false); x: parent.width * Math.min(1, S.get("audio.vad_threshold", 0.015) * 32768 / 8000)
                        width: 2; height: parent.height; color: "white"; opacity: 0.7 }
        }
        Row {
            spacing: 0
            IconBtn { name: app.muted ? "mic_off" : "mic"; active: app.muted; tint: Theme.text; tip: L.t("user.mute"); onClicked: app.toggleMute() }
            IconBtn { id: micArrow; width: 22; size: 16; name: "expand_more"; tip: L.t("audio.pick_input"); onClicked: ub.deviceMenu(micArrow, true) }
        }
        Row {
            spacing: 0
            IconBtn { name: app.deafened ? "headset_off" : "headset"; active: app.deafened; tint: Theme.text; tip: L.t("user.deafen"); onClicked: app.toggleDeafen() }
            IconBtn { id: outArrow; width: 22; size: 16; name: "expand_more"; tip: L.t("audio.pick_output"); onClicked: ub.deviceMenu(outArrow, false) }
        }
        Row {
            spacing: 0
            IconBtn { name: app.encryptOn ? "lock" : "lock_open"; active: app.encryptOn; tint: Theme.text
                      tip: app.encryptOn ? L.t1("crypto.on_tip", app.sendKeyName) : L.t("crypto.off_tip"); onClicked: app.toggleEncrypt() }
            IconBtn {
                width: 22; size: 16; name: "expand_more"; tip: L.t("crypto.choose")
                onClicked: {
                    var p = mapToItem(null, 0, 0), items = [{ text: L.t("crypto.send_with"), header: true }]
                    for (var i = 0; i < app.cryptoKeys.length; i++)
                        items.push({ text: app.cryptoKeys[i].name, icon: "vpn_key", id: app.cryptoKeys[i].id, checked: app.encryptOn && app.cryptoKeys[i].active })
                    items.push({ sep: true }); items.push({ text: L.t("crypto.manage"), icon: "settings", id: "manage" })
                    Ui.menu.show(items, function (id) { if (id === "manage") Ui.dialogs.open("Settings", { page: 2 }); else app.setSendKey(id) }, p.x - 100, p.y - 40 - items.length * 34)
                }
            }
        }
        Rectangle { width: 1; height: 26; color: Theme.line }
        IconBtn { visible: app.updateAvailable !== "" || app.updatePending !== ""; name: "system_update"; active: true; tint: Theme.accent
                  tip: app.updatePending !== "" ? L.t1("update.pending", app.updatePending) : L.t1("update.available", app.updateAvailable)
                  onClicked: Ui.dialogs.open("Settings", { page: 7 }) }
        IconBtn { name: "settings"; tip: L.t("user.settings"); onClicked: Ui.dialogs.open("Settings", { page: 0 }) }
        IconBtn { visible: app.connected; name: "call_end"; tint: Theme.bad; tip: L.t("user.disconnect"); onClicked: app.disconnectNow() }
    }
}

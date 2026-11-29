pragma Singleton
import QtQuick

// Shared context menus for users and channels.
QtObject {
    function userMenu(u, px, py) {           // u: {session, name, me, srvMuted}
        if (!u || u.me) return
        var audio = app.userAudio(u.name)
        Ui.menu.show([
            { text: u.name, header: true },
            { text: L.t("menu.volume") + " (" + Math.round(audio.volume * 100) + "%)", icon: "volume_up", id: "vol" },
            { text: L.t("menu.local_mute"), icon: "volume_off", id: "lmute", checked: audio.muted },
            { text: L.t("menu.pm"), icon: "chat", id: "pm" },
            { sep: true },
            { text: u.srvMuted ? L.t("menu.srv_unmute") : L.t("menu.srv_mute"), icon: "mic_off", id: "smute" },
            { text: L.t("menu.move"), icon: "drive_file_move", id: "move" },
            { text: L.t("menu.kick"), icon: "gavel", id: "kick", danger: true },
            { text: L.t("menu.ban"), icon: "block", id: "ban", danger: true }
        ], function (id) {
            if (id === "vol") Ui.dialogs.open("Volume", { name: u.name, volume: audio.volume })
            else if (id === "lmute") app.setUserLocalMute(u.name, !audio.muted)
            else if (id === "pm") app.setChatTarget(u.session, u.name)
            else if (id === "smute") app.serverMute(u.session, !u.srvMuted)
            else if (id === "move") moveMenu(u, px, py)
            else if (id === "ban") Ui.dialogs.prompt(L.t("menu.ban"), L.t1("menu.kick_reason", u.name), "", function (r) { app.banUser(u.session, r) })
            else if (id === "kick") Ui.dialogs.prompt(L.t("menu.kick"), L.t1("menu.kick_reason", u.name), "",
                                      function (r) { app.kick(u.session, r) })
        }, px, py)
    }
    function moveMenu(u, px, py) {
        var items = [{ text: L.t("menu.move"), header: true }], list = app.channelList()
        for (var i = 0; i < list.length; i++) items.push({ text: list[i].name, icon: "tag", id: list[i].id })
        Ui.menu.show(items, function (cid) { app.moveUser(u.session, cid) }, px, py)
    }
    function channelMenu(c, px, py) {        // c: {id, name, root}
        Ui.menu.show([
            { text: c.name, header: true },
            { text: L.t("menu.join"), icon: "login", id: "join" },
            { sep: true },
            { text: L.t("menu.new_sub"), icon: "add", id: "new" },
            { text: L.t("menu.rename"), icon: "edit", id: "rename", disabled: c.root },
            { text: L.t("menu.delete"), icon: "delete", id: "del", danger: true, disabled: c.root }
        ], function (id) {
            if (id === "join") app.joinChannel(c.id)
            else if (id === "new") Ui.dialogs.prompt(L.t("menu.new_sub"), L.t("menu.channel_name"), "", function (r) { app.createChannel(c.id, r) })
            else if (id === "rename") Ui.dialogs.prompt(L.t("menu.rename"), L.t("menu.channel_name"), c.name, function (r) { app.renameChannel(c.id, r) })
            else if (id === "del") Ui.dialogs.confirm(L.t("menu.delete"), L.t1("menu.delete_q", c.name), function () { app.removeChannel(c.id) }, true)
        }, px, py)
    }
}

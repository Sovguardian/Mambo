import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

ApplicationWindow {
    id: win
    width: 1320; height: 840; minimumWidth: 1000; minimumHeight: 640
    visible: true
    color: Theme.bg0
    title: app.unread > 0 ? "(" + app.unread + ") Mambo" : "Mambo"

    Component.onCompleted: { Ui.window = win; Ui.menu = menu; Ui.dialogs = dialogs; app.startup() }
    onActiveChanged: { app.windowActive = active; if (active && app.page === "channel") app.markRead() }
    onActiveFocusItemChanged: app.typing = activeFocusItem !== null && activeFocusItem.hasOwnProperty("cursorPosition")
    onClosing: (close) => {
        if (S.get("ui.close_to_tray", false) && app.trayAvailable) { close.accepted = false; win.hide() }
        else app.shutdown()
    }

    ColumnLayout {
        anchors.fill: parent; spacing: 0
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 0
            Sidebar { Layout.fillHeight: true; Layout.preferredWidth: 280 }
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                Rectangle { anchors.fill: parent; color: Theme.bg1 }
                HomePage { anchors.fill: parent; visible: app.page === "home"; opacity: visible ? 1 : 0 }
                ChannelPage { anchors.fill: parent; visible: app.page === "channel" && app.connected }
                StatsPage { anchors.fill: parent; visible: app.page === "stats" }
                AchievementsPage { anchors.fill: parent; visible: app.page === "achievements" }
            }
        }
        UserBar { Layout.fillWidth: true; Layout.preferredHeight: 64 }
    }

    function openDialog(name, props) { dialogs.open(name, props || {}) }
    function closeDialogs() { dialogs.closeAll() }
    function showMenu() { menu.show([{ text: "Андрей", header: true }, { text: L.t("menu.volume") + " (100%)", icon: "volume_up", id: 1 }, { text: L.t("menu.local_mute"), icon: "volume_off", id: 2, checked: true }, { sep: true }, { text: L.t("menu.kick"), icon: "gavel", id: 3, danger: true }], function () {}, 500, 300) }

    PopMenu { id: menu }
    DialogHost { id: dialogs; anchors.fill: parent; z: 100 }
    Toasts { id: toasts; anchors.fill: parent; z: 200 }

    Connections {
        target: app
        function onToast(text, kind) { toasts.push(text, kind) }
        function onAchievementUnlocked(name, desc, icon, rarity) { toasts.pushAch(name, desc, icon, rarity) }
        function onCertChanged(hostport, oldFp, newFp) { dialogs.open("CertChanged", { hostport: hostport, oldFp: oldFp, newFp: newFp }) }
        function onNeedConnectDialog(host, port) { dialogs.open("Connect", { host: host, port: port }) }
        function onShowWhatsNew() { dialogs.open("WhatsNew", {}) }
        function onUpdateStaged(version) {
            dialogs.confirm(L.t("update.restart_title"), L.t1("update.restart_q", version) + (app.connected ? "\n\n" + L.t("update.restart_call") : ""),
                            function () { app.restartNow() })
        }
        function onShowRequested() { win.show(); win.raise(); win.requestActivate() }
    }
}

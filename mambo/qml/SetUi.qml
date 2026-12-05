import QtQuick
import QtQuick.Layouts

SPage {
    id: pg
    title: L.t("set.ui")
    readonly property var accents: ["#ff3b4e", "#ff8a3d", "#f5d142", "#35e08a", "#2ec5ff", "#8b6cff", "#ff4fd8"]
    function langIndex() { for (var i = 0; i < app.languages.length; i++) if (app.languages[i].code === S.get("ui.language", "ru")) return i; return 0 }

    SRow { label: L.t("ui.language"); Drop { width: 240; model: app.languages; textRole: "name"; currentIndex: pg.langIndex()
            onActivated: (i) => S.set("ui.language", app.languages[i].code) } }
    SRow { label: L.t("ui.accent")
        Row { spacing: 8
            Repeater { model: pg.accents
                delegate: Rectangle { width: 28; height: 28; radius: 3; color: modelData; border.width: S.get("ui.accent", "#ff3b4e") === modelData ? 3 : 0; border.color: "white"
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: S.set("ui.accent", modelData) } } } } }
    SRow { label: L.t("ui.anim"); hint: L.t("ui.anim_hint"); Check { checked: S.get("ui.animations", true); onToggled: (v) => S.set("ui.animations", v) } }
    SRow { label: L.t("ui.gpu"); hint: L.t("ui.gpu_hint"); Check { checked: S.get("ui.gpu", true); onToggled: (v) => S.set("ui.gpu", v) } }
    SRow { label: L.t("ui.sounds"); Check { checked: S.get("ui.sounds", true); onToggled: (v) => S.set("ui.sounds", v) } }
    SRow { label: L.t("ui.tray"); Check { checked: S.get("ui.close_to_tray", false); onToggled: (v) => S.set("ui.close_to_tray", v) } }
    SRow { label: L.t("ui.autostart"); Check { checked: S.get("ui.autostart", false); onToggled: (v) => S.set("ui.autostart", v) } }
    SRow { label: L.t("ui.protocol"); hint: L.t("ui.protocol_hint"); Check { checked: S.get("ui.protocol", false); onToggled: (v) => S.set("ui.protocol", v) } }
    SRow { visible: Qt.platform.os === "windows"; label: L.t("ui.console"); hint: L.t("ui.console_hint")
           Check { checked: S.get("ui.show_console", false); onToggled: (v) => S.set("ui.show_console", v) } }
    SRow { label: L.t("ui.reconnect"); Check { checked: S.get("ui.auto_reconnect", true); onToggled: (v) => S.set("ui.auto_reconnect", v) } }
    SRow { label: L.t("ui.autoconnect"); hint: L.t("ui.autoconnect_hint"); Check { checked: S.get("ui.autoconnect", false); onToggled: (v) => S.set("ui.autoconnect", v) } }
}

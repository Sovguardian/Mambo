import QtQuick
import QtQuick.Layouts

SPage {
    title: L.t("set.chat")
    SectionLabel { text: L.t("chat.s_embeds"); Layout.topMargin: 6; Layout.bottomMargin: 4 }
    SRow { label: L.t("embed.size"); hint: L.t("embed.size_hint")
        Seg { options: [{ v: "small", label: L.t("embed.small") }, { v: "medium", label: L.t("embed.medium") }, { v: "large", label: L.t("embed.large") }, { v: "origin", label: L.t("embed.origin") }]
              value: S.get("embed.size", "medium"); onPicked: (v) => S.set("embed.size", v) } }
    SRow { label: L.t("embed.autoload"); hint: L.t("embed.autoload_hint")
        Seg { options: [{ v: "off", label: L.t("embed.al_off") }, { v: "trusted", label: L.t("embed.al_trusted") }, { v: "all", label: L.t("embed.al_all") }]
              value: S.get("embed.autoload", "off"); onPicked: (v) => S.set("embed.autoload", v) } }
    SRow { label: L.t("embed.warn"); hint: L.t("embed.warn_hint"); Check { checked: S.get("embed.warn", true); onToggled: (v) => S.set("embed.warn", v) } }
    Item {
        Layout.fillWidth: true; implicitHeight: 190
        Column { anchors.fill: parent; spacing: 6
            Text { text: L.t("embed.trusted"); color: Theme.text; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.Medium }
            Text { text: L.t("embed.trusted_hint"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 11 }
            Rectangle { width: parent.width; height: 130; radius: 3; color: Theme.bg3; border.color: ta.activeFocus ? Theme.accent : Theme.line
                Flickable { anchors.fill: parent; anchors.margins: 8; clip: true; contentHeight: ta.contentHeight
                    TextEdit { id: ta; width: parent.width; color: Theme.text; font.family: "Consolas"; font.pixelSize: 12; selectByMouse: true; selectionColor: Theme.accent
                        text: (S.get("embed.trusted", null) || []).join("\n")
                        onEditingFinished: S.set("embed.trusted", text.split("\n").map(function (s) { return s.trim().toLowerCase() }).filter(function (s) { return s !== "" })) } } } }
    }
    SRow { label: L.t1("embed.cache", app.cacheMb); hint: L.t("embed.cache_hint")
        Btn { icon: "delete_sweep"; text: L.t("embed.clear"); onClicked: app.clearEmbedCache() } }

    SectionLabel { text: L.t("chat.s_notify"); Layout.topMargin: 18; Layout.bottomMargin: 4 }
    SRow { label: L.t("notify.chat")
        Seg { options: [{ v: "all", label: L.t("notify.all") }, { v: "mentions", label: L.t("notify.mentions") }, { v: "off", label: L.t("notify.off") }]
              value: S.get("notify.chat", "all"); onPicked: (v) => S.set("notify.chat", v) } }
    SRow { label: L.t("notify.sound"); Check { checked: S.get("notify.sound", true); onToggled: (v) => S.set("notify.sound", v) } }
    SRow { label: L.t("notify.tray"); hint: L.t("notify.tray_hint"); Check { checked: S.get("notify.tray", true); onToggled: (v) => S.set("notify.tray", v) } }
    SRow { label: L.t("notify.joinleave"); Check { checked: S.get("notify.joinleave", true); onToggled: (v) => S.set("notify.joinleave", v) } }
}

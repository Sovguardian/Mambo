import QtQuick
import QtQuick.Layouts

SPage {
    title: L.t("set.keys")
    Text { Layout.fillWidth: true; Layout.bottomMargin: 8; wrapMode: Text.Wrap; text: L.t("keys.note"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 12 }
    SRow { label: L.t("keys.ptt"); hint: L.t("keys.ptt_hint"); KeyCap { value: S.get("hotkeys.ptt", "") || ""; onCaptured: (v) => S.set("hotkeys.ptt", v || null) } }
    SRow { label: L.t("keys.ptm"); hint: L.t("keys.ptm_hint"); KeyCap { value: S.get("hotkeys.ptm", "") || ""; onCaptured: (v) => S.set("hotkeys.ptm", v || null) } }
    SRow { label: L.t("keys.mute"); KeyCap { value: S.get("hotkeys.mute", "") || ""; onCaptured: (v) => S.set("hotkeys.mute", v || null) } }
    SRow { label: L.t("keys.deafen"); KeyCap { value: S.get("hotkeys.deafen", "") || ""; onCaptured: (v) => S.set("hotkeys.deafen", v || null) } }
    SRow { label: L.t("keys.disconnect"); KeyCap { value: S.get("hotkeys.disconnect", "") || ""; onCaptured: (v) => S.set("hotkeys.disconnect", v || null) } }
}

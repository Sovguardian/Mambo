import QtQuick
import QtQuick.Layouts

SPage {
    title: L.t("set.security")
    SRow { label: L.t("security.keyring"); hint: app.keyring ? L.t("security.keyring_ok") : L.t("security.keyring_no")
        Icon { name: app.keyring ? "verified_user" : "warning"; size: 26; color: app.keyring ? Theme.good : Theme.warn } }
    SRow { label: L.t("security.cert"); hint: app.certHash !== "" ? "SHA-1  " + app.certHash : L.t("security.cert_none")
        Btn { icon: "autorenew"; text: L.t("security.cert_new")
              onClicked: Ui.dialogs.confirm(L.t("security.cert_new"), L.t("security.cert_warn"), function () { app.regenerateCert() }, true) } }
    SectionLabel { text: L.t("security.pinned"); Layout.topMargin: 16; Layout.bottomMargin: 4 }
    Text { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text3; font.family: Theme.font; font.pixelSize: 11; Layout.bottomMargin: 6; text: L.t("security.pinned_hint") }
    Repeater {
        model: app.trustedServers
        delegate: SRow { label: modelData.hostport; hint: modelData.fp
            IconBtn { name: "delete"; tint: Theme.bad; tip: L.t("security.forget"); onClicked: app.forgetServer(modelData.hostport) } }
    }
    Text { visible: app.trustedServers.length === 0; text: L.t("security.pinned_none"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 12 }
    SectionLabel { text: L.t("security.diag"); Layout.topMargin: 18; Layout.bottomMargin: 4 }
    SRow { label: L.t("security.diag_copy"); hint: app.logPath
        Row { spacing: 8; Btn { icon: "content_copy"; text: L.t("common.copy"); onClicked: app.copyText(app.diagnostics()) }
                          Btn { icon: "description"; text: L.t("security.open_log"); onClicked: app.openLog() } } }
}

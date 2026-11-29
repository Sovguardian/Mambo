import QtQuick
import QtQuick.Layouts

SPage {
    id: pg
    title: L.t("set.about")
    readonly property bool busy: app.updateState === "checking" || app.updateState === "downloading"
    readonly property string status: {
        if (app.updateState === "checking") return L.t("update.checking")
        if (app.updateState === "downloading") return L.t1("update.downloading", Math.round(app.updateProgress * 100))
        if (app.updatePending !== "") return L.t1("update.pending", app.updatePending)
        if (app.updateAvailable !== "") return L.t1("update.available", app.updateAvailable)
        if (app.updateErrorText !== "") return app.updateErrorText
        return app.updateChecked > 0 ? L.t("update.up_to_date") : "—"
    }

    RowLayout { Layout.fillWidth: true; spacing: 16
        Text { text: "Mambo " + app.version; color: Theme.text; font.family: Theme.font; font.pixelSize: 22; font.weight: Font.Black; font.letterSpacing: 2 }
        Item { Layout.fillWidth: true }
        Btn { icon: "new_releases"; text: L.t("wn.title"); onClicked: Ui.dialogs.open("WhatsNew", {}) } }
    Text { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text3; font.family: Theme.font; font.pixelSize: 12; Layout.topMargin: 6; text: L.t("about.text") }

    SectionLabel { text: L.t("update.section"); Layout.topMargin: 20; Layout.bottomMargin: 4 }
    SRow {
        label: L.t("update.status"); hint: pg.status + (app.updateChecked > 0 ? "\n" + L.t1("update.last_check", Qt.formatDateTime(new Date(app.updateChecked * 1000), "dd.MM HH:mm")) : "")
        Row { spacing: 8
            Btn { icon: "refresh"; text: L.t("update.check"); enabled: !pg.busy; onClicked: app.checkUpdates() }
            Btn { kind: "primary"; icon: "system_update"; text: L.t("update.now"); enabled: !pg.busy; onClicked: app.updateNow() } }
    }
    Rectangle {
        visible: pg.busy; Layout.fillWidth: true; height: 6; radius: 3; color: Theme.bg4
        Rectangle { height: parent.height; radius: 3; color: Theme.accent; width: app.updateProgress >= 0 ? parent.width * app.updateProgress : parent.width * 0.3
            SequentialAnimation on x { running: pg.busy && app.updateProgress < 0 && Theme.anim; loops: Animation.Infinite
                NumberAnimation { from: 0; to: 400; duration: 900 } } }
    }
    SRow { label: L.t("update.auto"); hint: L.t("update.auto_hint"); Check { checked: S.get("updates.auto", false); onToggled: (v) => S.set("updates.auto", v) } }
    SRow { label: L.t("update.repo"); hint: L.t("update.repo_hint")
        Field { width: 300; placeholder: "owner/name"; text: S.get("updates.repo", "") || ""; onEdited: S.set("updates.repo", text.trim()) } }
    SRow { label: L.t("update.token"); hint: app.updateTokenSet ? L.t("update.token_set") : L.t("update.token_hint")
        Row { spacing: 8
            Field { id: tok; width: 220; password: true; placeholder: app.updateTokenSet ? "••••••••" : "ghp_…"; onAccepted: { app.setUpdateToken(tok.text); tok.text = "" } }
            Btn { text: L.t("update.token_save"); enabled: tok.text !== ""; onClicked: { app.setUpdateToken(tok.text); tok.text = "" } }
            IconBtn { visible: app.updateTokenSet; name: "delete"; tint: Theme.bad; tip: L.t("update.token_clear"); onClicked: app.setUpdateToken("") } } }
    SRow { label: L.t("update.prerelease"); hint: L.t("update.prerelease_hint"); Check { checked: S.get("updates.prerelease", false); onToggled: (v) => S.set("updates.prerelease", v) } }

    Text { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text3; font.family: Theme.font; font.pixelSize: 12; Layout.topMargin: 22
           text: "Inter — SIL OFL 1.1  ·  Material Icons — Apache 2.0  ·  HRTF/Opus/RNNoise/PyQt6/pymumble-rev" }
}

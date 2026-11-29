import QtQuick
import QtQuick.Layouts

SPage {
    title: L.t("set.emoji")
    Text { Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text3; font.family: Theme.font; font.pixelSize: 12; Layout.bottomMargin: 10; text: L.t("emoji.intro") }
    RowLayout { spacing: 8; Layout.bottomMargin: 14
        Btn { kind: "primary"; icon: "folder_zip"; text: L.t("emoji.import_zip"); onClicked: { var f = app.pickFile("Emoji pack (*.zip)"); if (f !== "") app.importPack(f) } }
        Btn { icon: "folder_open"; text: L.t("emoji.import_dir"); onClicked: { var f = app.pickFolder(); if (f !== "") app.importPack(f) } }
        Btn { kind: "ghost"; icon: "open_in_new"; text: L.t("emoji.open_dir"); onClicked: app.openPacksFolder() } }
    SectionLabel { text: L.t("emoji.priority"); Layout.bottomMargin: 6 }
    Repeater {
        model: app.packList
        delegate: Item {
            Layout.fillWidth: true; implicitHeight: 96
            Cut { anchors.fill: parent; fill: Theme.bg2; stroke: modelData.enabled ? Theme.line : Theme.bg4; cut: 10; opacity: modelData.enabled ? 1 : 0.6 }
            Rectangle { x: 1; y: 1; width: 34; height: 2; color: Theme.accent; visible: index === 0 && modelData.enabled }
            Text { x: 16; y: 12; text: "#" + (index + 1); color: Theme.accent; font.family: "Consolas"; font.pixelSize: 14; font.weight: Font.Bold }
            Column { x: 52; y: 10; spacing: 2; width: parent.width - 260
                Text { text: modelData.name; color: Theme.text; font.family: Theme.font; font.pixelSize: 14; font.weight: Font.Bold; elide: Text.ElideRight; width: parent.width }
                Text { text: L.t1("emoji.count", modelData.count) + (modelData.author ? "  ·  " + modelData.author : "") + (modelData.version ? "  ·  v" + modelData.version : "")
                       color: Theme.text3; font.family: Theme.font; font.pixelSize: 11 }
                Text { visible: modelData.conflicts > 0; text: L.t1("emoji.conflicts", modelData.conflicts); color: Theme.warn; font.family: Theme.font; font.pixelSize: 11 } }
            Row { x: 52; y: 52; spacing: 8
                Repeater { model: modelData.preview
                    delegate: AnimatedImage { height: 30; width: implicitHeight > 0 ? Math.min(60, 30 * implicitWidth / implicitHeight) : 30; source: modelData
                                              fillMode: Image.PreserveAspectFit; paused: true; asynchronous: true } } }
            Row { anchors { right: parent.right; rightMargin: 14; top: parent.top; topMargin: 14 } spacing: 2
                IconBtn { name: "arrow_upward"; tip: L.t("emoji.up"); enabled: index > 0; onClicked: app.movePack(modelData.id, -1) }
                IconBtn { name: "arrow_downward"; tip: L.t("emoji.down"); enabled: index < app.packList.length - 1; onClicked: app.movePack(modelData.id, 1) }
                IconBtn { name: "delete"; tint: Theme.bad; tip: L.t("common.delete")
                          onClicked: Ui.dialogs.confirm(L.t("common.delete"), L.t1("emoji.delete_q", modelData.name), function () { app.removePack(modelData.id) }, true) } }
            Check { anchors { right: parent.right; rightMargin: 16; bottom: parent.bottom; bottomMargin: 12 }
                    checked: modelData.enabled; onToggled: (v) => app.setPackEnabled(modelData.id, v) }
        }
    }
    Text { visible: app.packList.length === 0; text: L.t("emoji.no_packs"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 13 }
}

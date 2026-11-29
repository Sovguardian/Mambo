import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

DialogFrame {
    id: d
    dialogWidth: 820; dialogHeight: 700
    title: L.t("wn.title")
    property string version: ""          // "" = the newest changelog that is not newer than the running version
    property string mode: "view"         // view | list
    property var info: ({})
    property var index: []
    function load(v) { info = app.whatsNew(v || "") }
    Component.onCompleted: { load(version); index = app.changelogList() }

    ColumnLayout {
        anchors.fill: parent; spacing: 12

        // ---------------- one changelog ----------------
        Flickable {
            id: fl
            visible: d.mode === "view"
            Layout.fillWidth: true; Layout.fillHeight: true
            contentWidth: width; contentHeight: col.implicitHeight
            clip: true; boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { width: 8; contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Theme.lineHi } background: Item {} }
            Column {
                id: col
                width: fl.width - 14; spacing: 14
                Item {   // banner: absent, missing or broken -> takes no space at all
                    width: parent.width
                    height: ban.status === Image.Ready && ban.implicitWidth > 0 ? Math.min(280, width * ban.implicitHeight / ban.implicitWidth) : 0
                    visible: height > 0; clip: true
                    AnimatedImage { id: ban; anchors.fill: parent; source: d.info.banner || ""; fillMode: Image.PreserveAspectCrop; asynchronous: true; smooth: true }
                }
                Row { spacing: 10; visible: !!d.info.version
                    Rectangle { height: 22; width: vt.implicitWidth + 16; radius: 3; color: Theme.accent
                        Text { id: vt; anchors.centerIn: parent; text: "v" + d.info.version; color: "white"; font.family: "Consolas"; font.pixelSize: 12; font.weight: Font.Bold } }
                    Rectangle { visible: !!d.info.is_current; height: 22; width: ct.implicitWidth + 16; radius: 3; color: Theme.accentDim; border.color: Theme.accent
                        Text { id: ct; anchors.centerIn: parent; text: L.t("wn.current"); color: Theme.accent; font.family: Theme.font; font.pixelSize: 11; font.weight: Font.DemiBold } } }
                Text {
                    width: parent.width; visible: !!d.info.html
                    text: "<style>a { color: " + Theme.link + "; text-decoration: none; }</style>" + (d.info.html || ""); textFormat: Text.RichText; wrapMode: Text.Wrap
                    color: Theme.text2; linkColor: Theme.link; font.family: Theme.font; font.pixelSize: 14
                    onLinkActivated: (link) => app.openUrl(link)
                    MouseArea { anchors.fill: parent; acceptedButtons: Qt.NoButton; cursorShape: parent.hoveredLink ? Qt.PointingHandCursor : Qt.ArrowCursor }
                }
                Text { visible: !d.info.html; text: L.t("wn.empty"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 13 }
            }
        }

        // ---------------- list of all changelogs ----------------
        ColumnLayout {
            visible: d.mode === "list"
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 10
            Btn { kind: "ghost"; icon: "arrow_back"; text: L.t("wn.back"); onClicked: d.mode = "view" }
            ListView {
                id: lv
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 6; model: d.index
                ScrollBar.vertical: ScrollBar { width: 8; contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Theme.lineHi } background: Item {} }
                delegate: Item {
                    width: lv.width - 14; height: 56
                    Cut { anchors.fill: parent; fill: ma.containsMouse ? Theme.bg3 : Theme.bg2; stroke: modelData.is_current ? Theme.accent : Theme.line; cut: 10 }
                    Rectangle { x: 14; anchors.verticalCenter: parent.verticalCenter; height: 24; width: lv2.implicitWidth + 18; radius: 3; color: Theme.bg4
                        Text { id: lv2; anchors.centerIn: parent; text: "v" + modelData.version; color: Theme.text; font.family: "Consolas"; font.pixelSize: 12; font.weight: Font.Bold } }
                    Text { x: 100; width: parent.width - 260; anchors.verticalCenter: parent.verticalCenter; text: modelData.title; elide: Text.ElideRight
                           color: Theme.text; font.family: Theme.font; font.pixelSize: 14; font.weight: Font.DemiBold }
                    Row { anchors { right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter } spacing: 8
                        Text { visible: modelData.is_current; text: L.t("wn.current"); color: Theme.accent; font.family: Theme.font; font.pixelSize: 11; font.weight: Font.DemiBold }
                        Text { visible: modelData.skipped; text: L.t("wn.skipped_tag"); color: Theme.warn; font.family: Theme.font; font.pixelSize: 11; font.weight: Font.DemiBold }
                        Icon { name: "chevron_right"; size: 20; color: Theme.text3 } }
                    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: { d.version = modelData.version; d.load(modelData.version); d.mode = "view"; fl.contentY = 0 } }
                }
                Text { visible: lv.count === 0; anchors.centerIn: parent; text: L.t("wn.empty"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 13 }
            }
        }

        // ---------------- footer ----------------
        RowLayout {
            Layout.fillWidth: true; spacing: 16
            Text {
                id: skip
                visible: d.mode === "view" && (d.info.skipped || 0) > 0
                text: L.t1("wn.skipped", d.info.skipped || 0) + (d.info.skipped_list ? "  (" + d.info.skipped_list.join(", ") + ")" : "")
                color: skm.containsMouse ? Theme.accent : Theme.text3; font.family: Theme.font; font.pixelSize: 12; font.underline: skm.containsMouse
                MouseArea { id: skm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: d.mode = "list" }
            }
            Item { Layout.fillWidth: true }
            Text { visible: d.mode === "view" && d.index.length > 0; text: L.t("wn.all"); color: alm.containsMouse ? Theme.accent : Theme.text2
                   font.family: Theme.font; font.pixelSize: 12; font.underline: alm.containsMouse
                   MouseArea { id: alm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: d.mode = "list" } }
            Btn { kind: "primary"; text: L.t("wn.close"); onClicked: d.done(null) }
        }
    }
}

import QtQuick
import QtQuick.Layouts

Item {
    id: page
    property bool voiceCollapsed: S.get("ui.voice_collapsed", false)
    readonly property real autoH: Math.min(page.height * 0.46, Math.max(130, strip.wanted))
    readonly property real voiceH: voiceCollapsed ? 78 : Math.max(96, Math.min(page.height * 0.7, S.get("ui.voice_h", 0) > 0 ? S.get("ui.voice_h", 0) : autoH))

    ColumnLayout {
        anchors.fill: parent; spacing: 0

        // header
        Item {
            Layout.fillWidth: true; Layout.preferredHeight: 74
            Rectangle { anchors.fill: parent; color: Theme.bg1 }
            Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 1; color: Theme.line }
            Rectangle { x: 0; y: 0; width: 4; height: parent.height; color: Theme.accent }
            Row {
                anchors { left: parent.left; leftMargin: 28; verticalCenter: parent.verticalCenter } spacing: 14
                Icon { name: "graphic_eq"; size: 30; color: Theme.accent; anchors.verticalCenter: parent.verticalCenter }
                Column {
                    anchors.verticalCenter: parent.verticalCenter; spacing: 2
                    Text { text: app.channelName || "—"; color: Theme.text; font.family: Theme.font; font.pixelSize: 24; font.weight: Font.Bold
                           font.capitalization: Font.AllUppercase; font.letterSpacing: 2 }
                    Text { text: L.t1("page.in_channel", app.speakersModel.count) + "  ·  " + app.serverLabel
                                 + (app.rtt >= 0 ? "  ·  " + Math.round(app.rtt) + " ms" : "")
                           color: Theme.text3; font.family: Theme.font; font.pixelSize: 12 }
                }
            }
            Row {
                anchors { right: parent.right; rightMargin: 18; verticalCenter: parent.verticalCenter } spacing: 4
                IconBtn { name: page.voiceCollapsed ? "unfold_more" : "unfold_less"; tip: page.voiceCollapsed ? L.t("page.expand_voice") : L.t("page.collapse_voice")
                          onClicked: S.set("ui.voice_collapsed", !page.voiceCollapsed) }
                IconBtn { name: "more_vert"; tip: L.t("page.tools")
                          onClicked: { var p = mapToItem(null, 0, height)
                              Ui.menu.show([{ text: L.t("page.tools"), header: true },
                                  { text: L.t("page.register"), icon: "how_to_reg", id: "reg" },
                                  { text: L.t("tools.title"), icon: "admin_panel_settings", id: "tools" },
                                  { text: L.t("page.copy_server"), icon: "content_copy", id: "copy" },
                                  { sep: true }, { text: L.t("user.disconnect"), icon: "call_end", id: "dc", danger: true }],
                                  function (id) { if (id === "tools") Ui.dialogs.open("Tools", {}); else if (id === "reg") app.registerSelf(); else if (id === "copy") app.copyText("mumble://" + app.serverLabel + "/"); else app.disconnectNow() },
                                  p.x - 200, p.y) } }
            }
        }

        VoiceStrip { id: strip; Layout.fillWidth: true; Layout.preferredHeight: page.voiceH; collapsed: page.voiceCollapsed
                     Behavior on Layout.preferredHeight { NumberAnimation { duration: Theme.dur(180); easing.type: Easing.OutCubic } } }

        Item {   // resize handle
            visible: !page.voiceCollapsed
            Layout.fillWidth: true; Layout.preferredHeight: 8
            Rectangle { anchors.centerIn: parent; width: 44; height: 3; radius: 1; color: hma.containsMouse || hma.pressed ? Theme.accent : Theme.lineHi }
            MouseArea {
                id: hma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.SizeVerCursor
                property real startY; property real startH
                onPressed: (m) => { startY = mapToItem(page, m.x, m.y).y; startH = strip.height }
                onPositionChanged: (m) => { if (pressed) S.set("ui.voice_h", Math.round(startH + mapToItem(page, m.x, m.y).y - startY)) }
                onDoubleClicked: S.set("ui.voice_h", 0)
            }
        }
        ChatView { Layout.fillWidth: true; Layout.fillHeight: true }
    }
}

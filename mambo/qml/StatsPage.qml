import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Flickable {
    id: pg
    contentWidth: width; contentHeight: col.implicitHeight + 70
    clip: true; boundsBehavior: Flickable.StopAtBounds
    property int days: S.get("ui.stats_days", 7)
    property var d: ({ totals: {}, chart: [], people: [], channels: [], servers: [], emoji: [], calls: 0, longest_call: 0, streak: 0, best_streak: 0 })
    function refresh() { d = app.statsSummary(days) }
    function dur(sec) {
        sec = Math.round(sec || 0)
        var h = Math.floor(sec / 3600), m = Math.floor(sec % 3600 / 60)
        return h > 0 ? h + " " + L.t("stats.h") + " " + m + " " + L.t("stats.m") : m > 0 ? m + " " + L.t("stats.m") : sec + " " + L.t("stats.s")
    }
    function tot(k) { return d.totals[k] || 0 }
    onVisibleChanged: if (visible) refresh()
    onDaysChanged: refresh()
    Timer { interval: 5000; running: pg.visible; repeat: true; onTriggered: pg.refresh() }
    ScrollBar.vertical: ScrollBar { width: 8; contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Theme.lineHi } background: Item {} }

    component Kpi: Item {
        id: k
        property string label
        property string value
        property string sub
        property string icon
        width: 210; height: 92
        Cut { anchors.fill: parent; fill: Theme.bg2; stroke: Theme.line; cut: 12 }
        Rectangle { x: 1; y: 1; width: 30; height: 2; color: Theme.accent }
        Icon { x: 14; y: 14; name: k.icon; size: 18; color: Theme.accent }
        Text { x: 40; y: 15; text: k.label; color: Theme.text3; font.family: Theme.font; font.pixelSize: 10; font.weight: Font.DemiBold; font.letterSpacing: 1; font.capitalization: Font.AllUppercase }
        Text { x: 14; y: 38; text: k.value; color: Theme.text; font.family: Theme.font; font.pixelSize: 22; font.weight: Font.Black }
        Text { x: 14; y: 68; text: k.sub; color: Theme.text3; font.family: Theme.font; font.pixelSize: 11 }
    }
    component TopList: Item {
        id: tl
        property string title
        property var rows: []          // [{name, v, label}]
        Layout.fillWidth: true; implicitHeight: 40 + Math.max(1, rows.length) * 30
        Cut { anchors.fill: parent; fill: Theme.bg2; stroke: Theme.line; cut: 12 }
        Text { x: 18; y: 14; text: tl.title; color: Theme.text; font.family: Theme.font; font.pixelSize: 12; font.weight: Font.Bold; font.letterSpacing: 1; font.capitalization: Font.AllUppercase }
        Column { x: 18; y: 42; width: parent.width - 36; spacing: 6
            Repeater { model: tl.rows
                delegate: Item { width: parent.width; height: 24
                    readonly property real topV: tl.rows.length ? tl.rows[0].v : 1
                    Rectangle { anchors { left: parent.left; verticalCenter: parent.verticalCenter } height: 22; radius: 2; color: Theme.accentDim; width: Math.max(4, parent.width * (modelData.v / Math.max(1, topV))) }
                    Text { x: 8; anchors.verticalCenter: parent.verticalCenter; text: modelData.name; color: Theme.text; font.family: Theme.font; font.pixelSize: 12; width: parent.width - 110; elide: Text.ElideRight }
                    Text { anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter } text: modelData.label; color: Theme.text2; font.family: Theme.font; font.pixelSize: 12 } } }
            Text { visible: tl.rows.length === 0; text: L.t("stats.no_data"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 12 } }
    }

    ColumnLayout {
        id: col
        x: Math.max(32, (pg.width - 1000) / 2); y: 34; width: Math.min(1000, pg.width - 64); spacing: 20

        RowLayout { Layout.fillWidth: true; spacing: 12
            Rectangle { width: 5; height: 34; color: Theme.accent }
            Text { text: L.t("nav.stats"); color: Theme.text; font.family: Theme.font; font.pixelSize: 34; font.weight: Font.Black; font.letterSpacing: 2; font.capitalization: Font.AllUppercase }
            Item { Layout.fillWidth: true }
            Seg { options: [{ v: 7, label: L.t("stats.d7") }, { v: 30, label: L.t("stats.d30") }, { v: 0, label: L.t("stats.all") }]; value: pg.days; onPicked: (v) => S.set("ui.stats_days", v) } }
        RowLayout { Layout.fillWidth: true; spacing: 14
            Check { checked: S.get("stats.enabled", true); text: L.t("stats.enabled"); onToggled: (v) => S.set("stats.enabled", v) }
            Text { Layout.fillWidth: true; text: L.t("stats.local"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 11; wrapMode: Text.Wrap }
            Btn { kind: "ghost"; icon: "delete_sweep"; text: L.t("stats.clear"); onClicked: Ui.dialogs.confirm(L.t("stats.clear"), L.t("stats.clear_q"), function () { app.clearStats(); pg.refresh() }, true) } }

        Flow { Layout.fillWidth: true; spacing: 12
            Kpi { icon: "headset_mic"; label: L.t("stats.voice"); value: pg.dur(pg.tot("voice_seconds")); sub: L.t1("stats.in_calls", pg.dur(pg.tot("call_seconds"))) }
            Kpi { icon: "mic"; label: L.t("stats.talk"); value: pg.dur(pg.tot("talk_seconds")); sub: L.t1("stats.listen", pg.dur(pg.tot("listen_seconds"))) }
            Kpi { icon: "call"; label: L.t("stats.calls"); value: String(pg.d.calls); sub: L.t1("stats.longest", pg.dur(pg.d.longest_call)) }
            Kpi { icon: "local_fire_department"; label: L.t("stats.streak"); value: pg.d.streak + " " + L.t("stats.days_short"); sub: L.t1("stats.best", pg.d.best_streak) }
            Kpi { icon: "chat"; label: L.t("stats.messages"); value: String(Math.round(pg.tot("msg_sent"))); sub: L.t1("stats.received", Math.round(pg.tot("msg_recv"))) }
            Kpi { icon: "emoji_emotions"; label: L.t("stats.emoji"); value: String(pg.d.emoji.reduce(function (a, e) { return a + e.count }, 0)); sub: L.t1("stats.links", Math.round(pg.tot("links"))) }
            Kpi { icon: "lock"; label: L.t("stats.encrypted"); value: pg.dur(pg.tot("enc_voice_seconds")); sub: L.t1("stats.enc_msgs", Math.round(pg.tot("enc_msgs"))) } }

        // daily chart
        Item {
            Layout.fillWidth: true; implicitHeight: 220
            Cut { anchors.fill: parent; fill: Theme.bg2; stroke: Theme.line; cut: 14 }
            Text { x: 18; y: 14; text: L.t("stats.chart"); color: Theme.text; font.family: Theme.font; font.pixelSize: 12; font.weight: Font.Bold; font.letterSpacing: 1; font.capitalization: Font.AllUppercase }
            Row { x: 18; y: 16; anchors.right: parent.right; anchors.rightMargin: 18; layoutDirection: Qt.RightToLeft; spacing: 14
                Row { spacing: 6; Rectangle { width: 10; height: 10; color: Theme.accent; anchors.verticalCenter: parent.verticalCenter } Text { text: L.t("stats.talk"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 11 } }
                Row { spacing: 6; Rectangle { width: 10; height: 10; color: Theme.accentMid; anchors.verticalCenter: parent.verticalCenter } Text { text: L.t("stats.voice"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 11 } } }
            Item {
                id: plot
                x: 18; y: 46; width: parent.width - 36; height: parent.height - 76
                readonly property real maxV: Math.max(60, Math.max.apply(null, pg.d.chart.map(function (c) { return c.voice }).concat([1])))
                Row {
                    anchors.fill: parent; spacing: 3
                    Repeater {
                        model: pg.d.chart
                        delegate: Item {
                            width: Math.max(2, (plot.width - (pg.d.chart.length - 1) * 3) / Math.max(1, pg.d.chart.length)); height: plot.height
                            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: Math.max(modelData.voice > 0 ? 3 : 0, (parent.height - 18) * modelData.voice / plot.maxV); color: Theme.accentMid
                                Behavior on height { NumberAnimation { duration: Theme.dur(300); easing.type: Easing.OutCubic } } }
                            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: Math.max(modelData.talk > 0 ? 3 : 0, (parent.height - 18) * modelData.talk / plot.maxV); color: Theme.accent
                                Behavior on height { NumberAnimation { duration: Theme.dur(300); easing.type: Easing.OutCubic } } }
                            Text { visible: pg.d.chart.length <= 14 || index % 5 === 0; anchors { bottom: parent.bottom; bottomMargin: -16; horizontalCenter: parent.horizontalCenter }
                                   text: modelData.day; color: Theme.text3; font.family: Theme.font; font.pixelSize: 9 }
                            MouseArea { id: bma; anchors.fill: parent; hoverEnabled: true }
                            Tip { visible: bma.containsMouse; text: modelData.day + "\n" + L.t("stats.voice") + ": " + pg.dur(modelData.voice) + "\n" + L.t("stats.talk") + ": " + pg.dur(modelData.talk) }
                        }
                    }
                }
            }
        }

        GridLayout { Layout.fillWidth: true; columns: pg.width > 900 ? 2 : 1; columnSpacing: 14; rowSpacing: 14
            TopList { title: L.t("stats.people"); rows: pg.d.people.map(function (p) { return { name: p.name, v: p.seconds, label: pg.dur(p.seconds) } }) }
            TopList { title: L.t("stats.channels"); rows: pg.d.channels.map(function (p) { return { name: p.name, v: p.seconds, label: pg.dur(p.seconds) } }) }
            TopList { title: L.t("stats.servers"); rows: pg.d.servers.map(function (p) { return { name: p.name, v: p.seconds, label: pg.dur(p.seconds) } }) }
            TopList { title: L.t("stats.top_emoji"); rows: pg.d.emoji.map(function (p) { return { name: ":" + p.name + ":", v: p.count, label: String(p.count) } }) }
        }
    }
}

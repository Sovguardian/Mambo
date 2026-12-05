import QtQuick
import QtQuick.Layouts

SPage {
    id: pg
    title: L.t("set.audio")
    readonly property var ins: Ui.withSaved(app.audioInputs, S.get("audio.input_device", null))
    readonly property var outs: Ui.withSaved(app.audioOutputs, S.get("audio.output_device", null))
    Component.onCompleted: app.refreshDevices()
    function idx(list, cur) { var i = list.indexOf(cur); return i < 0 ? 0 : i + 1 }

    SRow { label: L.t("audio.input"); Drop { width: 300; model: ["—  " + L.t("common.default")].concat(pg.ins)
            currentIndex: pg.idx(pg.ins, S.get("audio.input_device", null))
            onActivated: (i) => S.set("audio.input_device", i === 0 ? null : pg.ins[i - 1]) } }
    SRow { label: L.t("audio.output"); Drop { width: 300; model: ["—  " + L.t("common.default")].concat(pg.outs)
            currentIndex: pg.idx(pg.outs, S.get("audio.output_device", null))
            onActivated: (i) => S.set("audio.output_device", i === 0 ? null : pg.outs[i - 1]) } }
    SRow { label: L.t("audio.test"); hint: L.t("audio.test_hint")
        Row { spacing: 8
            Btn { icon: app.testing ? "stop" : "mic"; text: app.testing ? L.t("common.stop") : L.t("audio.test_mic"); kind: app.testing ? "danger" : "secondary"; onClicked: app.micTest(!app.testing) }
            Btn { icon: "volume_up"; text: L.t("audio.test_spk"); onClicked: app.speakerTest() } } }
    SRow { label: L.t("audio.level")
        Item { width: 300; height: 14
            Rectangle { anchors.fill: parent; color: Theme.bg4; radius: 2 }
            Rectangle { height: parent.height; radius: 2; width: parent.width * Math.min(1, app.micLevel); color: app.micLevel > 0.85 ? Theme.bad : Theme.good }
            Rectangle { visible: S.get("audio.vad_enabled", false); x: parent.width * Math.min(1, S.get("audio.vad_threshold", 0.015) * 32768 / 8000); width: 2; height: parent.height; color: "white" } } }
    SRow { label: L.t("audio.in_vol")
        Row { spacing: 12; Slide { width: 220; from: 0; to: 2; step: 0.05; value: S.get("audio.input_volume", 1); onMoved: (v) => S.set("audio.input_volume", v) }
              Text { width: 48; text: Math.round(S.get("audio.input_volume", 1) * 100) + "%"; color: Theme.text; font.family: "Consolas"; font.pixelSize: 13 } } }
    SRow { label: L.t("audio.out_vol")
        Row { spacing: 12; Slide { width: 220; from: 0; to: 2; step: 0.05; value: S.get("audio.output_volume", 1); onMoved: (v) => S.set("audio.output_volume", v) }
              Text { width: 48; text: Math.round(S.get("audio.output_volume", 1) * 100) + "%"; color: Theme.text; font.family: "Consolas"; font.pixelSize: 13 } } }
    SRow { label: L.t("audio.vad"); hint: L.t("audio.vad_hint"); Check { checked: S.get("audio.vad_enabled", false); onToggled: (v) => S.set("audio.vad_enabled", v) } }
    SRow { label: L.t("audio.vad_thr"); enabled: S.get("audio.vad_enabled", false)
        Slide { width: 260; from: 0; to: 0.2; step: 0.001; value: S.get("audio.vad_threshold", 0.015); onMoved: (v) => S.set("audio.vad_threshold", v) } }
    SRow { label: L.t("audio.ns"); hint: L.t("audio.ns_hint"); Check { checked: S.get("audio.noise_suppression", true); onToggled: (v) => S.set("audio.noise_suppression", v) } }
    SRow { label: L.t("audio.ns_level"); enabled: S.get("audio.noise_suppression", true)
        Seg { options: [{ v: 1, label: "1" }, { v: 2, label: "2" }, { v: 3, label: "3" }]; value: S.get("audio.noise_suppression_level", 3); onPicked: (v) => S.set("audio.noise_suppression_level", v) } }
    SRow { label: L.t("audio.agc"); Check { checked: S.get("audio.agc", false); onToggled: (v) => S.set("audio.agc", v) } }
    SRow { label: L.t("audio.bitrate"); hint: L.t("audio.bitrate_hint")
        Row { spacing: 12; Slide { width: 220; from: 16000; to: 128000; step: 2000; value: S.get("audio.bitrate", 40000); onMoved: (v) => S.set("audio.bitrate", v) }
              Text { width: 70; text: Math.round(S.get("audio.bitrate", 40000) / 1000) + " kbps"; color: Theme.text; font.family: "Consolas"; font.pixelSize: 13 } } }
}

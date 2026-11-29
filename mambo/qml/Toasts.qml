import QtQuick

Item {
    id: t
    function push(text, kind) { list.append({ msg: text, kind: kind || "info", born: Date.now() }) }
    function pushAch(name, desc, icon, rarity) { ach.append({ aname: name, adesc: desc, aicon: icon, arar: rarity, born: Date.now() }) }
    function rarityColor(r) { return r === "legendary" ? "#ffb02e" : r === "epic" ? "#b06cff" : r === "rare" ? "#4aa8ff" : "#9a9aa6" }
    ListModel { id: list }
    ListModel { id: ach }
    Column {
        anchors { right: parent.right; top: parent.top; margins: 20 }
        spacing: 10
        Repeater {
            model: ach
            delegate: Item {
                width: 380; height: 88; opacity: 0; x: 60
                Component.onCompleted: { opacity = 1; x = 0 }
                Behavior on opacity { NumberAnimation { duration: Theme.dur(220) } }
                Behavior on x { NumberAnimation { duration: Theme.dur(260); easing.type: Easing.OutCubic } }
                Timer { interval: 6500; running: true; onTriggered: { parent.opacity = 0; rma.start() } }
                Timer { id: rma; interval: Theme.dur(240) + 10; onTriggered: { for (var i = 0; i < ach.count; i++) if (ach.get(i).born === born) { ach.remove(i); break } } }
                Cut { anchors.fill: parent; fill: Theme.bg2; stroke: t.rarityColor(arar); strokeWidth: 2; cut: 14 }
                Rectangle { x: 14; y: 14; width: 60; height: 60; radius: 3; color: Qt.rgba(1, 1, 1, 0.06); border.color: t.rarityColor(arar)
                    Icon { anchors.centerIn: parent; name: aicon; size: 34; color: t.rarityColor(arar) } }
                Column { x: 88; y: 12; width: parent.width - 104; spacing: 2
                    Text { text: L.t("ach.unlocked"); color: t.rarityColor(arar); font.family: Theme.font; font.pixelSize: 10; font.weight: Font.Bold; font.letterSpacing: 1.5; font.capitalization: Font.AllUppercase }
                    Text { width: parent.width; text: aname; elide: Text.ElideRight; color: Theme.text; font.family: Theme.font; font.pixelSize: 16; font.weight: Font.Black }
                    Text { width: parent.width; text: adesc; elide: Text.ElideRight; color: Theme.text2; font.family: Theme.font; font.pixelSize: 12 } }
            }
        }
    }
    Column {
        anchors { right: parent.right; bottom: parent.bottom; margins: 20 }
        spacing: 8
        Repeater {
            model: list
            delegate: Item {
                width: 340; height: card.height
                opacity: 0
                Component.onCompleted: opacity = 1
                Behavior on opacity { NumberAnimation { duration: Theme.dur(160) } }
                Timer { interval: 4200; running: true; onTriggered: { parent.opacity = 0; rm.start() } }
                Timer { id: rm; interval: Theme.dur(200) + 10; onTriggered: { for (var i = 0; i < list.count; i++) if (list.get(i).born === born) { list.remove(i); break } } }
                Cut {
                    id: card
                    width: parent.width; height: txt.implicitHeight + 24; cut: 8
                    fill: Theme.bg3; stroke: Theme.lineHi
                    Rectangle { width: 3; height: parent.height - 10; y: 5; x: 0
                        color: kind === "error" ? Theme.bad : kind === "warn" ? Theme.warn : kind === "ok" ? Theme.good : Theme.accent }
                    Text {
                        id: txt; x: 16; width: parent.width - 36; anchors.verticalCenter: parent.verticalCenter
                        text: msg; wrapMode: Text.Wrap; color: Theme.text; font.family: Theme.font; font.pixelSize: 13
                    }
                }
                MouseArea { anchors.fill: parent; onClicked: parent.opacity = 0 }
            }
        }
    }
}

import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Flickable {
    id: pg
    contentWidth: width; contentHeight: col.implicitHeight + 70
    clip: true; boundsBehavior: Flickable.StopAtBounds
    function rc(r) { return r === "legendary" ? "#ffb02e" : r === "epic" ? "#b06cff" : r === "rare" ? "#4aa8ff" : "#9a9aa6" }
    ScrollBar.vertical: ScrollBar { width: 8; contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Theme.lineHi } background: Item {} }

    ColumnLayout {
        id: col
        x: Math.max(32, (pg.width - 1000) / 2); y: 34; width: Math.min(1000, pg.width - 64); spacing: 20
        RowLayout { Layout.fillWidth: true; spacing: 12
            Rectangle { width: 5; height: 34; color: Theme.accent }
            Text { text: L.t("nav.achievements"); color: Theme.text; font.family: Theme.font; font.pixelSize: 34; font.weight: Font.Black; font.letterSpacing: 2; font.capitalization: Font.AllUppercase }
            Item { Layout.fillWidth: true }
            Text { text: app.achievementsDone + " / " + app.achievementsTotal; color: Theme.text2; font.family: "Consolas"; font.pixelSize: 20; font.weight: Font.Bold } }
        Rectangle { visible: app.achievementsTotal > 0; Layout.fillWidth: true; height: 6; radius: 3; color: Theme.bg4
            Rectangle { height: parent.height; radius: 3; color: Theme.accent; width: parent.width * app.achievementsDone / Math.max(1, app.achievementsTotal)
                        Behavior on width { NumberAnimation { duration: Theme.dur(400); easing.type: Easing.OutCubic } } } }
        Flow {
            Layout.fillWidth: true; spacing: 12
            Repeater {
                model: app.achievementList
                delegate: Item {
                    width: Math.floor((col.width - 12) / 2); height: 96
                    opacity: modelData.unlocked ? 1 : 0.55
                    Cut { anchors.fill: parent; fill: modelData.unlocked ? Theme.bg2 : Theme.bg1; stroke: modelData.unlocked ? pg.rc(modelData.rarity) : Theme.line; strokeWidth: modelData.unlocked ? 2 : 1; cut: 14 }
                    Rectangle { x: 16; y: 18; width: 60; height: 60; radius: 3; color: Qt.rgba(1, 1, 1, 0.05); border.color: modelData.unlocked ? pg.rc(modelData.rarity) : Theme.lineHi
                        Icon { anchors.centerIn: parent; name: modelData.icon; size: 32; color: modelData.unlocked ? pg.rc(modelData.rarity) : Theme.text3 } }
                    Column { x: 92; y: 14; width: parent.width - 150; spacing: 3
                        Text { width: parent.width; text: modelData.name; elide: Text.ElideRight; color: Theme.text; font.family: Theme.font; font.pixelSize: 15; font.weight: Font.Black }
                        Text { width: parent.width; text: modelData.desc; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; color: Theme.text2; font.family: Theme.font; font.pixelSize: 12 }
                        Text { text: modelData.unlocked ? modelData.date : ""; color: Theme.text3; font.family: Theme.font; font.pixelSize: 10 } }
                    Text { anchors { right: parent.right; rightMargin: 20; top: parent.top; topMargin: 14 } text: L.t("ach.r_" + modelData.rarity); color: pg.rc(modelData.rarity)
                           font.family: Theme.font; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1.2; font.capitalization: Font.AllUppercase }
                    Icon { visible: !modelData.unlocked; anchors { right: parent.right; rightMargin: 18; bottom: parent.bottom; bottomMargin: 14 } name: "lock"; size: 18; color: Theme.text3 }
                }
            }
        }
        Text { visible: app.achievementsTotal === 0; text: L.t("ach.empty"); color: Theme.text3; font.family: Theme.font; font.pixelSize: 14; Layout.topMargin: 20 }
    }
}

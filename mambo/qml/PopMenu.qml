import QtQuick
import QtQuick.Controls.Basic

// items: [{text, icon, id, danger, checked, sep, header, disabled}]
Popup {
    id: m
    property var items: []
    property var cb: null
    parent: Overlay.overlay
    padding: 6
    modal: false
    focus: true
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    width: 244

    function show(list, callback, px, py, w) {
        items = list; cb = callback; width = w || 244
        x = Math.max(8, Math.min(px, Overlay.overlay.width - width - 8))
        open()
        y = Math.max(8, Math.min(py, Overlay.overlay.height - implicitHeight - 8))
    }
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.dur(110) } }
    background: Cut { fill: Theme.bg3; stroke: Theme.lineHi; cut: 8 }
    contentItem: Column {
        Repeater {
            model: m.items
            delegate: Item {
                width: m.width - 12
                height: modelData.sep ? 9 : 34
                Rectangle { visible: !!modelData.sep; anchors.centerIn: parent; width: parent.width - 8; height: 1; color: Theme.line }
                Text {
                    visible: !!modelData.header
                    anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter }
                    text: modelData.text || ""; color: Theme.text3; font.family: Theme.font; font.pixelSize: 11
                    font.weight: Font.DemiBold; font.capitalization: Font.AllUppercase; font.letterSpacing: 1
                }
                Rectangle {
                    visible: !modelData.sep && !modelData.header
                    anchors.fill: parent; radius: 3
                    color: ma.containsMouse && !modelData.disabled ? Theme.bg4 : "transparent"
                }
                Row {
                    visible: !modelData.sep && !modelData.header
                    anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter }
                    spacing: 10
                    opacity: modelData.disabled ? 0.4 : 1
                    Icon { name: modelData.icon || ""; size: 18; color: modelData.danger ? Theme.bad : Theme.text2
                           anchors.verticalCenter: parent.verticalCenter }
                    Text { text: modelData.text || ""; color: modelData.danger ? Theme.bad : Theme.text
                           width: Math.min(implicitWidth, m.width - 12 - 10 - 18 - 10 - 30); elide: Text.ElideRight
                           font.family: Theme.font; font.pixelSize: 13; anchors.verticalCenter: parent.verticalCenter }
                }
                Icon { visible: !!modelData.checked; name: "check"; size: 18; color: Theme.accent
                       anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter } }
                MouseArea {
                    id: ma; anchors.fill: parent; hoverEnabled: true
                    enabled: !modelData.sep && !modelData.header && !modelData.disabled
                    cursorShape: Qt.PointingHandCursor
                    onClicked: { m.close(); if (m.cb) m.cb(modelData.id) }
                }
            }
        }
    }
}

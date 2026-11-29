import QtQuick

// Segmented control. options: [{v: "x", label: "X"}]
Item {
    id: s
    property var options: []
    property var value
    signal picked(var v)
    implicitHeight: 34
    implicitWidth: row.implicitWidth
    Row {
        id: row
        spacing: 2
        Repeater {
            model: s.options
            delegate: Item {
                property bool on: modelData.v === s.value
                width: lbl.implicitWidth + 26; height: s.implicitHeight
                Rectangle {
                    anchors.fill: parent; radius: 3
                    color: on ? Theme.accentDim : (ma.containsMouse ? Theme.bg4 : Theme.bg3)
                    border.color: on ? Theme.accent : Theme.line
                    Behavior on color { ColorAnimation { duration: Theme.dur(120) } }
                }
                Text {
                    id: lbl; anchors.centerIn: parent; text: modelData.label
                    color: on ? Theme.text : Theme.text2
                    font.family: Theme.font; font.pixelSize: 12; font.weight: on ? Font.DemiBold : Font.Normal
                }
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: s.picked(modelData.v) }
            }
        }
    }
}

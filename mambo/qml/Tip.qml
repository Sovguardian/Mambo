import QtQuick
import QtQuick.Controls.Basic

ToolTip {
    id: tip
    delay: 450
    padding: 8
    contentItem: Text {
        text: tip.text
        color: Theme.text
        font.family: Theme.font
        font.pixelSize: 12
        wrapMode: Text.Wrap
    }
    background: Rectangle { color: Theme.bg4; border.color: Theme.lineHi; radius: 3 }
}

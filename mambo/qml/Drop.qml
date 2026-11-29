import QtQuick
import QtQuick.Controls.Basic

ComboBox {
    id: c
    implicitHeight: 38
    implicitWidth: 240
    font.family: Theme.font
    font.pixelSize: 13
    background: Rectangle {
        radius: 3; color: Theme.bg3
        border.color: c.activeFocus || c.popup.visible ? Theme.accent : Theme.line
    }
    contentItem: Text {
        leftPadding: 12; rightPadding: 34
        text: c.displayText; color: Theme.text; font: c.font
        verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
    }
    indicator: Icon { name: "expand_more"; size: 20; x: c.width - width - 8; y: (c.height - height) / 2 }
    delegate: ItemDelegate {
        width: c.width; height: 34
        contentItem: Text { text: modelData !== undefined ? modelData : model[c.textRole]; color: Theme.text; font: c.font
                            verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
        background: Rectangle { color: highlighted || hovered ? Theme.bg4 : "transparent" }
        highlighted: c.highlightedIndex === index
    }
    popup: Popup {
        y: c.height + 2; width: c.width; padding: 1
        implicitHeight: Math.min(contentItem.implicitHeight + 2, 260)
        contentItem: ListView {
            clip: true; implicitHeight: contentHeight
            model: c.popup.visible ? c.delegateModel : null
            currentIndex: c.highlightedIndex
        }
        background: Rectangle { color: Theme.bg3; border.color: Theme.lineHi; radius: 3 }
    }
}

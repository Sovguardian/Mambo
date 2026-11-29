import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Scrollable settings page with a title.
Flickable {
    id: p
    property string title
    default property alias items: col.data
    contentWidth: width; contentHeight: col.implicitHeight + 40
    clip: true; boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { width: 8; contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Theme.lineHi } background: Item {} }
    ColumnLayout {
        id: col
        x: 4; y: 4; width: p.width - 24; spacing: 0
        Text { text: p.title; color: Theme.text; font.family: Theme.font; font.pixelSize: 20; font.weight: Font.Bold; Layout.bottomMargin: 10 }
    }
}

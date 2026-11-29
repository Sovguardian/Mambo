import QtQuick

Text {
    property string name
    property int size: 20
    text: name
    color: Theme.text2
    font.family: "Material Icons"
    font.pixelSize: size
    horizontalAlignment: Text.AlignHCenter
    verticalAlignment: Text.AlignVCenter
    width: size
    height: size
}

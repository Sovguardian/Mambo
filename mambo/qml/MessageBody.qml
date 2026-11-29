import QtQuick

// Message text: words, links and emoji laid out in one flow. Emoji are fitted to the line height.
Flow {
    id: body
    property var tokens: []
    property bool jumbo: false
    readonly property int lineH: jumbo ? 52 : 22
    spacing: 0

    Repeater {
        model: body.tokens
        delegate: Item {
            id: tk
            readonly property var d: modelData
            readonly property bool isEmoji: d.t === "emoji" && !d.missing
            width: d.t === "nl" ? body.width : (isEmoji ? img.width : Math.min(txt.implicitWidth, body.width))
            height: d.t === "nl" ? 0 : body.lineH

            Text {
                id: txt
                visible: d.t !== "nl" && !tk.isEmoji
                width: tk.width; height: parent.height
                text: d.t === "emoji" ? ":" + d.name + ":" : (d.text || "")
                textFormat: Text.PlainText
                elide: Text.ElideRight
                verticalAlignment: Text.AlignVCenter
                color: d.t === "link" ? Theme.link : (d.missing ? "#ff5a5a" : Theme.text)
                font.family: Theme.font; font.pixelSize: 14
                font.underline: d.t === "link" && ma.containsMouse
            }
            AnimatedImage {
                id: img
                visible: tk.isEmoji
                source: tk.isEmoji ? d.path : ""
                height: body.lineH
                width: implicitHeight > 0 ? Math.min(height * 6, height * implicitWidth / implicitHeight) : height
                fillMode: Image.PreserveAspectFit
                smooth: true; mipmap: true; cache: true; asynchronous: true
                paused: !Window.active || !Theme.anim
            }
            MouseArea {
                id: ma
                anchors.fill: parent
                hoverEnabled: d.t === "link" || !!d.missing
                cursorShape: d.t === "link" ? Qt.PointingHandCursor : Qt.ArrowCursor
                onClicked: if (d.t === "link") app.openUrl(d.url)
            }
            Tip { visible: ma.containsMouse && !!d.missing; text: L.t("emoji.unknown") }
            Tip { visible: ma.containsMouse && d.t === "link"; text: d.url || "" }
        }
    }
}

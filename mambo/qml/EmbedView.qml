import QtQuick
import QtQuick.Layouts

// One link embed: placeholder with a download button -> consented fetch -> image / clip / card.
Item {
    id: e
    property var emb
    property string msgKey
    property int idx
    property int maxW: 500
    readonly property string sizeMode: S.get("embed.size", "medium")
    readonly property int maxH: ({ small: 150, medium: 260, large: 420, origin: 100000 })[sizeMode] || 260
    readonly property string st: emb ? emb.state : ""
    implicitWidth: ld.item ? ld.item.width : 0
    implicitHeight: ld.item ? ld.item.height + 6 : 0
    width: implicitWidth; height: implicitHeight

    function load() {
        if (S.get("embed.warn", true))
            Ui.dialogs.open("EmbedWarn", { domain: emb.domain, url: emb.url },
                            function (r) { app.embedLoad(e.msgKey, e.idx, r === "trust") })
        else app.embedLoad(e.msgKey, e.idx, false)
    }

    Loader {
        id: ld
        y: 6
        sourceComponent: e.st === "ready" ? (emb.kind === "image" ? imageC : emb.kind === "video" ? videoC : cardC)
                       : e.st === "hidden" ? hiddenC : promptC
    }

    // ----- placeholder: idle / loading / error -----
    Component {
        id: promptC
        Cut {
            width: Math.min(e.maxW, 400); height: 66; fill: Theme.bg2; stroke: Theme.line; cut: 10
            Rectangle { width: 3; height: parent.height - 14; y: 7; color: e.st === "error" ? Theme.bad : Theme.accent }
            Icon { x: 18; anchors.verticalCenter: parent.verticalCenter; size: 26
                   name: e.st === "error" ? "error_outline" : emb.hint === "video" ? "movie" : emb.hint === "image" ? "image" : "link"
                   color: e.st === "error" ? Theme.bad : Theme.text2 }
            Column {
                x: 58; width: parent.width - 58 - 130; anchors.verticalCenter: parent.verticalCenter; spacing: 2
                Text { width: parent.width; text: e.st === "error" ? emb.error : emb.domain; elide: Text.ElideRight
                       color: e.st === "error" ? Theme.bad : Theme.text; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                Text { width: parent.width; text: e.st === "loading" ? L.t("embed.loading") : emb.url; elide: Text.ElideMiddle
                       color: Theme.text3; font.family: Theme.font; font.pixelSize: 11 }
            }
            Btn {
                visible: e.st !== "loading"
                anchors { right: closeB.left; rightMargin: 6; verticalCenter: parent.verticalCenter }
                height: 32; kind: "primary"; icon: e.st === "error" ? "refresh" : "download"
                text: e.st === "error" ? L.t("embed.retry") : L.t("embed.load")
                onClicked: e.load()
            }
            Rectangle {
                visible: e.st === "loading"
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 3 } height: 2; color: Theme.bg4
                Rectangle { id: bar; width: 60; height: 2; color: Theme.accent
                    SequentialAnimation on x { running: e.st === "loading"; loops: Animation.Infinite
                        NumberAnimation { from: 0; to: 340; duration: 900 } } }
            }
            IconBtn { id: closeB; anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
                      width: 26; height: 26; size: 16; name: "close"; tip: L.t("embed.hide"); onClicked: app.embedHide(e.msgKey, e.idx) }
        }
    }

    Component {
        id: hiddenC
        Text {
            text: L.t("embed.hidden") ; color: Theme.text3; font.family: Theme.font; font.pixelSize: 12
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: e.load() }
        }
    }

    // ----- image / gif -----
    Component {
        id: imageC
        Item {
            id: box
            readonly property real nw: emb.w > 0 ? emb.w : (im.implicitWidth || 240)
            readonly property real nh: emb.h > 0 ? emb.h : (im.implicitHeight || 160)
            readonly property real sc: Math.min(1, e.maxH / nh, e.maxW / nw)
            width: Math.max(40, nw * sc); height: Math.max(30, nh * sc)
            AnimatedImage {
                id: im; anchors.fill: parent; source: emb.path; fillMode: Image.PreserveAspectFit
                smooth: true; mipmap: true; cache: false; asynchronous: true
                paused: !Window.active || !Theme.anim
            }
            Rectangle { anchors.fill: parent; color: "transparent"; border.color: Theme.line }
            MouseArea {
                id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                onClicked: Ui.dialogs.open("Lightbox", { source: emb.path, link: emb.url })
            }
            Row {
                visible: ma.containsMouse || tb.hovered
                anchors { right: parent.right; top: parent.top; margins: 6 } spacing: 2
                HoverHandler { id: tb }
                IconBtn { visible: emb.url !== ""; width: 28; height: 28; size: 16; name: "open_in_new"; tip: L.t("embed.open"); onClicked: app.openUrl(emb.url) }
                IconBtn { visible: emb.url !== ""; width: 28; height: 28; size: 16; name: "content_copy"; tip: L.t("embed.copy"); onClicked: app.copyText(emb.url) }
                IconBtn { width: 28; height: 28; size: 16; name: "close"; tip: L.t("embed.hide"); onClicked: app.embedHide(e.msgKey, e.idx) }
            }
        }
    }

    // ----- video -----
    Component {
        id: videoC
        Loader {
            id: vl
            source: "VideoEmbed.qml"
            onLoaded: { item.source = emb.path; item.maxW = e.maxW; item.maxH = e.maxH }
            width: item ? item.width : 300; height: item ? item.height : 40
            Text { visible: vl.status === Loader.Error; text: L.t("embed.no_video"); color: Theme.text3; font.pixelSize: 12 }
        }
    }

    // ----- link card (OpenGraph) -----
    Component {
        id: cardC
        Cut {
            id: card
            width: Math.min(e.maxW, 480)
            height: col.implicitHeight + 24
            fill: Theme.bg2; stroke: Theme.line; cut: 10
            Rectangle { width: 3; height: parent.height - 14; y: 7; color: Theme.accent }
            Column {
                id: col
                x: 18; y: 12; width: parent.width - 36; spacing: 5
                Text { text: emb.site; color: Theme.accent; font.family: Theme.font; font.pixelSize: 11; font.weight: Font.DemiBold
                       font.capitalization: Font.AllUppercase; font.letterSpacing: 1; elide: Text.ElideRight; width: parent.width }
                Text { visible: emb.title !== ""; text: emb.title; color: Theme.text; font.family: Theme.font; font.pixelSize: 14
                       font.weight: Font.DemiBold; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; width: parent.width }
                Text { visible: emb.desc !== ""; text: emb.desc; color: Theme.text2; font.family: Theme.font; font.pixelSize: 12
                       wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight; width: parent.width }
                AnimatedImage {
                    visible: emb.thumb !== ""; source: emb.thumb; width: parent.width
                    height: Math.min(e.maxH, implicitHeight > 0 ? width * implicitHeight / implicitWidth : 0)
                    fillMode: Image.PreserveAspectCrop; asynchronous: true; paused: true
                }
            }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: app.openUrl(emb.url) }
        }
    }
}

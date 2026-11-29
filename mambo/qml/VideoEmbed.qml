import QtQuick
import QtMultimedia

// Looping muted clip. Loaded through a Loader so a missing multimedia backend cannot break the chat.
Item {
    id: v
    property url source
    property int maxW: 480
    property int maxH: 260
    readonly property real ar: vo.sourceRect.height > 0 ? vo.sourceRect.width / vo.sourceRect.height : 16 / 9
    width: Math.min(maxW, maxH * ar)
    height: width / ar

    MediaPlayer {
        id: mp
        source: v.source
        loops: MediaPlayer.Infinite
        videoOutput: vo
        audioOutput: AudioOutput { id: audio; muted: true }
        Component.onCompleted: if (Theme.anim) play()
    }
    VideoOutput { id: vo; anchors.fill: parent; fillMode: VideoOutput.PreserveAspectFit }
    Rectangle { anchors.fill: parent; color: "transparent"; border.color: Theme.line }
    MouseArea {
        anchors.fill: parent; hoverEnabled: true
        onClicked: mp.playbackState === MediaPlayer.PlayingState ? mp.pause() : mp.play()
    }
    Row {
        anchors { right: parent.right; bottom: parent.bottom; margins: 6 }
        spacing: 4
        IconBtn { name: audio.muted ? "volume_off" : "volume_up"; onClicked: audio.muted = !audio.muted }
    }
}

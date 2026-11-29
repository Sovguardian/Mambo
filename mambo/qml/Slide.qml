import QtQuick

Item {
    id: s
    property real from: 0
    property real to: 1
    property real value: 0
    property real step: 0
    signal moved(real v)
    implicitHeight: 24; implicitWidth: 200
    readonly property real frac: Math.max(0, Math.min(1, (value - from) / (to - from)))
    Rectangle { id: track; anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter } height: 4; radius: 2; color: Theme.bg4 }
    Rectangle { anchors { left: track.left; verticalCenter: track.verticalCenter } height: 4; radius: 2; color: Theme.accent; width: track.width * s.frac }
    Rectangle {
        width: 14; height: 14; radius: 2; color: "white"; y: (s.height - height) / 2
        x: (s.width - width) * s.frac
        border.color: Theme.accent; border.width: ma.pressed ? 3 : 0
    }
    MouseArea {
        id: ma; anchors.fill: parent; cursorShape: Qt.PointingHandCursor
        function setFrom(mx) {
            var f = Math.max(0, Math.min(1, (mx - 7) / (s.width - 14)))
            var v = s.from + f * (s.to - s.from)
            if (s.step > 0) v = Math.round(v / s.step) * s.step
            s.moved(v)
        }
        onPressed: (m) => setFrom(m.x)
        onPositionChanged: (m) => { if (pressed) setFrom(m.x) }
    }
}

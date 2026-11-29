import QtQuick
import QtQuick.Shapes

// Rectangle with a cut (chamfered) corner.
Item {
    id: r
    property color fill: Theme.bg2
    property color stroke: "transparent"
    property real strokeWidth: 1
    property real cut: Theme.cut
    property bool cutTR: true
    property bool cutBL: false
    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            fillColor: r.fill
            strokeColor: r.stroke
            strokeWidth: r.stroke.a > 0 ? r.strokeWidth : 0
            startX: 0.5; startY: 0.5
            PathLine { x: r.width - (r.cutTR ? r.cut : 0) - 0.5; y: 0.5 }
            PathLine { x: r.width - 0.5; y: (r.cutTR ? r.cut : 0) + 0.5 }
            PathLine { x: r.width - 0.5; y: r.height - 0.5 }
            PathLine { x: (r.cutBL ? r.cut : 0) + 0.5; y: r.height - 0.5 }
            PathLine { x: 0.5; y: r.height - (r.cutBL ? r.cut : 0) - 0.5 }
            PathLine { x: 0.5; y: 0.5 }
        }
    }
}

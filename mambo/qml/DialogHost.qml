import QtQuick

Item {
    id: host
    property var stack: []         // [{name, props, cb}]
    visible: stack.length > 0
    focus: visible
    Keys.onEscapePressed: close(null)

    function open(name, props, cb) { stack = stack.concat([{ name: name, props: props || {}, cb: cb || null }]) }
    function close(result) {
        if (!stack.length) return
        var top = stack[stack.length - 1]
        stack = stack.slice(0, stack.length - 1)
        if (top.cb && result !== null && result !== undefined) top.cb(result)
    }
    function closeAll() { stack = [] }
    function prompt(title, label, initial, cb, okText) { open("Prompt", { title: title, label: label, text: initial || "", okText: okText || "" }, cb) }
    function confirm(title, text, cb, danger) { open("Confirm", { title: title, text: text, danger: !!danger }, cb) }

    Repeater {
        model: host.stack.length
        delegate: Item {
            id: layer
            anchors.fill: parent
            property var entry: host.stack[index]
            Rectangle {
                anchors.fill: parent; color: "#000000"; opacity: 0
                Component.onCompleted: opacity = 0.66
                Behavior on opacity { NumberAnimation { duration: Theme.dur(180) } }
                MouseArea { anchors.fill: parent; onClicked: if (index === host.stack.length - 1) host.close(null) }
            }
            Loader {
                id: ld
                anchors.centerIn: parent
                source: layer.entry ? layer.entry.name + "Dialog.qml" : ""
                onLoaded: {
                    for (var k in layer.entry.props) item[k] = layer.entry.props[k]
                    item.done.connect(function(r) { host.close(r === undefined ? null : r) })
                }
            }
        }
    }
}

pragma Singleton
import QtQuick

// Registry of window-level helpers (set by Main.qml)
QtObject {
    property var menu: null
    property var dialogs: null
    property var window: null

    // connected devices + the saved one even when it is unplugged (so the choice does not silently vanish)
    function withSaved(list, saved) {
        var r = list.slice()
        if (saved && r.indexOf(saved) < 0) r.push(saved)
        return r
    }
}

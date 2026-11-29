pragma Singleton
import QtQuick

// Registry of window-level helpers (set by Main.qml)
QtObject {
    property var menu: null
    property var dialogs: null
    property var window: null
}

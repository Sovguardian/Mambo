pragma Singleton
import QtQuick

QtObject {
    function get(key, def) { var r = app.settingsRev; return app.get(key, def) }
    function set(key, val) { app.set(key, val) }
}

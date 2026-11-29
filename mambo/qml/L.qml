pragma Singleton
import QtQuick

QtObject {
    function t(key) { var r = app.locRev; return app.translate(key) }
    function t1(key, a) { var r = app.locRev; return app.translate1(key, a) }
}

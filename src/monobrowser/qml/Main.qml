import QtQuick
import "chrome"

BrowserWindow {
    id: primaryWindow
    primary: true
    windowManager: windows

    WindowManager {
        id: windows
        primary: primaryWindow
    }

    AppMenuBar {
        windowManager: windows
    }
}

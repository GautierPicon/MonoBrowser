import QtQuick

BrowserWindow {
    id: primaryWindow
    primary: true
    windowManager: windows

    WindowManager {
        id: windows
        primary: primaryWindow
    }
}

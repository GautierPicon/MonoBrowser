import QtQuick
import QtQuick.Controls
import QtWebEngine

MenuBar {
    id: bar

    property var windowManager: null

    readonly property var target: bar.windowManager ? bar.windowManager.currentWindow() : null

    function editAction(action) {
        var view = bar.target ? bar.target.currentView : null
        if (view)
            view.triggerWebAction(action)
    }

    Menu {
        title: "MonoBrowser"

        MenuItem {
            text: "About MonoBrowser"
            enabled: bar.target !== null
            onTriggered: bar.target.openAbout("version")
        }
        MenuItem {
            text: "Settings"
            enabled: bar.target !== null
            onTriggered: bar.target.openAbout("settings")
        }
        MenuSeparator {}
        MenuItem {
            text: "Hide MonoBrowser"
            enabled: bar.target !== null && bar.target.bridge !== null
            onTriggered: bar.target.bridge.hideApp()
        }
        MenuItem {
            text: "Quit MonoBrowser"
            enabled: bar.windowManager !== null
            onTriggered: bar.windowManager.quit()
        }
    }

    Menu {
        title: "File"

        MenuItem {
            text: "New Tab"
            enabled: bar.target !== null
            onTriggered: bar.target.addTab()
        }
        MenuItem {
            text: "New Window"
            enabled: bar.windowManager !== null
            onTriggered: bar.windowManager.newWindow()
        }
        MenuItem {
            text: "New Private Window"
            enabled: bar.windowManager !== null
            onTriggered: bar.windowManager.newPrivateWindow()
        }
        MenuSeparator {}
        MenuItem {
            text: "Reopen Closed Tab"
            enabled: bar.target !== null && bar.target.closedCount > 0
            onTriggered: bar.target.reopenClosedTab()
        }
        MenuItem {
            text: "Move Tab to New Window"
            enabled: bar.target !== null && !bar.target.isPrivate
                     && bar.target.tabsModel.count > 1
            onTriggered: bar.target.detachCurrentTab()
        }
        MenuSeparator {}
        MenuItem {
            text: "Close Tab"
            enabled: bar.target !== null
            onTriggered: bar.target.closeTab(bar.target.currentIndex)
        }
    }

    Menu {
        title: "Edit"

        MenuItem {
            text: "Cut"
            enabled: bar.target !== null && bar.target.currentView !== null
            onTriggered: bar.editAction(WebEngineView.Cut)
        }
        MenuItem {
            text: "Copy"
            enabled: bar.target !== null && bar.target.currentView !== null
            onTriggered: bar.editAction(WebEngineView.Copy)
        }
        MenuItem {
            text: "Paste"
            enabled: bar.target !== null && bar.target.currentView !== null
            onTriggered: bar.editAction(WebEngineView.Paste)
        }
        MenuItem {
            text: "Select All"
            enabled: bar.target !== null && bar.target.currentView !== null
            onTriggered: bar.editAction(WebEngineView.SelectAll)
        }
    }

    Menu {
        title: "View"

        MenuItem {
            text: "Reload"
            enabled: bar.target !== null
            onTriggered: bar.target.tabsController.reloadCurrent()
        }
        MenuItem {
            text: "Reload Ignoring Cache"
            enabled: bar.target !== null
            onTriggered: bar.target.reloadIgnoringCache()
        }
        MenuSeparator {}
        MenuItem {
            text: bar.target !== null && bar.target.fullScreenActive
                  ? "Exit Full Screen" : "Enter Full Screen"
            checkable: true
            checked: bar.target !== null && bar.target.fullScreenActive
            enabled: bar.target !== null
            onTriggered: bar.target.toggleFullScreen()
        }
        MenuItem {
            text: "Zoom In"
            enabled: bar.target !== null
            onTriggered: bar.target.tabsController.zoomChange(0.1)
        }
        MenuItem {
            text: "Zoom Out"
            enabled: bar.target !== null
            onTriggered: bar.target.tabsController.zoomChange(-0.1)
        }
        MenuItem {
            text: "Actual Size"
            enabled: bar.target !== null
            onTriggered: bar.target.tabsController.zoomReset()
        }
        MenuSeparator {}
        MenuItem {
            text: bar.target !== null && bar.target.pipActive
                  ? "Exit Picture in Picture" : "Picture in Picture"
            enabled: bar.target !== null
            onTriggered: bar.target.togglePip()
        }
    }

    Menu {
        title: "History"

        MenuItem {
            text: "Show History"
            enabled: bar.target !== null
            onTriggered: bar.target.openAbout("history")
        }
    }

    Menu {
        title: "Bookmarks"

        MenuItem {
            text: "Show Bookmarks"
            enabled: bar.target !== null
            onTriggered: bar.target.openAbout("bookmarks")
        }
        MenuItem {
            text: "Add Bookmark"
            enabled: bar.target !== null && !bar.target.isPrivate
            onTriggered: bar.target.toggleBookmark()
        }
    }

    Menu {
        title: "Window"

        MenuItem {
            text: "Minimize"
            enabled: bar.target !== null
            onTriggered: bar.target.showMinimized()
        }
        MenuItem {
            text: "Zoom"
            enabled: bar.target !== null
            onTriggered: bar.target.toggleZoom()
        }
        MenuSeparator {}
        MenuItem {
            text: "Bring All to Front"
            enabled: bar.target !== null
            onTriggered: {
                if (bar.target)
                    bar.target.requestActivate()
            }
        }
    }

    Menu {
        title: "Help"

        MenuItem {
            text: "About MonoBrowser"
            enabled: bar.target !== null
            onTriggered: bar.target.openAbout("version")
        }
    }
}

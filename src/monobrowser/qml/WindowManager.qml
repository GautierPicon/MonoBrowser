pragma ComponentBehavior: Bound

import QtQuick

QtObject {
    id: windowManagerHost

    property var primary: null
    property var windows: []
    property var activeWindow: null

    readonly property Component windowComponent: Component {
        BrowserWindow {
            primary: false
            windowManager: windowManagerHost
            visible: true
        }
    }

    function activeChanged(window, active) {
        if (active) {
            windowManagerHost.activeWindow = window
            return
        }
        if (windowManagerHost.activeWindow === window)
            windowManagerHost.activeWindow = windowManagerHost.primary
    }

    function currentWindow() {
        return windowManagerHost.activeWindow || windowManagerHost.primary
    }

    function hasPrivateWindow() {
        if (windowManagerHost.primary && windowManagerHost.primary.isPrivate)
            return true
        for (var i = 0; i < windowManagerHost.windows.length; ++i) {
            if (windowManagerHost.windows[i] && windowManagerHost.windows[i].isPrivate)
                return true
        }
        return false
    }

    function privateWindowClosed() {
        Qt.callLater(function () {
            if (!windowManagerHost.hasPrivateWindow() && windowManagerHost.primary
                    && windowManagerHost.primary.bridge)
                windowManagerHost.primary.bridge.releasePrivateProfile()
        })
    }

    function newPrivateWindow() {
        var source = windowManagerHost.primary
        if (!source || !source.bridge || !source.bridge.privateProfile)
            return
        var win = windowManagerHost.windowComponent.createObject(null, {
            bridge: source.bridge,
            isPrivate: true,
            privateProfile: source.bridge.privateProfile,
            x: source.x + 24,
            y: source.y + 24,
            width: source.width,
            height: source.height,
            visible: true
        })
        if (!win)
            return
        var list = windowManagerHost.windows.slice()
        list.push(win)
        windowManagerHost.windows = list
    }

    function newWindow() {
        var source = windowManagerHost.primary
        if (!source || !source.bridge)
            return
        var win = windowManagerHost.windowComponent.createObject(null, {
            bridge: source.bridge,
            x: source.x + 24,
            y: source.y + 24,
            width: source.width,
            height: source.height,
            visible: true
        })
        if (!win)
            return
        var list = windowManagerHost.windows.slice()
        list.push(win)
        windowManagerHost.windows = list
    }

    function quit() {
        if (windowManagerHost.primary)
            windowManagerHost.primary.close()
        var list = windowManagerHost.windows.slice()
        for (var i = 0; i < list.length; ++i)
            list[i].close()
    }

    function detachTab(source, index, globalX, globalY) {
        if (source && source.isPrivate)
            return
        if (!source || index < 0 || index >= source.tabsModel.count)
            return
        if (source.tabsModel.count <= 1)
            return
        var view = source.viewAt(index)
        var seed = source.tabSeed(index)
        if (!view || !seed)
            return
        if (source.pip && source.pip.pipView === view)
            source.pip.exitPip()
        var win = windowManagerHost.windowComponent.createObject(null, {
            bridge: source.bridge,
            x: Math.round(globalX),
            y: Math.round(globalY),
            width: source.width,
            height: source.height,
            initialView: view,
            initialSeed: seed
        })
        if (!win)
            return
        var list = windowManagerHost.windows.slice()
        list.push(win)
        windowManagerHost.windows = list
        source.takeView(index)
    }

    function unregister(window) {
        var list = windowManagerHost.windows.slice()
        var index = list.indexOf(window)
        if (index >= 0) {
            list.splice(index, 1)
            windowManagerHost.windows = list
        }
        if (window && window.isPrivate)
            windowManagerHost.privateWindowClosed()
    }
}

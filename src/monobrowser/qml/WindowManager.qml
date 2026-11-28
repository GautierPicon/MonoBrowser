pragma ComponentBehavior: Bound

import QtQuick

QtObject {
    id: windowManagerHost

    property var primary: null
    property var windows: []

    readonly property Component windowComponent: Component {
        BrowserWindow {
            primary: false
            windowManager: windowManagerHost
            visible: true
        }
    }

    function detachTab(source, index, globalX, globalY) {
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
    }
}

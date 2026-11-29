import QtQuick
import QtWebEngine
import "chrome"
import "pip"
import "tabs"

Window {
    id: window
    width: 1200
    height: 800
    visible: true
    minimumWidth: 480
    minimumHeight: 320
    color: Theme.tabstripBg

    flags: Qt.Window | Qt.WindowTitleHint | Qt.WindowSystemMenuHint
         | Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint
         | Qt.ExpandedClientAreaHint | Qt.NoTitleBarBackgroundHint

    property var bridge: null
    property bool primary: false
    property var windowManager: null
    property var initialView: null
    property var initialSeed: null
    property bool isPrivate: false
    property var privateProfile: null

    property bool webFullScreen: false
    property bool windowFullScreen: false
    property var fullScreenView: null
    property int visibilityBeforeWindowFullScreen: Window.Windowed
    property int visibilityBeforeWebFullScreen: Window.Windowed

    readonly property bool fullScreenActive: visibility === Window.FullScreen
    readonly property bool chromeHidden: chrome.chromeHidden
    readonly property ListModel tabsModel: tabManager.tabsModel
    readonly property var views: tabManager.views
    readonly property int currentIndex: tabManager.currentIndex
    readonly property var currentView: tabManager.currentView
    readonly property bool canPip: pipController.canPip
    readonly property bool pipActive: pipController.pipView !== null
    readonly property int closedCount: tabManager.closedCount
    readonly property var tabsController: tabManager
    readonly property var pip: pipController

    signal ready()

    function addTab() { return tabManager.addTab() }
    function closeTab(index) { tabManager.closeTab(index) }
    function setCurrentIndex(index) { tabManager.setCurrentIndex(index) }
    function updateVisibility() { tabManager.updateVisibility() }
    function updateLifecycle(view) { tabManager.updateLifecycle(view) }
    function reopenClosedTab() { tabManager.reopenClosedTab() }
    function reloadIgnoringCache() { tabManager.reloadCurrent(true) }
    function openAbout(kind) { tabManager.openAbout(kind) }
    function toggleBookmark() { tabManager.toggleBookmark() }
    function togglePip() { pipController.togglePip() }

    function viewAt(index) { return tabManager.viewAt(index) }

    function tabSeed(index) {
        if (index < 0 || index >= tabManager.tabsModel.count)
            return null
        var item = tabManager.tabsModel.get(index)
        return { title: item.title, url: item.url, favicon: item.favicon }
    }

    function takeView(index) { tabManager.takeView(index) }

    function adopt(view, seed) { tabManager.adoptView(view, seed) }

    function detachTab(index) {
        if (window.isPrivate || !window.windowManager)
            return
        window.windowManager.detachTab(window, index, x + 40, y + 40)
    }

    function detachCurrentTab() { detachTab(tabManager.currentIndex) }

    function toggleZoom() {
        if (visibility === Window.Maximized || visibility === Window.FullScreen)
            showNormal()
        else
            showMaximized()
    }

    function refreshProgress() {
        if (tabManager.currentView)
            tabManager.updateProgress(tabManager.currentView)
        else
            chrome.loadingBar.visible = false
    }

    function applyVisibility(value) {
        if (value === Window.Maximized)
            showMaximized()
        else if (value === Window.FullScreen)
            showFullScreen()
        else
            showNormal()
    }

    function enterWindowFullScreen() {
        if (visibility === Window.FullScreen)
            return
        visibilityBeforeWindowFullScreen = visibility
        windowFullScreen = true
        chrome.chromeHidden = true
        showFullScreen()
    }

    function exitWindowFullScreen() {
        if (!windowFullScreen)
            return
        windowFullScreen = false
        applyVisibility(visibilityBeforeWindowFullScreen)
        chrome.chromeHidden = false
        chrome.permissionController.resume()
        refreshProgress()
    }

    function toggleFullScreen() {
        if (webFullScreen) {
            exitWebFullScreen(null, "action")
            return
        }
        if (visibility === Window.FullScreen)
            exitWindowFullScreen()
        else
            enterWindowFullScreen()
    }

    function handlePermissionRequest(permission) {
        if (chrome.permissionController)
            chrome.permissionController.requestPermission(permission)
    }

    function handleFullScreenRequest(view, request) {
        if (request.toggleOn) {
            if (view !== currentView || pipController.pipView !== null || webFullScreen) {
                request.reject()
                return
            }
            visibilityBeforeWebFullScreen = visibility
            webFullScreen = true
            fullScreenView = view
            if (visibility !== Window.FullScreen)
                showFullScreen()
            chrome.chromeHidden = true
            request.accept()
            return
        }
        exitWebFullScreen(view, "request")
        request.accept()
    }

    function exitWebFullScreen(view, source) {
        if (!webFullScreen || (view !== null && view !== fullScreenView))
            return
        var target = fullScreenView
        webFullScreen = false
        fullScreenView = null
        if (target) {
            if (source === "system")
                target.fullScreenCancelled()
            else if (source === "action")
                target.triggerWebAction(WebEngineView.ExitFullScreen)
        }
        applyVisibility(visibilityBeforeWebFullScreen)
        if (!windowFullScreen) {
            chrome.chromeHidden = false
            chrome.permissionController.resume()
            refreshProgress()
        }
    }

    BrowserChrome {
        id: chrome
        anchors.fill: parent
        tabModel: tabManager.tabsModel
        currentIndex: tabManager.currentIndex
        address: tabManager.address
        bridge: window.bridge
        windowRef: window
        isPrivate: window.isPrivate
        privateProfile: window.privateProfile
        canPip: window.canPip
        pipActive: pipController.pipView !== null
        swipeView: tabManager.currentView
        pipDetached: pipController.pipView !== null && pipController.pipView === tabManager.currentView
        pipSnapshot: pipController.pipSnapshot
        pipVideoFrac: pipController.pipVideoFrac
        onTabClicked: function (index) { tabManager.setCurrentIndex(index) }
        onFaviconError: function (index) { tabManager.setRole(index, "favicon", "") }
        onTabClosed: function (index) { tabManager.closeTab(index) }
        onTabMoved: function (from, to) { tabManager.moveTab(from, to) }
        onTabMuteToggled: function (index) { tabManager.toggleTabMute(index) }
        onTabDetachRequested: function (index, x, y) {
            if (window.windowManager)
                window.windowManager.detachTab(window, index, x, y)
        }
        onNewTabRequested: tabManager.addTab()
        onBackgroundPressed: window.startSystemMove()
        onBackgroundDoubleClicked: window.toggleZoom()
        onAddressSubmitted: function (text) { tabManager.navigate(text) }
        onBackRequested: if (window.currentView) window.currentView.goBack()
        onForwardRequested: if (window.currentView) window.currentView.goForward()
        onReloadRequested: tabManager.reloadCurrent()
        onReloadIgnoringCacheRequested: window.reloadIgnoringCache()
        onStopRequested: if (window.currentView) window.currentView.stop()
        onPipRequested: window.togglePip()
        onBookmarkRequested: window.toggleBookmark()
        onBookmarkActivated: function (url) { tabManager.navigate(url) }
        onPopupOpenRequested: function (index) { tabManager.openBlockedPopup(index) }
        onPopupHostAllowed: function (host) { tabManager.allowPopupHost(host) }
        onPopupsDismissed: tabManager.clearBlockedPopups()
    }

    readonly property var navBar: chrome.navBar
    readonly property var loadingBar: chrome.loadingBar
    readonly property var linkBar: chrome.linkBar
    readonly property var findBar: chrome.findBar
    readonly property var zoomHud: chrome.zoomHud
    readonly property var popupBar: chrome.popupBar
    readonly property Item contentArea: chrome.contentArea

    Shortcut { sequences: ["Ctrl+Q"]; onActivated: if (window.windowManager) window.windowManager.quit() }
    Shortcut { sequences: ["Ctrl+H"]; onActivated: if (window.bridge) window.bridge.hideApp() }
    Shortcut { sequences: ["Ctrl+T"]; onActivated: tabManager.addTab() }
    Shortcut {
        sequences: ["Ctrl+Shift+N"]
        onActivated: if (window.windowManager) window.windowManager.newPrivateWindow()
    }
    Shortcut { sequences: ["Ctrl+W"]; onActivated: tabManager.closeTab(tabManager.currentIndex) }
    Shortcut { sequences: ["Ctrl+L"]; onActivated: tabManager.focusAddress() }
    Shortcut { sequences: ["Ctrl+,"]; onActivated: tabManager.openAbout("settings") }
    Shortcut { sequences: ["Ctrl+R"]; onActivated: tabManager.reloadCurrent() }
    Shortcut { sequences: ["Ctrl+Shift+R"]; onActivated: window.reloadIgnoringCache() }
    Shortcut { sequences: ["Ctrl+Alt+Left"]; onActivated: tabManager.cycleTab(-1) }
    Shortcut { sequences: ["Ctrl+Alt+Right"]; onActivated: tabManager.cycleTab(1) }
    Shortcut { sequences: ["Ctrl+D"]; onActivated: tabManager.toggleBookmark() }
    Shortcut { sequences: ["Ctrl+Shift+B"]; onActivated: tabManager.openAbout("bookmarks") }
    Shortcut { sequences: ["Ctrl+Shift+P"]; onActivated: window.togglePip() }
    Shortcut { sequences: ["Ctrl+Shift+M"]; onActivated: tabManager.toggleTabMute(tabManager.currentIndex) }
    Shortcut {
        sequences: ["Escape"]
        onActivated: {
            if (window.popupBar.visible)
                tabManager.clearBlockedPopups()
            else if (chrome.permissionBar.visible)
                chrome.permissionController.decide(false, false)
            else if (window.findBar.visible)
                window.findBar.close()
            else if (window.webFullScreen)
                window.exitWebFullScreen(null, "action")
            else if (window.visibility === Window.FullScreen)
                window.toggleFullScreen()
            else if (window.currentView)
                window.currentView.stop()
        }
    }
    Shortcut { sequences: ["Ctrl+F"]; onActivated: window.findBar.toggle() }
    Shortcut { sequences: ["Ctrl+Meta+F", "F11"]; onActivated: window.toggleFullScreen() }
    Shortcut { sequences: ["Ctrl+Shift+["]; onActivated: tabManager.cycleTab(-1) }
    Shortcut { sequences: ["Ctrl+Shift+]"]; onActivated: tabManager.cycleTab(1) }
    Shortcut { sequences: ["Ctrl+Shift+T"]; onActivated: tabManager.reopenClosedTab() }
    Shortcut { sequences: ["Ctrl+=", "Ctrl++"]; onActivated: tabManager.zoomChange(0.1) }
    Shortcut { sequences: ["Ctrl+-"]; onActivated: tabManager.zoomChange(-0.1) }
    Shortcut { sequences: ["Ctrl+0"]; onActivated: tabManager.zoomReset() }

    Connections {
        target: window.bridge
        ignoreUnknownSignals: true
        function onThemeModeChanged() {
            Theme.mode = window.bridge.themeMode
            tabManager.reloadAboutPages()
        }
        function onAdblockEnabledChanged() {
            tabManager.syncAdblockCosmetic()
        }
        function onAdblockCosmeticChanged() {
            tabManager.syncAdblockCosmetic()
        }
    }

    Connections {
        target: Qt.styleHints
        function onColorSchemeChanged() { // qmllint disable missing-property
            if (window.bridge && window.bridge.themeMode === "system")
                tabManager.reloadAboutPages()
        }
    }

    PipWindow {
        id: pipWindowItem
        bridge: window.bridge
        onExitRequested: pipController.exitPip()
        onMinimizeRequested: pipController.exitPip()
        onCloseRequested: pipController.closePip()
        onBackToPageRequested: pipController.exitPip()
        onPlayPauseRequested: pipController.togglePipPlayback()
        onSeekRequested: function (ratio) { pipController.seekPip(ratio) }
    }

    PipController {
        id: pipController
        host: window
        pipWindow: pipWindowItem
    }

    TabManager {
        id: tabManager
        host: window
        controller: pipController
        closeWindowOnLastTab: !window.primary
    }

    onActiveChanged: {
        pipController.updatePipAvailability()
        if (window.windowManager)
            window.windowManager.activeChanged(window, active)
    }
    onVisibilityChanged: function (value) {
        if (webFullScreen && value !== Window.FullScreen)
            exitWebFullScreen(null, "system")
        else if (windowFullScreen && !webFullScreen && value !== Window.FullScreen) {
            windowFullScreen = false
            chrome.chromeHidden = false
            chrome.permissionController.resume()
            refreshProgress()
        }
    }
    onClosing: {
        pipController.exitPip()
        if (window.windowManager)
            window.windowManager.unregister(window)
        if (primary && !window.isPrivate)
            tabManager.saveSessionState()
    }

    Component.onCompleted: Qt.callLater(initialize)

    function initialize() {
        if (bridge)
            Theme.mode = bridge.themeMode
        tabManager.syncAdblockCosmetic()
        if (primary) {
            tabManager.restoreSessionOrNewTab()
        } else {
            if (initialView !== null)
                tabManager.adoptView(initialView, initialSeed)
            else
                tabManager.addTab()
            if (bridge)
                bridge.attachTitlebar(window)
        }
        ready()
    }
}

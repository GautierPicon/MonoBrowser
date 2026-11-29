import QtQuick
import QtQuick.Controls
import ".."

Item {
    id: root

    property ListModel tabModel: null
    property int currentIndex: -1
    property string address: ""
    property var bridge: null
    property var windowRef: null
    property bool isPrivate: false
    property var privateProfile: null
    property bool pipActive: false
    property bool pipDetached: false
    property bool canPip: false
    property bool chromeHidden: false
    property var pipSnapshot: null
    property rect pipVideoFrac: Qt.rect(0, 0, 1, 1)
    property var swipeView: null

    readonly property Item contentArea: contentAreaItem
    readonly property var navBar: navBarItem
    readonly property var loadingBar: loadingBarItem
    readonly property var linkBar: linkBarItem
    readonly property var findBar: findBarItem
    readonly property var zoomHud: zoomHudItem
    readonly property var permissionBar: permissionBarItem
    readonly property var permissionController: permissionControllerItem
    readonly property var popupBar: popupBarItem
    readonly property var bookmarkBar: bookmarkBarItem

    signal tabClicked(int index)
    signal tabClosed(int index)
    signal tabMoved(int from, int to)
    signal tabDetachRequested(int index, real x, real y)
    signal tabMuteToggled(int index)
    signal newTabRequested()
    signal backgroundPressed()
    signal backgroundDoubleClicked()
    signal addressSubmitted(string text)
    signal backRequested()
    signal forwardRequested()
    signal reloadRequested()
    signal reloadIgnoringCacheRequested()
    signal stopRequested()
    signal pipRequested()
    signal bookmarkRequested()
    signal bookmarkActivated(string url)
    signal faviconError(int index)
    signal popupOpenRequested(int index)
    signal popupHostAllowed(string host)
    signal popupsDismissed()

    Binding { target: tabstripRow; property: "visible"; when: root.chromeHidden; value: false }
    Binding { target: toolbarRow; property: "visible"; when: root.chromeHidden; value: false }
    Binding { target: loadingBarItem; property: "visible"; when: root.chromeHidden; value: false }
    Binding { target: findBarItem; property: "visible"; when: root.chromeHidden; value: false }
    Binding { target: linkBarItem; property: "visible"; when: root.chromeHidden; value: false }
    Binding { target: downloadCenterItem; property: "visible"; when: root.chromeHidden; value: false }
    Binding { target: permissionBarItem; property: "visible"; when: root.chromeHidden; value: false }
    Binding { target: popupBarItem; property: "visible"; when: root.chromeHidden; value: false }

    PermissionController {
        id: permissionControllerItem
        bridge: root.bridge
        bar: permissionBarItem
        isPrivate: root.isPrivate
    }

    Column {
        anchors.fill: parent
        spacing: 0

        Rectangle {
            id: tabstripRow
            width: parent.width
            height: 40
            color: Theme.tabstripBg

            Item {
                id: privateBadgeSlot
                anchors.right: appMenu.left
                anchors.rightMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                width: root.isPrivate ? privateBadge.implicitWidth : 0
                height: 20

                Rectangle {
                    id: privateBadge
                    anchors.centerIn: parent
                    visible: root.isPrivate
                    implicitWidth: privateLabel.implicitWidth + 14
                    implicitHeight: 20
                    width: implicitWidth
                    height: implicitHeight
                    radius: 10
                    color: Theme.urlbarBg
                    border.width: 1
                    border.color: Theme.border

                    Text {
                        id: privateLabel
                        anchors.centerIn: parent
                        text: "Private"
                        color: Theme.textActive
                        font.pixelSize: 11
                    }
                }
            }

            TabStrip {
                id: tabstrip
                anchors.left: parent.left
                anchors.leftMargin: 78
                anchors.right: privateBadgeSlot.left
                anchors.rightMargin: 4
                anchors.top: parent.top
                anchors.bottom: parent.bottom
                tabModel: root.tabModel
                currentIndex: root.currentIndex
                bridge: root.bridge
                windowRef: root.windowRef
                onTabClicked: function (index) { root.tabClicked(index) }
                onTabClosed: function (index) { root.tabClosed(index) }
                onTabMoved: function (from, to) { root.tabMoved(from, to) }
                onTabDetachRequested: function (index, x, y) { root.tabDetachRequested(index, x, y) }
                onTabMuteToggled: function (index) { root.tabMuteToggled(index) }
                onNewTabRequested: root.newTabRequested()
                onFaviconError: function (index) { root.faviconError(index) }
                onBackgroundPressed: root.backgroundPressed()
                onBackgroundDoubleClicked: root.backgroundDoubleClicked()
            }

            AppMenu {
                id: appMenu
                anchors.right: parent.right
                anchors.rightMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                windowRef: root.windowRef
                bridge: root.bridge
                pipActive: root.pipActive
            }
        }

        Rectangle {
            id: toolbarRow
            width: parent.width
            height: 38
            z: 1
            color: Theme.toolbarBg

            Toolbar {
                id: navBarItem
                anchors.fill: parent
                anchors.leftMargin: 6
                anchors.rightMargin: 6
                address: root.address
                bridge: root.bridge
                isPrivate: root.isPrivate
                canPip: root.canPip
                pipActive: root.pipActive
                onBackRequested: root.backRequested()
                onForwardRequested: root.forwardRequested()
                onReloadRequested: root.reloadRequested()
                onReloadIgnoringCacheRequested: root.reloadIgnoringCacheRequested()
                onStopRequested: root.stopRequested()
                onPipRequested: root.pipRequested()
                onBookmarkRequested: root.bookmarkRequested()
                onAddressSubmitted: function (text) { root.addressSubmitted(text) }
            }
        }

        ProgressBar {
            id: loadingBarItem
            visible: false
            z: 2
            width: parent.width
            implicitHeight: 3
            indeterminate: false
            from: 0
            to: 1
            background: Rectangle { color: "transparent" }
            contentItem: Rectangle {
                color: Theme.progress
                width: loadingBarItem.visualPosition * loadingBarItem.width
                height: 3
            }
        }

        BookmarkBar {
            id: bookmarkBarItem
            width: parent.width
            visible: !root.chromeHidden && bookmarkBarItem.count > 0
            bridge: root.bridge
            onActivated: function (url) { root.bookmarkActivated(url) }
        }

        Item {
            id: contentAreaItem
            width: parent.width
            height: parent.height
                    - (tabstripRow.visible ? tabstripRow.height : 0)
                    - (toolbarRow.visible ? toolbarRow.height : 0)
                    - (bookmarkBarItem.visible ? bookmarkBarItem.height : 0)
                    - (loadingBarItem.visible ? loadingBarItem.implicitHeight : 0)
            clip: true

            Item {
                anchors.fill: parent
                visible: root.pipDetached

                Image {
                    anchors.fill: parent
                    visible: root.pipSnapshot !== null && String(root.pipSnapshot) !== ""
                    source: root.pipSnapshot ? String(root.pipSnapshot) : ""
                    fillMode: Image.Stretch
                }

                Rectangle {
                    anchors.fill: parent
                    visible: root.pipSnapshot !== null && String(root.pipSnapshot) !== ""
                    color: "#40000000"
                }

                Rectangle {
                    x: parent.width * root.pipVideoFrac.x
                    y: parent.height * root.pipVideoFrac.y
                    width: Math.max(0, parent.width * root.pipVideoFrac.width)
                    height: Math.max(0, parent.height * root.pipVideoFrac.height)
                    color: "#000000"

                    IconImage {
                        anchors.centerIn: parent
                        visible: parent.width >= 90 && parent.height >= 56
                        bridge: root.bridge
                        iconName: "svg/pip/pip.svg"
                        color: "#FFFFFF"
                        size: 34
                    }
                }
            }

            HistorySwipe {
                anchors.fill: parent
                z: 50
                view: root.swipeView
                bridge: root.bridge
                swipeEnabled: !root.pipActive && root.swipeView !== null
            }

            FindBar {
                id: findBarItem
                anchors.top: parent.top
                anchors.topMargin: 10
                anchors.right: parent.right
                anchors.rightMargin: 12
                windowRef: root.windowRef
            }

            DownloadCenter {
                id: downloadCenterItem
                anchors.right: parent.right
                anchors.rightMargin: 12
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 12
                z: 70
                bridge: root.bridge
                privateProfile: root.privateProfile
            }

            Rectangle {
                id: zoomHudItem
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 36
                width: hudLabel.implicitWidth + 28
                height: 30
                radius: 15
                z: 60
                opacity: 0
                visible: opacity > 0
                color: Theme.menuBg
                border.width: 1
                border.color: Theme.menuBorder

                Behavior on opacity {
                    NumberAnimation { duration: 150 }
                }

                Text {
                    id: hudLabel
                    anchors.centerIn: parent
                    text: "100%"
                    font.pixelSize: 13
                    color: Theme.menuText
                }

                Timer {
                    id: hudTimer
                    interval: 1000
                    onTriggered: zoomHudItem.opacity = 0
                }

                function show(percent) {
                    hudLabel.text = percent + "%"
                    zoomHudItem.opacity = 1
                    hudTimer.restart()
                }
            }
        }
    }

    LinkBar {
        id: linkBarItem
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.leftMargin: 8
        anchors.bottomMargin: 8
    }

    PermissionBar {
        id: permissionBarItem
        isPrivate: root.isPrivate
        anchors.top: parent.top
        anchors.topMargin: 84
        anchors.right: parent.right
        anchors.rightMargin: 12
        onAllowRequested: function (always) { permissionControllerItem.decide(true, always) }
        onDenyRequested: permissionControllerItem.decide(false, false)
    }

    PopupBlockedBar {
        id: popupBarItem
        isPrivate: root.isPrivate
        anchors.top: permissionBarItem.visible ? permissionBarItem.bottom : parent.top
        anchors.topMargin: permissionBarItem.visible ? 6 : 84
        anchors.right: parent.right
        anchors.rightMargin: 12
        onOpenRequested: function (index) { root.popupOpenRequested(index) }
        onAllowRequested: function (host) { root.popupHostAllowed(host) }
        onDismissRequested: root.popupsDismissed()
    }
}

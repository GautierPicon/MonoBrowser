pragma ComponentBehavior: Bound

import QtQuick
import ".."

Rectangle {
    id: root

    property var bridge: null
    property var entries: []
    property var failedIcons: ({})

    readonly property int count: root.entries.length

    signal activated(string url)

    height: 30
    color: Theme.toolbarBg

    function iconFor(entry) {
        if (entry.icon && !root.failedIcons[entry.icon])
            return entry.icon
        if (entry.fallbackIcon && !root.failedIcons[entry.fallbackIcon])
            return entry.fallbackIcon
        return ""
    }

    function refresh() {
        root.entries = root.bridge ? root.bridge.bookmarkEntries() : []
    }

    onBridgeChanged: root.refresh()
    Component.onCompleted: root.refresh()

    Connections {
        target: root.bridge
        ignoreUnknownSignals: true

        function onBookmarksChanged() {
            root.refresh()
        }
    }

    Flickable {
        anchors.fill: parent
        anchors.bottomMargin: 1
        clip: true
        flickableDirection: Flickable.HorizontalFlick
        boundsBehavior: Flickable.StopAtBounds
        contentWidth: Math.max(row.implicitWidth, width)
        contentHeight: height

        Row {
            id: row
            anchors.verticalCenter: parent.verticalCenter
            spacing: 2

            Repeater {
                model: root.entries

                delegate: Item {
                    id: item
                    required property var modelData
                    property string iconSource: root.iconFor(item.modelData)

                    width: favicon.width + label.implicitWidth + 20
                    height: 24

                    Rectangle {
                        anchors.fill: parent
                        radius: 5
                        color: hover.hovered ? Theme.newtabHover : "transparent"
                    }

                    Image {
                        id: favicon
                        anchors.left: parent.left
                        anchors.leftMargin: 7
                        anchors.verticalCenter: parent.verticalCenter
                        width: 14
                        height: 14
                        sourceSize: Qt.size(28, 28)
                        fillMode: Image.PreserveAspectFit
                        source: item.iconSource

                        onStatusChanged: {
                            if (status !== Image.Error || source === "")
                                return
                            var failed = source
                            root.failedIcons[failed] = true
                            var next = root.iconFor(item.modelData)
                            item.iconSource = next !== failed ? next : ""
                        }
                    }

                    IconImage {
                        anchors.left: favicon.left
                        anchors.top: favicon.top
                        visible: favicon.status !== Image.Ready
                        bridge: root.bridge
                        iconName: "svg/globe.svg"
                        color: Theme.textInactive
                        size: 14
                    }

                    Text {
                        id: label
                        anchors.left: favicon.right
                        anchors.leftMargin: 5
                        anchors.right: parent.right
                        anchors.rightMargin: 7
                        anchors.verticalCenter: parent.verticalCenter
                        text: item.modelData.title
                        color: Theme.textActive
                        font.pixelSize: 11
                        elide: Text.ElideRight
                    }

                    HoverHandler {
                        id: hover
                        cursorShape: Qt.PointingHandCursor
                    }

                    TapHandler {
                        onTapped: root.activated(item.modelData.url)
                    }
                }
            }
        }
    }

    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 1
        color: Theme.menuBorder
    }
}

pragma ComponentBehavior: Bound

import QtQuick
import ".."

Rectangle {
    id: root

    property var entries: []
    property bool isPrivate: false

    signal openRequested(int index)
    signal allowRequested(string host)
    signal dismissRequested()

    visible: root.entries.length > 0
    width: Math.min(380, parent.width - 24)
    implicitHeight: 44 + Math.min(root.entries.length, 3) * 30
    z: 80
    radius: 10
    color: Theme.menuBg
    border.width: 1
    border.color: Theme.menuBorder

    component ActionButton: Rectangle {
        id: button

        property string label: ""

        signal tapped()

        implicitWidth: button.label === "Always" ? 58 : 46
        implicitHeight: 22
        radius: 6
        color: hover.hovered ? Theme.menuHover : "transparent"

        Text {
            anchors.centerIn: parent
            text: button.label
            font.pixelSize: 11
            color: Theme.menuText
        }

        HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
        TapHandler { onTapped: button.tapped() }
    }

    Column {
        anchors.fill: parent
        anchors.margins: 9
        spacing: 5

        Item {
            width: parent.width
            height: 22

            Text {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                text: root.entries.length + " pop-up"
                      + (root.entries.length === 1 ? "" : "s") + " blocked"
                font.pixelSize: 12
                font.weight: Font.Medium
                color: Theme.menuText
            }

            ActionButton {
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                label: "×"
                implicitWidth: 22
                onTapped: root.dismissRequested()
            }
        }

        ListView {
            width: parent.width
            height: Math.min(root.entries.length, 3) * 30
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            model: root.entries

            delegate: Row {
                id: popupRow
                required property int index
                required property string url
                required property string host

                width: ListView.view.width
                height: 28
                spacing: 6

                Text {
                    width: parent.width - 118
                    anchors.verticalCenter: parent.verticalCenter
                    text: rootUrl()
                    font.pixelSize: 11
                    color: Theme.menuTextDim
                    elide: Text.ElideMiddle

                    function rootUrl() {
                        var text = String(popupRow.url)
                        return text.replace(/^https?:\/\//, "").replace(/\/$/, "")
                    }
                }

                ActionButton {
                    anchors.verticalCenter: parent.verticalCenter
                    label: "Open"
                    onTapped: root.openRequested(popupRow.index)
                }

                ActionButton {
                    anchors.verticalCenter: parent.verticalCenter
                    visible: !root.isPrivate
                    label: "Always"
                    onTapped: root.allowRequested(popupRow.host)
                }
            }
        }
    }
}

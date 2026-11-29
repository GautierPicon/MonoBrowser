import QtQuick
import ".."

Rectangle {
    id: root

    property string origin: ""
    property string feature: ""
    property bool isPrivate: false

    readonly property string host: {
        var text = root.origin.replace(/^https?:\/\//, "").replace(/\/$/, "")
        return text === "" ? root.origin : text
    }

    signal allowRequested(bool always)
    signal denyRequested()

    width: Math.min(420, parent.width - 24)
    implicitHeight: 76
    visible: false
    z: 80
    radius: 10
    color: Theme.menuBg
    border.width: 1
    border.color: Theme.menuBorder

    function show(originText, featureText) {
        root.origin = originText
        root.feature = featureText
        root.visible = true
    }

    function hide() {
        root.visible = false
    }

    component ActionButton: Rectangle {
        id: button

        property string label: ""

        signal tapped()

        implicitWidth: label === "Always allow" ? 100 : 72
        implicitHeight: 28
        radius: 7
        color: hover.hovered ? Theme.menuHover : "transparent"

        Text {
            anchors.centerIn: parent
            text: button.label
            font.pixelSize: 12
            font.weight: button.label === "Allow" ? Font.Medium : Font.Normal
            color: Theme.menuText
        }

        HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
        TapHandler { onTapped: button.tapped() }
    }

    Column {
        anchors.fill: parent
        anchors.margins: 10
        spacing: 8

        Text {
            width: parent.width
            text: root.host + " wants to use your " + root.feature + "."
            font.pixelSize: 13
            font.weight: Font.Medium
            color: Theme.menuText
            elide: Text.ElideRight
        }

        Row {
            spacing: 6

            ActionButton {
                label: "Allow"
                onTapped: root.allowRequested(false)
            }
            ActionButton {
                label: "Deny"
                onTapped: root.denyRequested()
            }
            ActionButton {
                visible: !root.isPrivate
                label: "Always allow"
                onTapped: root.allowRequested(true)
            }
        }
    }

    Rectangle {
        id: dismiss
        width: 20
        height: 20
        radius: 10
        anchors.top: parent.top
        anchors.topMargin: 8
        anchors.right: parent.right
        anchors.rightMargin: 8
        color: dismissHover.hovered ? Theme.closeHoverBg : "transparent"

        Text {
            anchors.centerIn: parent
            text: "×"
            font.pixelSize: 16
            color: Theme.menuTextDim
        }

        HoverHandler { id: dismissHover; cursorShape: Qt.PointingHandCursor }
        TapHandler { onTapped: root.denyRequested() }
    }
}

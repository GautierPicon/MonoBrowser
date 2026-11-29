import QtQuick

QtObject {
    id: root

    property var bridge: null
    property var bar: null
    property bool isPrivate: false
    property var queue: []
    property var current: null

    function requestPermission(permission) {
        if (!permission || !permission.isValid)
            return
        var type = Number(permission.permissionType)
        var origin = String(permission.origin)
        var decision = !root.isPrivate && root.bridge
                       ? root.bridge.permissionDecision(origin, type) : ""
        if (decision === "allow") {
            permission.grant()
            return
        }
        if (decision === "deny") {
            permission.deny()
            return
        }
        if ((type !== 1 && type !== 2 && type !== 3 && type !== 8)
                || !isSecure(origin)) {
            permission.deny()
            return
        }
        root.queue.push({ permission: permission, origin: origin, type: type })
        if (root.current === null)
            showNext()
    }

    function isSecure(origin) {
        var text = String(origin)
        return text.indexOf("https://") === 0
               || text.indexOf("file://") === 0
               || text.indexOf("http://localhost") === 0
               || text.indexOf("http://127.0.0.1") === 0
    }

    function featureName(type) {
        if (type === 1)
            return "microphone"
        if (type === 2)
            return "camera"
        if (type === 3)
            return "microphone and camera"
        return "location"
    }

    function showNext() {
        if (root.queue.length === 0)
            return
        root.current = root.queue.shift()
        resume()
    }

    function resume() {
        if (root.current && root.bar && !root.bar.visible)
            root.bar.show(root.current.origin, featureName(root.current.type))
    }

    function decide(allow, persist) {
        var item = root.current
        root.current = null
        if (item) {
            if (persist && !root.isPrivate && root.bridge)
                root.bridge.setPermissionDecision(item.origin, item.type, allow)
            if (allow)
                item.permission.grant()
            else
                item.permission.deny()
        }
        if (root.queue.length > 0)
            showNext()
        else if (root.bar)
            root.bar.hide()
    }
}

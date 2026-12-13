import QtQuick
import "../themes"
import "../components"

// Stack of toast notifications (newest on top, max 5).
Column {
    id: root
    spacing: Theme.sp(2)
    width: Theme.sp(90)
    ListModel { id: model }
    function push(severity, title, body) {
        model.insert(0, { severity: severity, title: title, body: body, uid: Date.now() + Math.random() })
        while (model.count > 5) model.remove(model.count - 1)
    }
    Repeater {
        model: model
        NotificationCard {
            severity: model.severity; title: model.title; body: model.body
            timeout: model.severity === "critical" ? 0 : 6000
            onDismissed: root.removeUid(model.uid)
        }
    }
    function removeUid(uid) { for (var i = 0; i < model.count; i++) if (model.get(i).uid === uid) { model.remove(i); return } }
}

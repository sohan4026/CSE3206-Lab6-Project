"""OBSERVER pattern (Behavioral).
Services publish domain events through EventSubject. They do not know who is
listening. NotificationObserver turns those events into user notifications."""

MESSAGES = {
    "event_updated": "Event '{title}' was updated. Please check the new details.",
    "event_cancelled": "Event '{title}' has been cancelled.",
    "event_approved": "Your event '{title}' was approved and is now public.",
    "registration_confirmed": "You are confirmed for '{title}'.",
    "registration_waitlisted": "'{title}' is full. You are on the waiting list.",
    "registration_cancelled": "Your registration for '{title}' was cancelled.",
    "waitlist_promoted": "Good news! A seat opened up and you are now confirmed for '{title}'.",
}


class EventSubject:
    def __init__(self):
        self._observers = []

    def attach(self, observer):
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer):
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event_type, payload):
        for observer in list(self._observers):
            observer.update(event_type, payload)


class NotificationObserver:
    def __init__(self, notification_service):
        self.service = notification_service

    def update(self, event_type, payload):
        template = MESSAGES.get(event_type)
        if template is None:
            return
        message = template.format(title=payload["event"]["title"])
        for user_id in payload["user_ids"]:
            self.service.notify(user_id, message)

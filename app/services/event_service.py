from datetime import datetime

from app.errors import NotFoundError, PermissionDeniedError, ValidationError


class EventService:
    def __init__(self, event_repo, registration_repo, subject):
        self.events = event_repo
        self.registrations = registration_repo
        self.subject = subject

    # ---- validation -------------------------------------------------
    @staticmethod
    def _clean(data):
        title = (data.get("title") or "").strip()
        location = (data.get("location") or "").strip()
        description = (data.get("description") or "").strip()
        policy = data.get("policy") or "waitlist"
        if not title:
            raise ValidationError("Title is required.")
        if len(title) > 100:
            raise ValidationError("Title must be 100 characters or fewer.")
        if not location:
            raise ValidationError("Location is required.")
        try:
            when = datetime.fromisoformat((data.get("event_date") or "").strip())
        except ValueError:
            raise ValidationError("Enter a valid date and time.")
        try:
            capacity = int(data.get("capacity"))
        except (TypeError, ValueError):
            raise ValidationError("Capacity must be a number.")
        if not 1 <= capacity <= 10000:
            raise ValidationError("Capacity must be between 1 and 10000.")
        if policy not in ("waitlist", "strict"):
            raise ValidationError("Unknown registration policy.")
        return {
            "title": title, "description": description, "location": location,
            "event_date": when.strftime("%Y-%m-%dT%H:%M"),
            "capacity": capacity, "policy": policy,
        }

    def _manageable(self, user, event_id):
        event = self.events.get(event_id)
        if not event:
            raise NotFoundError("Event not found.")
        if user["role"] != "admin" and event["organizer_id"] != user["id"]:
            raise PermissionDeniedError("You can only manage your own events.")
        return event

    def _publish(self, event_type, event):
        ids = self.registrations.recipient_ids(event["id"])
        self.subject.notify(event_type, {"event": event, "user_ids": ids})

    # ---- use cases --------------------------------------------------
    def create_event(self, user, data):
        if user["role"] not in ("organizer", "admin"):
            raise PermissionDeniedError("Only organizers can create events.")
        clean = self._clean(data)
        clean["organizer_id"] = user["id"]
        clean["status"] = "approved" if user["role"] == "admin" else "pending"
        return self.events.create(clean)

    def update_event(self, user, event_id, data):
        event = self._manageable(user, event_id)
        if event["status"] == "cancelled":
            raise ValidationError("A cancelled event cannot be edited.")
        self.events.update(event_id, self._clean(data))
        self._publish("event_updated", self.events.get(event_id))

    def cancel_event(self, user, event_id):
        event = self._manageable(user, event_id)
        if event["status"] == "cancelled":
            raise ValidationError("Event is already cancelled.")
        recipients = self.registrations.recipient_ids(event_id)
        self.events.set_status(event_id, "cancelled")
        self.subject.notify("event_cancelled", {"event": event, "user_ids": recipients})

    def approve_event(self, user, event_id):
        if user["role"] != "admin":
            raise PermissionDeniedError("Only admins can approve events.")
        event = self.events.get(event_id)
        if not event:
            raise NotFoundError("Event not found.")
        if event["status"] != "pending":
            raise ValidationError("Only pending events can be approved.")
        self.events.set_status(event_id, "approved")
        self.subject.notify("event_approved", {"event": event, "user_ids": [event["organizer_id"]]})

    def get(self, event_id):
        event = self.events.get(event_id)
        if not event:
            raise NotFoundError("Event not found.")
        return event

    def search(self, query=None):
        return self.events.list_approved((query or "").strip() or None)

    def list_for_organizer(self, user):
        return self.events.list_by_organizer(user["id"])

from app.errors import NotFoundError, ValidationError
from app.patterns.strategies import REJECTED, get_strategy


class RegistrationService:
    def __init__(self, event_repo, registration_repo, subject):
        self.events = event_repo
        self.registrations = registration_repo
        self.subject = subject

    def register(self, user, event_id):
        event = self.events.get(event_id)
        if not event:
            raise NotFoundError("Event not found.")
        if event["status"] != "approved":
            raise ValidationError("This event is not open for registration.")
        existing = self.registrations.find(event_id, user["id"])
        if existing and existing["status"] != "cancelled":
            raise ValidationError("You are already registered for this event.")

        strategy = get_strategy(event["policy"])  # Strategy pattern in action
        outcome = strategy.decide(event, self.registrations.count_confirmed(event_id))
        if outcome == REJECTED:
            raise ValidationError("Sorry, this event is full.")

        if existing:
            self.registrations.reactivate(existing["id"], outcome)
        else:
            self.registrations.create(event_id, user["id"], outcome)
        self.subject.notify(f"registration_{outcome}", {"event": event, "user_ids": [user["id"]]})
        return outcome

    def cancel(self, user, event_id):
        event = self.events.get(event_id)
        if not event:
            raise NotFoundError("Event not found.")
        reg = self.registrations.find(event_id, user["id"])
        if not reg or reg["status"] == "cancelled":
            raise ValidationError("You have no active registration for this event.")

        was_confirmed = reg["status"] == "confirmed"
        self.registrations.set_status(reg["id"], "cancelled")
        self.subject.notify("registration_cancelled", {"event": event, "user_ids": [user["id"]]})

        if was_confirmed:  # a seat opened: promote the first person on the waiting list
            nxt = self.registrations.first_waitlisted(event_id)
            if nxt:
                self.registrations.set_status(nxt["id"], "confirmed")
                self.subject.notify("waitlist_promoted", {"event": event, "user_ids": [nxt["user_id"]]})

    def seats_left(self, event):
        """Number of free seats (never below zero)."""
        return max(event["capacity"] - self.registrations.count_confirmed(event["id"]), 0)

    def list_for_user(self, user):
        return self.registrations.list_for_user(user["id"])
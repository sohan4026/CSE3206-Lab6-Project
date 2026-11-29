import csv
import io

from app.errors import NotFoundError, PermissionDeniedError, ValidationError


class ParticipantService:
    def __init__(self, registration_repo, event_repo):
        self.registrations = registration_repo
        self.events = event_repo

    def _authorize(self, user, event_id):
        event = self.events.get(event_id)
        if not event:
            raise NotFoundError("Event not found.")
        if user["role"] != "admin" and event["organizer_id"] != user["id"]:
            raise PermissionDeniedError("Only the organizer can view participants.")
        return event

    def list_participants(self, user, event_id):
        event = self._authorize(user, event_id)
        return event, self.registrations.list_for_event(event_id)

    def check_in(self, user, reg_id):
        reg = self.registrations.get(reg_id)
        if not reg:
            raise NotFoundError("Registration not found.")
        self._authorize(user, reg["event_id"])
        if reg["status"] != "confirmed":
            raise ValidationError("Only confirmed participants can be checked in.")
        self.registrations.set_checked_in(reg_id)
        return reg

    def export_csv(self, user, event_id):
        _, rows = self.list_participants(user, event_id)
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["Name", "Email", "Status", "Checked in"])
        for row in rows:
            writer.writerow([row["name"], row["email"], row["status"],
                             "yes" if row["checked_in"] else "no"])
        return buffer.getvalue()

import unittest
from unittest.mock import MagicMock

from app.errors import NotFoundError, PermissionDeniedError, ValidationError
from app.services.event_service import EventService

VALID = {"title": "Tech Fest", "description": "Fun", "location": "Auditorium",
         "event_date": "2030-05-01T10:00", "capacity": "100", "policy": "waitlist"}


class EventServiceTests(unittest.TestCase):
    def setUp(self):
        self.events, self.regs, self.subject = MagicMock(), MagicMock(), MagicMock()
        self.service = EventService(self.events, self.regs, self.subject)
        self.organizer = {"id": 2, "role": "organizer"}
        self.admin = {"id": 1, "role": "admin"}
        self.student = {"id": 3, "role": "student"}
        self.events.create.return_value = 42

    def test_organizer_event_starts_pending(self):
        self.assertEqual(self.service.create_event(self.organizer, VALID), 42)
        saved = self.events.create.call_args[0][0]
        self.assertEqual(saved["status"], "pending")
        self.assertEqual(saved["organizer_id"], 2)
        self.assertEqual(saved["capacity"], 100)

    def test_admin_event_is_auto_approved(self):
        self.service.create_event(self.admin, VALID)
        self.assertEqual(self.events.create.call_args[0][0]["status"], "approved")

    def test_student_cannot_create(self):
        with self.assertRaises(PermissionDeniedError):
            self.service.create_event(self.student, VALID)

    def test_validation_errors(self):
        for change in [{"title": " "}, {"location": ""}, {"event_date": "tomorrow"},
                       {"capacity": "0"}, {"capacity": "abc"}, {"policy": "weird"}]:
            with self.assertRaises(ValidationError):
                self.service.create_event(self.organizer, {**VALID, **change})

    def test_title_longer_than_100_chars_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.service.create_event(self.organizer, {**VALID, "title": "x" * 101})

    def test_title_of_exactly_100_chars_is_accepted(self):
        self.service.create_event(self.organizer, {**VALID, "title": "x" * 100})
        self.events.create.assert_called_once()

    def test_update_notifies_registered_users(self):
        event = {"id": 7, "title": "Tech Fest", "organizer_id": 2, "status": "approved"}
        self.events.get.return_value = event
        self.regs.recipient_ids.return_value = [3, 4]
        self.service.update_event(self.organizer, 7, VALID)
        self.events.update.assert_called_once()
        self.subject.notify.assert_called_once_with(
            "event_updated", {"event": event, "user_ids": [3, 4]})

    def test_other_organizer_cannot_edit(self):
        self.events.get.return_value = {"id": 7, "organizer_id": 99, "status": "approved"}
        with self.assertRaises(PermissionDeniedError):
            self.service.update_event(self.organizer, 7, VALID)

    def test_cancel_event_notifies_and_blocks_second_cancel(self):
        event = {"id": 7, "title": "T", "organizer_id": 2, "status": "approved"}
        self.events.get.return_value = event
        self.regs.recipient_ids.return_value = [3]
        self.service.cancel_event(self.organizer, 7)
        self.events.set_status.assert_called_once_with(7, "cancelled")
        self.subject.notify.assert_called_once_with("event_cancelled", {"event": event, "user_ids": [3]})
        event["status"] = "cancelled"
        with self.assertRaises(ValidationError):
            self.service.cancel_event(self.organizer, 7)

    def test_only_admin_approves_pending_events(self):
        event = {"id": 7, "title": "T", "organizer_id": 2, "status": "pending"}
        self.events.get.return_value = event
        with self.assertRaises(PermissionDeniedError):
            self.service.approve_event(self.organizer, 7)
        self.service.approve_event(self.admin, 7)
        self.events.set_status.assert_called_once_with(7, "approved")
        self.subject.notify.assert_called_once_with("event_approved", {"event": event, "user_ids": [2]})

    def test_approve_missing_or_non_pending(self):
        self.events.get.return_value = None
        with self.assertRaises(NotFoundError):
            self.service.approve_event(self.admin, 1)
        self.events.get.return_value = {"id": 1, "status": "approved", "organizer_id": 2}
        with self.assertRaises(ValidationError):
            self.service.approve_event(self.admin, 1)

    def test_search_passes_clean_query(self):
        self.service.search("  music ")
        self.events.list_approved.assert_called_once_with("music")
        self.events.list_approved.reset_mock()
        self.service.search("   ")
        self.events.list_approved.assert_called_once_with(None)


if __name__ == "__main__":
    unittest.main()
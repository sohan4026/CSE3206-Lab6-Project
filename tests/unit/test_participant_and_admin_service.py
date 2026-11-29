import unittest
from unittest.mock import MagicMock

from app.errors import NotFoundError, PermissionDeniedError, ValidationError
from app.services.admin_service import AdminService
from app.services.participant_service import ParticipantService


class ParticipantServiceTests(unittest.TestCase):
    def setUp(self):
        self.regs, self.events = MagicMock(), MagicMock()
        self.service = ParticipantService(self.regs, self.events)
        self.owner = {"id": 2, "role": "organizer"}
        self.events.get.return_value = {"id": 1, "organizer_id": 2}

    def test_owner_can_list(self):
        self.regs.list_for_event.return_value = [{"name": "A"}]
        _, rows = self.service.list_participants(self.owner, 1)
        self.assertEqual(rows, [{"name": "A"}])

    def test_stranger_cannot_list(self):
        with self.assertRaises(PermissionDeniedError):
            self.service.list_participants({"id": 9, "role": "organizer"}, 1)

    def test_missing_event(self):
        self.events.get.return_value = None
        with self.assertRaises(NotFoundError):
            self.service.list_participants(self.owner, 1)

    def test_check_in_confirmed_only(self):
        self.regs.get.return_value = {"id": 5, "event_id": 1, "status": "confirmed"}
        self.service.check_in(self.owner, 5)
        self.regs.set_checked_in.assert_called_once_with(5)
        self.regs.get.return_value = {"id": 6, "event_id": 1, "status": "waitlisted"}
        with self.assertRaises(ValidationError):
            self.service.check_in(self.owner, 6)

    def test_check_in_unknown_registration(self):
        self.regs.get.return_value = None
        with self.assertRaises(NotFoundError):
            self.service.check_in(self.owner, 5)

    def test_export_csv(self):
        self.regs.list_for_event.return_value = [
            {"name": "Ayesha", "email": "a@x.com", "status": "confirmed", "checked_in": 1}]
        text = self.service.export_csv(self.owner, 1)
        self.assertIn("Name,Email,Status,Checked in", text)
        self.assertIn("Ayesha,a@x.com,confirmed,yes", text)


class AdminServiceTests(unittest.TestCase):
    def test_admin_gets_stats_and_pending(self):
        users, events, regs = MagicMock(), MagicMock(), MagicMock()
        users.count.return_value = 4
        events.count_by_status.return_value = {"pending": 1, "approved": 2, "cancelled": 0}
        regs.count_active.return_value = 9
        events.list_by_status.return_value = [{"id": 1}]
        service = AdminService(users, events, regs)
        admin = {"role": "admin"}
        self.assertEqual(service.stats(admin)["registrations"], 9)
        self.assertEqual(service.pending_events(admin), [{"id": 1}])
        events.list_by_status.assert_called_once_with("pending")

    def test_non_admin_denied(self):
        service = AdminService(MagicMock(), MagicMock(), MagicMock())
        with self.assertRaises(PermissionDeniedError):
            service.stats({"role": "student"})
        with self.assertRaises(PermissionDeniedError):
            service.pending_events({"role": "organizer"})


if __name__ == "__main__":
    unittest.main()

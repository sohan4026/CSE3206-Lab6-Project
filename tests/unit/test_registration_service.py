import unittest
from unittest.mock import MagicMock

from app.errors import NotFoundError, ValidationError
from app.services.registration_service import RegistrationService


class RegistrationServiceTests(unittest.TestCase):
    def setUp(self):
        self.events, self.regs, self.subject = MagicMock(), MagicMock(), MagicMock()
        self.service = RegistrationService(self.events, self.regs, self.subject)
        self.user = {"id": 5, "role": "student"}
        self.event = {"id": 1, "title": "Hackathon", "status": "approved",
                      "capacity": 2, "policy": "waitlist"}
        self.events.get.return_value = self.event
        self.regs.find.return_value = None
        self.regs.count_confirmed.return_value = 0

    def test_confirmed_when_seat_available(self):
        self.assertEqual(self.service.register(self.user, 1), "confirmed")
        self.regs.create.assert_called_once_with(1, 5, "confirmed")
        self.subject.notify.assert_called_once_with(
            "registration_confirmed", {"event": self.event, "user_ids": [5]})

    def test_waitlisted_when_full(self):
        self.regs.count_confirmed.return_value = 2
        self.assertEqual(self.service.register(self.user, 1), "waitlisted")
        self.regs.create.assert_called_once_with(1, 5, "waitlisted")

    def test_strict_policy_rejects_when_full(self):
        self.event["policy"] = "strict"
        self.regs.count_confirmed.return_value = 2
        with self.assertRaises(ValidationError):
            self.service.register(self.user, 1)
        self.regs.create.assert_not_called()

    def test_cannot_register_twice(self):
        self.regs.find.return_value = {"id": 9, "status": "confirmed"}
        with self.assertRaises(ValidationError):
            self.service.register(self.user, 1)

    def test_reregister_after_cancel_reuses_row(self):
        self.regs.find.return_value = {"id": 9, "status": "cancelled"}
        self.service.register(self.user, 1)
        self.regs.reactivate.assert_called_once_with(9, "confirmed")
        self.regs.create.assert_not_called()

    def test_event_must_be_approved(self):
        self.event["status"] = "pending"
        with self.assertRaises(ValidationError):
            self.service.register(self.user, 1)

    def test_unknown_event(self):
        self.events.get.return_value = None
        with self.assertRaises(NotFoundError):
            self.service.register(self.user, 99)

    def test_cancel_promotes_first_waitlisted(self):
        self.regs.find.return_value = {"id": 10, "status": "confirmed"}
        self.regs.first_waitlisted.return_value = {"id": 11, "user_id": 7}
        self.service.cancel(self.user, 1)
        self.regs.set_status.assert_any_call(10, "cancelled")
        self.regs.set_status.assert_any_call(11, "confirmed")
        self.subject.notify.assert_any_call(
            "waitlist_promoted", {"event": self.event, "user_ids": [7]})

    def test_cancel_waitlisted_does_not_promote(self):
        self.regs.find.return_value = {"id": 10, "status": "waitlisted"}
        self.service.cancel(self.user, 1)
        self.regs.first_waitlisted.assert_not_called()

    def test_cancel_without_registration(self):
        with self.assertRaises(ValidationError):
            self.service.cancel(self.user, 1)

    def test_seats_left(self):
        self.regs.count_confirmed.return_value = 1
        self.assertEqual(self.service.seats_left(self.event), 1)

    def test_seats_left_never_negative(self):
        self.regs.count_confirmed.return_value = 5
        self.assertEqual(self.service.seats_left(self.event), 0)


if __name__ == "__main__":
    unittest.main()
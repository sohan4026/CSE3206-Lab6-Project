import unittest
from unittest.mock import MagicMock

from app.patterns.email_adapter import EmailGateway, MailerAdapter, ThirdPartyMailer
from app.patterns.notification_factory import (EmailChannel, EmailCreator, InAppChannel,
                                               InAppCreator)
from app.patterns.observer import EventSubject, NotificationObserver
from app.services.notification_service import NotificationService

USER = {"id": 3, "email": "s@campus.edu"}


class FactoryMethodTests(unittest.TestCase):
    def test_creators_build_the_right_channel(self):
        self.assertIsInstance(InAppCreator(MagicMock()).create_channel(), InAppChannel)
        self.assertIsInstance(EmailCreator(MagicMock()).create_channel(), EmailChannel)

    def test_in_app_channel_writes_to_repository(self):
        repo = MagicMock()
        InAppCreator(repo).notify(USER, "hello")
        repo.create.assert_called_once_with(3, "hello", "in_app")

    def test_email_channel_uses_gateway(self):
        gateway = MagicMock(spec=EmailGateway)
        EmailCreator(gateway).notify(USER, "hello")
        gateway.send_email.assert_called_once_with("s@campus.edu", "Campus Events update", "hello")


class AdapterTests(unittest.TestCase):
    def test_adapter_translates_to_library_api(self):
        mailer = MagicMock()
        mailer.deliver.return_value = 1
        ok = MailerAdapter(mailer, sender="x@campus.local").send_email("a@b.com", "Hi", "Body")
        self.assertTrue(ok)
        mailer.deliver.assert_called_once_with("x@campus.local", ["a@b.com"], "Subject: Hi\n\nBody")

    def test_real_simulated_mailer_stores_message(self):
        mailer = ThirdPartyMailer()
        MailerAdapter(mailer).send_email("a@b.com", "Hi", "Body")
        self.assertEqual(mailer.outbox[0]["to"], "a@b.com")


class ObserverTests(unittest.TestCase):
    def test_subject_notifies_attached_observers_only(self):
        subject, o1, o2 = EventSubject(), MagicMock(), MagicMock()
        subject.attach(o1)
        subject.attach(o2)
        subject.detach(o2)
        subject.notify("event_cancelled", {"x": 1})
        o1.update.assert_called_once_with("event_cancelled", {"x": 1})
        o2.update.assert_not_called()

    def test_observer_sends_message_to_every_user(self):
        service = MagicMock()
        observer = NotificationObserver(service)
        observer.update("event_cancelled", {"event": {"title": "Fest"}, "user_ids": [1, 2]})
        self.assertEqual(service.notify.call_count, 2)
        service.notify.assert_any_call(1, "Event 'Fest' has been cancelled.")

    def test_observer_ignores_unknown_event_types(self):
        service = MagicMock()
        NotificationObserver(service).update("something_else", {"event": {"title": "x"}, "user_ids": [1]})
        service.notify.assert_not_called()


class NotificationServiceTests(unittest.TestCase):
    def test_notify_uses_every_creator(self):
        users, c1, c2 = MagicMock(), MagicMock(), MagicMock()
        users.get_by_id.return_value = USER
        NotificationService(users, MagicMock(), [c1, c2]).notify(3, "hi")
        c1.notify.assert_called_once_with(USER, "hi")
        c2.notify.assert_called_once_with(USER, "hi")

    def test_notify_unknown_user_does_nothing(self):
        users, c1 = MagicMock(), MagicMock()
        users.get_by_id.return_value = None
        NotificationService(users, MagicMock(), [c1]).notify(99, "hi")
        c1.notify.assert_not_called()


if __name__ == "__main__":
    unittest.main()

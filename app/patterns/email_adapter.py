"""ADAPTER pattern (Structural).
Our app wants   send_email(to, subject, body)
The 'library'   deliver(sender, recipients, raw_message)  has a different API.
MailerAdapter converts one interface into the other, so the rest of the app
(and the tests) only know EmailGateway."""
import logging
from abc import ABC, abstractmethod

log = logging.getLogger(__name__)


class EmailGateway(ABC):  # the interface our application expects
    @abstractmethod
    def send_email(self, to, subject, body):
        """Return True when the message was handed over."""


class ThirdPartyMailer:  # the "adaptee": incompatible API, simulated delivery
    def __init__(self):
        self.outbox = []

    def deliver(self, sender, recipients, raw_message):
        for recipient in recipients:
            self.outbox.append({"from": sender, "to": recipient, "raw": raw_message})
            log.info("SIMULATED EMAIL to %s: %s", recipient, raw_message.splitlines()[0])
        return len(recipients)


class MailerAdapter(EmailGateway):
    def __init__(self, mailer, sender="no-reply@campus.local"):
        self.mailer = mailer
        self.sender = sender

    def send_email(self, to, subject, body):
        raw = f"Subject: {subject}\n\n{body}"
        return self.mailer.deliver(self.sender, [to], raw) == 1

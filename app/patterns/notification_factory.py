"""FACTORY METHOD pattern (Creational).
NotificationCreator.notify() needs a channel but does not know which one;
each concrete creator overrides create_channel() to build the right product."""
from abc import ABC, abstractmethod


class NotificationChannel(ABC):  # product interface
    name = "base"

    @abstractmethod
    def send(self, user, message):
        ...


class InAppChannel(NotificationChannel):
    name = "in_app"

    def __init__(self, notification_repo):
        self.repo = notification_repo

    def send(self, user, message):
        self.repo.create(user["id"], message, self.name)


class EmailChannel(NotificationChannel):
    name = "email"

    def __init__(self, gateway):
        self.gateway = gateway

    def send(self, user, message):
        self.gateway.send_email(user["email"], "Campus Events update", message)


class NotificationCreator(ABC):  # creator with the factory method
    @abstractmethod
    def create_channel(self):
        """FACTORY METHOD: subclasses decide which channel object to build."""

    def notify(self, user, message):
        self.create_channel().send(user, message)


class InAppCreator(NotificationCreator):
    def __init__(self, notification_repo):
        self.repo = notification_repo

    def create_channel(self):
        return InAppChannel(self.repo)


class EmailCreator(NotificationCreator):
    def __init__(self, gateway):
        self.gateway = gateway

    def create_channel(self):
        return EmailChannel(self.gateway)

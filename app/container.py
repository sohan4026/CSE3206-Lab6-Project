"""Composition root: builds every object once and wires the dependencies."""
from app.patterns.email_adapter import MailerAdapter, ThirdPartyMailer
from app.patterns.notification_factory import EmailCreator, InAppCreator
from app.patterns.observer import EventSubject, NotificationObserver
from app.repositories import (EventRepository, NotificationRepository,
                              RegistrationRepository, UserRepository)
from app.services.admin_service import AdminService
from app.services.auth_service import AuthService
from app.services.event_service import EventService
from app.services.notification_service import NotificationService
from app.services.participant_service import ParticipantService
from app.services.registration_service import RegistrationService


class Container:
    def __init__(self, db, email_gateway=None):
        self.users = UserRepository(db)
        self.events = EventRepository(db)
        self.registrations = RegistrationRepository(db)
        self.notification_repo = NotificationRepository(db)

        self.email_gateway = email_gateway or MailerAdapter(ThirdPartyMailer())
        self.subject = EventSubject()
        self.notification_service = NotificationService(
            self.users, self.notification_repo,
            [InAppCreator(self.notification_repo), EmailCreator(self.email_gateway)],
        )
        self.subject.attach(NotificationObserver(self.notification_service))

        self.auth = AuthService(self.users)
        self.event_service = EventService(self.events, self.registrations, self.subject)
        self.registration_service = RegistrationService(self.events, self.registrations, self.subject)
        self.participant_service = ParticipantService(self.registrations, self.events)
        self.admin_service = AdminService(self.users, self.events, self.registrations)

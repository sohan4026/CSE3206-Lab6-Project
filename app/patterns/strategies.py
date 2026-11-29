"""STRATEGY pattern (Behavioral).
Each event picks a registration policy; the service never uses if/else on it."""
from abc import ABC, abstractmethod

CONFIRMED = "confirmed"
WAITLISTED = "waitlisted"
REJECTED = "rejected"


class RegistrationStrategy(ABC):
    @abstractmethod
    def decide(self, event, confirmed_count):
        """Return 'confirmed', 'waitlisted' or 'rejected'."""


class WaitlistStrategy(RegistrationStrategy):
    """When full, new students join a waiting list."""

    def decide(self, event, confirmed_count):
        return CONFIRMED if confirmed_count < event["capacity"] else WAITLISTED


class StrictCapacityStrategy(RegistrationStrategy):
    """When full, registration is refused."""

    def decide(self, event, confirmed_count):
        return CONFIRMED if confirmed_count < event["capacity"] else REJECTED


_STRATEGIES = {
    "waitlist": WaitlistStrategy,
    "strict": StrictCapacityStrategy,
}


def get_strategy(name):
    """Extension point: add a new policy class + one dictionary entry."""
    try:
        return _STRATEGIES[name]()
    except KeyError:
        raise ValueError(f"Unknown registration policy: {name}")

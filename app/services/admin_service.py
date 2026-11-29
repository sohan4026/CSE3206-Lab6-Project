from app.errors import PermissionDeniedError


class AdminService:
    def __init__(self, user_repo, event_repo, registration_repo):
        self.users = user_repo
        self.events = event_repo
        self.registrations = registration_repo

    def _require_admin(self, user):
        if user["role"] != "admin":
            raise PermissionDeniedError("Admins only.")

    def stats(self, user):
        self._require_admin(user)
        return {
            "users": self.users.count(),
            "events": self.events.count_by_status(),
            "registrations": self.registrations.count_active(),
        }

    def pending_events(self, user):
        self._require_admin(user)
        return self.events.list_by_status("pending")

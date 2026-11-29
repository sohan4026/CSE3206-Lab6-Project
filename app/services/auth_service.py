import re

from werkzeug.security import check_password_hash, generate_password_hash

from app.errors import ValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SELF_SERVICE_ROLES = ("student", "organizer")


class AuthService:
    def __init__(self, user_repo):
        self.users = user_repo

    def register(self, name, email, password, role="student"):
        name = (name or "").strip()
        email = (email or "").strip().lower()
        password = password or ""
        if not name:
            raise ValidationError("Name is required.")
        if not EMAIL_RE.match(email):
            raise ValidationError("Enter a valid email address.")
        if len(password) < 6:
            raise ValidationError("Password must be at least 6 characters.")
        if role not in SELF_SERVICE_ROLES:
            raise ValidationError("Invalid role.")
        if self.users.get_by_email(email):
            raise ValidationError("This email is already registered.")
        return self.users.create(name, email, generate_password_hash(password), role)

    def login(self, email, password):
        user = self.users.get_by_email((email or "").strip().lower())
        if not user or not check_password_hash(user["password_hash"], password or ""):
            raise ValidationError("Invalid email or password.")
        return user

    def ensure_admin(self, email, password):
        """Create the default admin account once (used at start-up)."""
        if not self.users.get_by_email(email):
            self.users.create("Administrator", email, generate_password_hash(password), "admin")

import unittest
from unittest.mock import MagicMock

from werkzeug.security import check_password_hash

from app.errors import ValidationError
from app.services.auth_service import AuthService


class AuthServiceTests(unittest.TestCase):
    def setUp(self):
        self.repo = MagicMock()          # mock replaces the database
        self.repo.get_by_email.return_value = None
        self.repo.create.return_value = 1
        self.service = AuthService(self.repo)

    def test_register_hashes_password_and_normalises_email(self):
        uid = self.service.register("  Sohan ", "SOHAN@Mail.com", "secret1", "student")
        self.assertEqual(uid, 1)
        name, email, pw_hash, role = self.repo.create.call_args[0]
        self.assertEqual((name, email, role), ("Sohan", "sohan@mail.com", "student"))
        self.assertNotEqual(pw_hash, "secret1")
        self.assertTrue(check_password_hash(pw_hash, "secret1"))

    def test_register_rejects_duplicate_email(self):
        self.repo.get_by_email.return_value = {"id": 9}
        with self.assertRaises(ValidationError):
            self.service.register("A", "a@b.com", "secret1")
        self.repo.create.assert_not_called()

    def test_register_rejects_bad_input(self):
        for args in [("", "a@b.com", "secret1"), ("A", "not-an-email", "secret1"),
                     ("A", "a@b.com", "123")]:
            with self.assertRaises(ValidationError):
                self.service.register(*args)

    def test_register_cannot_create_admin(self):
        with self.assertRaises(ValidationError):
            self.service.register("A", "a@b.com", "secret1", "admin")

    def test_login_success_and_failure(self):
        self.service.register("A", "a@b.com", "secret1")
        pw_hash = self.repo.create.call_args[0][2]
        self.repo.get_by_email.return_value = {"id": 1, "password_hash": pw_hash}
        self.assertEqual(self.service.login("A@B.com", "secret1")["id"], 1)
        with self.assertRaises(ValidationError):
            self.service.login("a@b.com", "wrong-password")

    def test_login_unknown_user(self):
        with self.assertRaises(ValidationError):
            self.service.login("nobody@b.com", "secret1")

    def test_ensure_admin_creates_only_once(self):
        self.service.ensure_admin("admin@x.com", "pw123456")
        self.assertEqual(self.repo.create.call_args[0][3], "admin")
        self.repo.create.reset_mock()
        self.repo.get_by_email.return_value = {"id": 1}
        self.service.ensure_admin("admin@x.com", "pw123456")
        self.repo.create.assert_not_called()


if __name__ == "__main__":
    unittest.main()

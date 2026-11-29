import os
import shutil
import tempfile
import unittest

from app import create_app

EVENT = {"title": "Robotics Workshop", "description": "Build a robot", "location": "Lab 3",
         "event_date": "2030-03-10T14:00", "capacity": "1", "policy": "waitlist"}


class AppFlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test",
                               "DATABASE": os.path.join(self.tmp, "test.sqlite")})
        self.container = self.app.extensions["cems"]

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # helpers
    def signup_login(self, email, role="student", name="Test User"):
        client = self.app.test_client()
        client.post("/register", data={"name": name, "email": email, "password": "secret1", "role": role})
        client.post("/login", data={"email": email, "password": "secret1"})
        return client

    def admin_client(self):
        client = self.app.test_client()
        client.post("/login", data={"email": "admin@campus.edu", "password": "admin123"})
        return client

    def make_approved_event(self, **changes):
        admin = self.admin_client()
        resp = admin.post("/events/new", data={**EVENT, **changes})
        self.assertEqual(resp.status_code, 302)
        return int(resp.headers["Location"].rsplit("/", 1)[1])

    # tests
    def test_home_page_loads(self):
        self.assertEqual(self.app.test_client().get("/").status_code, 200)

    def test_registration_validation_and_duplicate(self):
        client = self.app.test_client()
        bad = client.post("/register", data={"name": "", "email": "x", "password": "1"})
        self.assertEqual(bad.status_code, 400)
        self.signup_login("dup@campus.edu")
        again = client.post("/register", data={"name": "A", "email": "dup@campus.edu", "password": "secret1"})
        self.assertIn(b"already registered", again.data)

    def test_login_wrong_password(self):
        client = self.app.test_client()
        resp = client.post("/login", data={"email": "admin@campus.edu", "password": "nope"})
        self.assertEqual(resp.status_code, 401)

    def test_protected_pages_require_login_and_role(self):
        anon = self.app.test_client()
        self.assertEqual(anon.get("/events/new").status_code, 302)
        student = self.signup_login("s@campus.edu")
        self.assertEqual(student.get("/events/new").status_code, 403)
        self.assertEqual(student.get("/admin").status_code, 403)

    def test_organizer_event_needs_admin_approval(self):
        org = self.signup_login("org@campus.edu", role="organizer", name="Org")
        resp = org.post("/events/new", data=EVENT)
        event_id = int(resp.headers["Location"].rsplit("/", 1)[1])
        public = self.app.test_client()
        self.assertNotIn(b"Robotics Workshop", public.get("/").data)
        self.assertEqual(public.get(f"/events/{event_id}").status_code, 404)
        admin = self.admin_client()
        self.assertIn(b"Robotics Workshop", admin.get("/admin").data)
        admin.post(f"/admin/events/{event_id}/approve")
        self.assertIn(b"Robotics Workshop", public.get("/").data)
        self.assertIn(b"approved", org.get("/notifications").data)

    def test_search(self):
        self.make_approved_event()
        self.make_approved_event(title="Cricket Match", location="Ground")
        client = self.app.test_client()
        page = client.get("/?q=cricket").data
        self.assertIn(b"Cricket Match", page)
        self.assertNotIn(b"Robotics Workshop", page)

    def test_full_registration_waitlist_and_promotion_flow(self):
        event_id = self.make_approved_event()          # capacity 1
        s1 = self.signup_login("s1@campus.edu", name="Student One")
        s2 = self.signup_login("s2@campus.edu", name="Student Two")

        s1.post(f"/events/{event_id}/register")
        self.assertIn(b"confirmed", s1.get(f"/events/{event_id}").data)
        s2.post(f"/events/{event_id}/register")
        self.assertIn(b"waitlisted", s2.get(f"/events/{event_id}").data)

        s1.post(f"/events/{event_id}/unregister")      # frees the only seat
        self.assertIn(b"confirmed", s2.get(f"/events/{event_id}").data)
        self.assertIn(b"seat opened up", s2.get("/notifications").data)

    def test_strict_event_refuses_when_full(self):
        event_id = self.make_approved_event(policy="strict")
        self.signup_login("a@campus.edu").post(f"/events/{event_id}/register")
        late = self.signup_login("b@campus.edu")
        resp = late.post(f"/events/{event_id}/register", follow_redirects=True)
        self.assertIn(b"event is full", resp.data)

    def test_update_and_cancel_notify_participants_and_send_email(self):
        event_id = self.make_approved_event(capacity="5")
        student = self.signup_login("p@campus.edu")
        student.post(f"/events/{event_id}/register")
        admin = self.admin_client()
        admin.post(f"/events/{event_id}/edit", data={**EVENT, "capacity": "5", "location": "Lab 9"})
        admin.post(f"/events/{event_id}/cancel")
        inbox = student.get("/notifications").data
        self.assertIn(b"was updated", inbox)
        self.assertIn(b"has been cancelled", inbox)
        outbox = self.container.email_gateway.mailer.outbox
        self.assertTrue(any(m["to"] == "p@campus.edu" for m in outbox))

    def test_participants_check_in_and_csv(self):
        event_id = self.make_approved_event(capacity="5")
        student = self.signup_login("c@campus.edu", name="Check Me")
        student.post(f"/events/{event_id}/register")
        admin = self.admin_client()
        self.assertIn(b"Check Me", admin.get(f"/events/{event_id}/participants").data)
        admin.post("/registrations/1/check-in")
        csv_resp = admin.get(f"/events/{event_id}/participants.csv")
        self.assertEqual(csv_resp.mimetype, "text/csv")
        self.assertIn(b"Check Me,c@campus.edu,confirmed,yes", csv_resp.data)
        self.assertEqual(student.get(f"/events/{event_id}/participants").status_code, 403)

    def test_admin_dashboard_stats(self):
        self.make_approved_event()
        self.assertIn(b"stat-approved", self.admin_client().get("/admin").data)


if __name__ == "__main__":
    unittest.main()

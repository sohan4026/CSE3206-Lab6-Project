"""Selenium UI tests. They start the real app on a free port and drive Chrome.
They are skipped automatically when Selenium or Chrome is not installed."""
import os
import shutil
import tempfile
import threading
import unittest
import uuid

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait
    HAVE_SELENIUM = True
except ImportError:  # pragma: no cover
    HAVE_SELENIUM = False

from werkzeug.serving import make_server

from app import create_app


@unittest.skipUnless(HAVE_SELENIUM, "selenium is not installed")
class UiFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        app = create_app({"TESTING": True, "DATABASE": os.path.join(cls.tmp, "e2e.sqlite")})
        cls.server = make_server("127.0.0.1", 0, app)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

        options = webdriver.ChromeOptions()
        for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--window-size=1280,900"):
            options.add_argument(arg)
        try:
            cls.driver = webdriver.Chrome(options=options)
        except Exception as exc:  # Chrome/driver missing on this machine
            cls.server.shutdown()
            shutil.rmtree(cls.tmp, ignore_errors=True)
            raise unittest.SkipTest(f"Chrome WebDriver unavailable: {exc}")
        cls.wait = WebDriverWait(cls.driver, 10)

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "driver"):
            cls.driver.quit()
            cls.server.shutdown()
            shutil.rmtree(cls.tmp, ignore_errors=True)

    # ---- helpers ----
    def open(self, path):
        self.driver.get(self.base + path)

    def type(self, element_id, text):
        field = self.driver.find_element(By.ID, element_id)
        field.clear()
        field.send_keys(text)

    def click(self, element_id):
        self.wait.until(EC.element_to_be_clickable((By.ID, element_id))).click()

    def register(self, name, email, password):
        self.open("/register")
        self.type("name", name)
        self.type("email", email)
        self.type("password", password)
        self.click("register-submit")
        self.wait.until(EC.url_contains("/login"))

    def login(self, email, password):
        self.open("/login")
        self.type("email", email)
        self.type("password", password)
        self.click("login-submit")
        self.wait.until(EC.presence_of_element_located((By.ID, "nav-logout")))

    def logout(self):
        self.click("nav-logout")
        self.wait.until(EC.presence_of_element_located((By.ID, "nav-login")))

    # ---- tests ----
    def test_register_login_and_logout(self):
        email = f"{uuid.uuid4().hex[:8]}@campus.edu"
        self.register("Selenium Student", email, "secret1")
        self.assertIn("Account created", self.driver.page_source)
        self.login(email, "secret1")
        self.assertIn("Selenium Student", self.driver.page_source)
        self.logout()

    def test_login_with_wrong_password_shows_error(self):
        self.open("/login")
        self.type("email", "admin@campus.edu")
        self.type("password", "wrong-password")
        self.click("login-submit")
        alert = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".alert-danger")))
        self.assertIn("Invalid email or password", alert.text)

    def test_admin_creates_event_and_student_registers(self):
        title = f"Selenium Fest {uuid.uuid4().hex[:6]}"
        self.login("admin@campus.edu", "admin123")
        self.open("/events/new")
        self.type("title", title)
        self.type("location", "Main Auditorium")
        self.type("description", "Created by a Selenium test")
        self.driver.execute_script(
            "document.getElementById('event_date').value = '2030-06-15T10:00';")
        self.type("capacity", "20")
        self.click("event-submit")
        self.wait.until(EC.text_to_be_present_in_element((By.ID, "event-title"), title))
        self.logout()

        email = f"{uuid.uuid4().hex[:8]}@campus.edu"
        self.register("UI Student", email, "secret1")
        self.login(email, "secret1")
        self.open("/")
        self.driver.find_element(By.PARTIAL_LINK_TEXT, title).click()
        self.click("register-btn")
        self.wait.until(EC.text_to_be_present_in_element((By.ID, "my-reg-status"), "confirmed"))
        self.assertIn("1 / 20", self.driver.find_element(By.ID, "seat-count").text)
        self.open("/notifications")
        self.assertIn("You are confirmed for", self.driver.page_source)


if __name__ == "__main__":
    unittest.main()

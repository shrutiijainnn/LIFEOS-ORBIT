import os
import tempfile
import unittest

from app import create_app
from config import Config


class Phase1TestCase(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()

        class TestConfig(Config):
            TESTING = True
            DATABASE_PATH = os.path.join(self.tmp_dir.name, "test_lifeos.db")
            UPLOAD_FOLDER = os.path.join(self.tmp_dir.name, "uploads")

        self.app = create_app(TestConfig)
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_health_and_auth_redirect(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["status"], "healthy")

        home_res = self.client.get("/")
        self.assertEqual(home_res.status_code, 302)
        self.assertIn("/login", home_res.headers["Location"])

        login_page = self.client.get("/login")
        self.assertEqual(login_page.status_code, 200)
        login_html = login_page.get_data(as_text=True)
        self.assertIn("Welcome Back", login_html)
        self.assertIn("login-bg.jpg", login_html)

    def test_register_home_search_theme_and_isolation(self):
        # Register User A
        reg_a = self.client.post(
            "/api/auth/register",
            json={"full_name": "Shruti Jain", "email": "shruti@example.com", "password": "password123"},
        )
        self.assertEqual(reg_a.status_code, 201)

        # Home loads with all 9 modules
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        html = home.get_data(as_text=True)
        self.assertIn("Hi, Shruti", html)
        self.assertIn("Document Intelligence", html)
        self.assertIn("Predictive Analysis", html)

        # Global search works
        search = self.client.get("/api/search?q=document")
        self.assertEqual(search.status_code, 200)
        results = search.get_json()["results"]
        self.assertTrue(any(r["title"] == "Document Intelligence" for r in results))

        # Theme preference persists
        theme_res = self.client.post("/api/preferences/theme", json={"theme": "dark"})
        self.assertEqual(theme_res.status_code, 200)
        me_res = self.client.get("/api/auth/me")
        self.assertEqual(me_res.get_json()["preferences"]["theme"], "dark")

        # Module route & settings route work
        mod_res = self.client.get("/module/document-intelligence")
        self.assertEqual(mod_res.status_code, 200)
        set_res = self.client.get("/settings")
        self.assertEqual(set_res.status_code, 200)
        pw_res = self.client.post(
            "/api/auth/change-password",
            json={"current_password": "password123", "new_password": "newpassword123"},
        )
        self.assertEqual(pw_res.status_code, 200)

        # Logout and register User B -> isolated preferences (light theme)
        self.client.post("/api/auth/logout")
        reg_b = self.client.post(
            "/api/auth/register",
            json={"full_name": "Jyoti Sharma", "email": "jyoti@example.com", "password": "password456"},
        )
        self.assertEqual(reg_b.status_code, 201)
        me_b = self.client.get("/api/auth/me")
        self.assertEqual(me_b.get_json()["user"]["full_name"], "Jyoti Sharma")
        self.assertEqual(me_b.get_json()["preferences"]["theme"], "light")


if __name__ == "__main__":
    unittest.main()

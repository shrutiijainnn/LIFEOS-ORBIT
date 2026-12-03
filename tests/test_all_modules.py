import os
import tempfile
import unittest

from app import create_app
from config import Config


class AllModulesTestCase(unittest.TestCase):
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

    def test_all_modules_pages_and_apis(self):
        self.client.post(
            "/api/auth/register",
            json={"full_name": "Hiral Verma", "email": "hiral_all@example.com", "password": "password123"},
        )

        # Verify all 9 module pages load 200 OK
        slugs = [
            "you",
            "connected-universe",
            "document-intelligence",
            "life-compass",
            "lia-space",
            "ai-create",
            "predictive-analysis",
            "focus-bloom",
            "mood-quest",
        ]
        for slug in slugs:
            res = self.client.get(f"/module/{slug}")
            self.assertEqual(res.status_code, 200, f"Failed page load for {slug}")

        # Life Compass: add goal + task
        g_res = self.client.post("/api/compass/goals", json={"title": "Complete LIFEOS ORBIT", "category": "Study & Career"})
        self.assertEqual(g_res.status_code, 201)
        t_res = self.client.post("/api/compass/tasks", json={"title": "Test all modules", "duration_mins": 25})
        self.assertEqual(t_res.status_code, 201)
        ov_res = self.client.get("/api/compass/overview")
        self.assertEqual(ov_res.get_json()["stats"]["goals_count"], 1)

        # Focus Bloom: save session
        fb_res = self.client.post(
            "/api/focus/sessions",
            json={"task_title": "Test all modules", "mode": "Focus Timer", "target_mins": 30, "focused_seconds": 1620, "interruptions": 0},
        )
        self.assertEqual(fb_res.status_code, 201)
        self.assertEqual(fb_res.get_json()["summary"]["growth_stage"], "Bloom")

        # Mood Quest: check-in
        mq_res = self.client.post("/api/mood/checkin", json={"mood": "Tired", "custom_note": "Studied for 2 hours"})
        self.assertEqual(mq_res.status_code, 201)
        self.assertEqual(mq_res.get_json()["mood"], "Tired")

        # LIA Space: send message
        lia_res = self.client.post("/api/lia/send", json={"message": "Give me a 1-line study tip."})
        self.assertEqual(lia_res.status_code, 200)
        self.assertTrue(lia_res.get_json()["reply"])

        # AI Create: generate content AND real visual SVG/image asset
        ac_res = self.client.post(
            "/api/create/generate",
            json={"category": "Write Content", "output_type": "content", "prompt": "2-day Python revision"},
        )
        self.assertEqual(ac_res.status_code, 201)
        self.assertTrue(ac_res.get_json()["creation"]["output_content"])

        img_res = self.client.post(
            "/api/create/generate",
            data={"category": "Generate Image", "output_type": "image", "style": "Anime Cozy", "aspect_ratio": "16:9", "prompt": "Cozy anime study desk at sunset"},
            content_type="multipart/form-data",
        )
        self.assertEqual(img_res.status_code, 201)
        img_creation = img_res.get_json()["creation"]
        self.assertTrue(img_creation["file_url"])
        file_resp = self.client.get(img_creation["file_url"])
        self.assertEqual(file_resp.status_code, 200)
        fav_resp = self.client.post(f"/api/create/{img_creation['id']}/favorite")
        self.assertEqual(fav_resp.status_code, 200)
        self.assertEqual(fav_resp.get_json()["is_favorite"], 1)

        # YOU: add skill + update profile
        sk_res = self.client.post("/api/you/skills", json={"name": "Python", "proficiency": 80})
        self.assertEqual(sk_res.status_code, 201)
        you_res = self.client.get("/api/you/overview")
        self.assertEqual(you_res.get_json()["quick_info"]["skills"], 1)

        # Connected Universe: graph reflects real user items
        cu_res = self.client.get("/api/universe/graph")
        self.assertEqual(cu_res.status_code, 200)
        nodes = {n["id"]: n["count"] for n in cu_res.get_json()["nodes"]}
        self.assertEqual(nodes["goals"], 1)
        self.assertEqual(nodes["skills"], 1)
        self.assertGreaterEqual(nodes["wellness"], 2)


if __name__ == "__main__":
    unittest.main()

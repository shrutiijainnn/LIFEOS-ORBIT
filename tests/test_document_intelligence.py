import io
import os
import tempfile
import unittest

from app import create_app
from config import Config


class DocumentIntelligenceTestCase(unittest.TestCase):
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

    def test_upload_process_isolation_and_delete(self):
        # Register User A
        self.client.post(
            "/api/auth/register",
            json={"full_name": "Richika Mourya", "email": "richika@example.com", "password": "password123"},
        )

        # Page loads
        page = self.client.get("/module/document-intelligence")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Document Intelligence", page.get_data(as_text=True))

        # Upload real TXT file
        sample_text = (
            b"LIFEOS ORBIT is an AI-powered personal intelligence ecosystem.\n"
            b"Deadline is 2026-12-15. Contact team@lifeos.example for details.\n"
            b"Predictive Analysis uses Scikit-learn for real Machine Learning evaluation.\n"
        )
        upload_res = self.client.post(
            "/api/documents/upload",
            data={"files": (io.BytesIO(sample_text), "project_notes.txt")},
            content_type="multipart/form-data",
        )
        self.assertEqual(upload_res.status_code, 201)
        doc_id = upload_res.get_json()["uploaded"][0]["id"]

        # List & search
        list_res = self.client.get("/api/documents?q=project")
        self.assertEqual(len(list_res.get_json()["documents"]), 1)

        # Process tools
        for action, extra in [
            ("summary", {}),
            ("extract", {}),
            ("ask", {"question": "What does Predictive Analysis use?"}),
            ("notes", {}),
            ("translate", {"target_lang": "Hindi"}),
        ]:
            proc_res = self.client.post(
                f"/api/documents/{doc_id}/process",
                json={"action": action, **extra},
            )
            self.assertEqual(proc_res.status_code, 200)
            self.assertTrue(proc_res.get_json()["result"]["content"])

        # User B isolation check
        self.client.post("/api/auth/logout")
        self.client.post(
            "/api/auth/register",
            json={"full_name": "Hiral Verma", "email": "hiral@example.com", "password": "password456"},
        )
        b_list = self.client.get("/api/documents")
        self.assertEqual(len(b_list.get_json()["documents"]), 0)
        b_get = self.client.get(f"/api/documents/{doc_id}")
        self.assertEqual(b_get.status_code, 404)

        # Log back in as User A and delete
        self.client.post("/api/auth/logout")
        self.client.post(
            "/api/auth/login",
            json={"email": "richika@example.com", "password": "password123"},
        )
        del_res = self.client.delete(f"/api/documents/{doc_id}")
        self.assertEqual(del_res.status_code, 200)


if __name__ == "__main__":
    unittest.main()

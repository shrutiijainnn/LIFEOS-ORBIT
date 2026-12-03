import io
import os
import tempfile
import unittest

from app import create_app
from config import Config


class PredictiveAnalysisTestCase(unittest.TestCase):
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

    def test_ml_pipeline_what_if_and_insufficient_data(self):
        self.client.post(
            "/api/auth/register",
            json={"full_name": "Jyoti Sharma", "email": "jyoti_ml@example.com", "password": "password123"},
        )

        # Module page loads
        page = self.client.get("/module/predictive-analysis")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Predictive Analysis", page.get_data(as_text=True))

        # 1. Regression sample dataset
        reg_res = self.client.post(
            "/api/predictive/analyze",
            data={"sample_key": "study_performance", "prediction_type": "Study Performance"},
        )
        self.assertEqual(reg_res.status_code, 200)
        reg_data = reg_res.get_json()
        self.assertTrue(reg_data["suitable"])
        self.assertEqual(reg_data["task_type"], "regression")
        self.assertIn("r2_score", reg_data["best_metrics"])
        self.assertEqual(len(reg_data["model_comparison"]), 3)

        # 2. What-If Scenario on Regression
        whatif_res = self.client.post(
            "/api/predictive/what-if",
            json={
                "sample_key": "study_performance",
                "target_col": reg_data["target_column"],
                "task_type": "regression",
                "best_model": reg_data["best_model"],
                "baseline_inputs": {"study_hours": 3.0, "sleep_hours": 7.0, "attendance_pct": 80, "practice_tests": 2},
                "scenario_inputs": {"study_hours": 7.0, "sleep_hours": 7.5, "attendance_pct": 95, "practice_tests": 6},
            },
        )
        self.assertEqual(whatif_res.status_code, 200)
        whatif_data = whatif_res.get_json()
        self.assertIn("baseline_prediction", whatif_data)
        self.assertIn("scenario_prediction", whatif_data)

        # 3. Classification sample dataset
        cls_res = self.client.post(
            "/api/predictive/analyze",
            data={"sample_key": "habit_completion", "prediction_type": "Productivity & Habits"},
        )
        self.assertEqual(cls_res.status_code, 200)
        cls_data = cls_res.get_json()
        self.assertTrue(cls_data["suitable"])
        self.assertEqual(cls_data["task_type"], "classification")
        self.assertIn("f1_score", cls_data["best_metrics"])

        # 4. Insufficient custom CSV (< 15 rows)
        tiny_csv = b"hours,score\n1,40\n2,50\n3,60\n"
        tiny_res = self.client.post(
            "/api/predictive/analyze",
            data={"file": (io.BytesIO(tiny_csv), "tiny.csv")},
            content_type="multipart/form-data",
        )
        self.assertEqual(tiny_res.status_code, 200)
        tiny_data = tiny_res.get_json()
        self.assertFalse(tiny_data["suitable"])
        self.assertIn("Not enough suitable historical data", tiny_data["error"])

        # 5. History persisted
        hist = self.client.get("/api/predictive/history")
        self.assertEqual(hist.status_code, 200)
        self.assertEqual(len(hist.get_json()["history"]), 2)


if __name__ == "__main__":
    unittest.main()

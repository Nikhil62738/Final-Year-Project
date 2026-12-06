import os, sys, unittest
from fastapi.testclient import TestClient
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from main import app
from service import ml_service_instance

class TestDecisionTreeAnalytics(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.client = TestClient(app)
    def test_health_reports_artifacts(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertIn("ready_models", response.json())
    def test_untrained_models_are_explicit(self):
        response = self.client.post("/analytics", json={"complaints":[{"description":"expired milk","category":"expired_product","district":"Pune","status":"submitted","createdAt":"2026-01-01T00:00:00Z"}]})
        self.assertEqual(response.status_code, 200)
        data = response.json(); self.assertIn("models", data); self.assertIn("status", data["models"])
        if not ml_service_instance.models: self.assertEqual(data["ml_status"], "unavailable")
    def test_empty_input_is_valid(self):
        response = self.client.post("/analytics", json={"complaints":[]})
        self.assertEqual(response.status_code, 200); self.assertIn("models", response.json())
    def test_forecast_is_explicit_when_history_is_insufficient(self):
        response = self.client.post("/analytics", json={"complaints":[{"createdAt":"2026-01-01T00:00:00Z"}]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["volume_forecast"]["status"], "unavailable")
if __name__ == "__main__": unittest.main()

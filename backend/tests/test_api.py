import os

os.environ.setdefault("ALLOW_IN_MEMORY_STORE", "true")
os.environ.setdefault("ALLOW_DEV_OTP", "true")

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ai_ocr_requires_auth():
    response = client.post("/ai-ocr/triage/analyze", json={"symptoms": ["fever"]})
    assert response.status_code == 401


def test_reports_require_auth():
    response = client.get("/reports/patient/whatsapp:+919999999999")
    assert response.status_code == 401


def test_alerts_require_auth():
    response = client.get("/alerts/active")
    assert response.status_code == 401


def test_routing_requires_auth():
    response = client.get("/routing/assignments")
    assert response.status_code == 401

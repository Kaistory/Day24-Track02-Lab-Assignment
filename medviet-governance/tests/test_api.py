# tests/test_api.py
import pytest
from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


class TestRawEndpoint:
    def test_admin_can_read_raw(self):
        r = client.get("/api/patients/raw", headers=auth("token-alice"))
        assert r.status_code == 200
        assert r.json()["count"] == 10

    def test_ml_engineer_cannot_read_raw(self):
        # bob là ml_engineer -> KHÔNG được đọc raw PII -> 403
        r = client.get("/api/patients/raw", headers=auth("token-bob"))
        assert r.status_code == 403

    def test_missing_token_returns_401(self):
        r = client.get("/api/patients/raw")
        assert r.status_code == 401

    def test_invalid_token_returns_401(self):
        r = client.get("/api/patients/raw", headers=auth("token-hacker"))
        assert r.status_code == 401


class TestAnonymizedEndpoint:
    def test_ml_engineer_can_read_anonymized(self):
        r = client.get("/api/patients/anonymized", headers=auth("token-bob"))
        assert r.status_code == 200

    def test_admin_can_read_anonymized(self):
        r = client.get("/api/patients/anonymized", headers=auth("token-alice"))
        assert r.status_code == 200

    def test_data_analyst_cannot_read_anonymized(self):
        r = client.get("/api/patients/anonymized", headers=auth("token-carol"))
        assert r.status_code == 403


class TestMetricsEndpoint:
    @pytest.mark.parametrize("token", ["token-alice", "token-bob", "token-carol"])
    def test_allowed_roles(self, token):
        r = client.get("/api/metrics/aggregated", headers=auth(token))
        assert r.status_code == 200
        assert "patients_by_condition" in r.json()

    def test_intern_denied(self):
        r = client.get("/api/metrics/aggregated", headers=auth("token-dave"))
        assert r.status_code == 403


class TestDeleteEndpoint:
    def test_admin_can_delete(self):
        r = client.delete("/api/patients/abc123", headers=auth("token-alice"))
        assert r.status_code == 200
        assert r.json()["status"] == "deleted"

    def test_ml_engineer_cannot_delete(self):
        r = client.delete("/api/patients/abc123", headers=auth("token-bob"))
        assert r.status_code == 403

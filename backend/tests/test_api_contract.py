from __future__ import annotations

import time
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.main import app
from app.schemas import ScanResult


def test_health_endpoint():
    with TestClient(app) as client:
        res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["service"] == "brandshield-backend"
    assert body["version"] == "1.0.0"
    assert "chromium_ready" in body
    assert "onnx_ready" in body
    assert "uptime_sec" in body


def test_benchmark_endpoint():
    with TestClient(app) as client:
        res = client.get("/api/v1/benchmark")
    assert res.status_code == 200
    body = res.json()
    assert "metrics_comparison" in body
    assert "failure_cases" in body


def test_scan_ssrf_blocked_returns_400():
    with TestClient(app) as client:
        res = client.post("/api/v1/scan", json={"url": "http://127.0.0.1/"})
    assert res.status_code == 400
    detail = res.json()["detail"]
    assert detail["code"] == "BLOCKED_IP"


def test_scan_cases_and_review_flow(tmp_path):
    with TestClient(app) as client:
        # Use isolated temp store and mocked browser capture so test is deterministic & offline
        from app.storage import CaseStore

        isolated_store = CaseStore(tmp_path)
        app.state.store = isolated_store
        app.state.scan_service.store = isolated_store

        fake_capture = SimpleNamespace(
            final_url="https://m0mo-nhanqua.example/",
            redirect_chain=["https://m0mo-nhanqua.example/"],
            status_code=200,
            screenshot_png=b"\x89PNG\r\n\x1a\nfake",
            screenshot_sha256="a" * 64,
            html="<html><body><form><input name='otp' /></form></body></html>",
            html_sha256="b" * 64,
            dom={
                "title": "Nhan qua MoMo",
                "forms": [{"bbox": {"x": 0.3, "y": 0.3, "w": 0.4, "h": 0.4}}],
                "inputs": [{"type": "text", "name": "otp", "placeholder": "Ma OTP"}],
            },
            tls={"valid": True, "issuer": "Test CA"},
            blocked_requests=[],
            blocked_request_count=0,
            page_errors=[],
            warnings=[],
            settle={},
            partial=False,
            timings={"sandbox_ms": 120.0},
        )
        app.state.scan_service.guard.validate_target = lambda parsed: SimpleNamespace(
            normalized_url="https://m0mo-nhanqua.example/",
            host="m0mo-nhanqua.example",
            port=443,
            resolved_ips=("93.184.216.34",),
            target=SimpleNamespace(is_ip_literal=False),
        )
        app.state.scan_service.manager.capture = AsyncMock(return_value=fake_capture)

        scan_res = client.post(
            "/api/v1/scan",
            json={"url": "https://m0mo-nhanqua.example/", "force_rescan": True},
        )
        assert scan_res.status_code == 200
        data = scan_res.json()
        # Validate strictly against ScanResult Pydantic schema
        parsed_result = ScanResult.model_validate(data)
        assert parsed_result.decision.verdict in {
            "IMPOSTOR_SUSPECTED",
            "ABSTAIN_NEEDS_REVIEW",
            "BENIGN",
        }
        assert parsed_result.signals.layer3_intention.has_credential_form is True
        assert "otp_6_digits" in parsed_result.signals.layer3_intention.sensitive_fields

        case_id = parsed_result.case_id

        # Check cases list
        list_res = client.get("/api/v1/cases")
        assert list_res.status_code == 200
        list_body = list_res.json()
        assert list_body["total"] == 1
        assert list_body["items"][0]["case_id"] == case_id

        # Check review PATCH
        rev_res = client.patch(
            f"/api/v1/cases/{case_id}/review",
            json={
                "status": "CONFIRMED_IMPOSTOR",
                "analyst_note": "Verified phishing form",
                "reviewed_by": "nam@brandshield.local",
            },
        )
        assert rev_res.status_code == 200
        assert rev_res.json()["review"]["status"] == "CONFIRMED_IMPOSTOR"

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.main import app
from app.schemas import ScanResult
from app.services.baseline import Tier1Analyzer
from app.services.decision import build_decision
from app.services.sandbox import SandboxError
from app.services.scan_service import _extract_preliminary_layer3, _map_layer1
from app.storage import CaseStore


def test_health_and_benchmark_endpoints():
    with TestClient(app) as client:
        h = client.get("/health")
        b = client.get("/api/v1/benchmark")
    assert h.status_code == 200 and h.json()["version"] == "1.0.0"
    assert b.status_code == 200 and "metrics_comparison" in b.json()


def test_ssrf_guard_blocks_internal_and_ipv4_compat_targets(tmp_path, monkeypatch):
    with TestClient(app) as client:
        for bad_url in ("http://127.0.0.1/", "http://[::127.0.0.1]/", "http://[::7f00:1]/"):
            res = client.post("/api/v1/scan", json={"url": bad_url})
            assert res.status_code == 400
            assert res.json()["detail"]["code"] == "BLOCKED_IP"

        isolated_store = CaseStore(tmp_path)
        monkeypatch.setattr(app.state, "store", isolated_store)
        monkeypatch.setattr(app.state.scan_service, "store", isolated_store)
        monkeypatch.setattr(
            app.state.scan_service.guard,
            "validate_target",
            lambda parsed: SimpleNamespace(
                normalized_url="https://redirect-ssrf.example/",
                host="redirect-ssrf.example",
                port=443,
                resolved_ips=("93.184.216.34",),
                target=SimpleNamespace(is_ip_literal=False),
            ),
        )
        monkeypatch.setattr(
            app.state.scan_service.manager,
            "capture",
            AsyncMock(side_effect=SandboxError("REQUEST_BLOCKED", "Blocked redirect")),
        )
        res = client.post("/api/v1/scan", json={"url": "https://redirect-ssrf.example/"})
        assert res.status_code == 200
        assert res.json()["capture"]["status"] == "BLOCKED_SSRF"
        assert isolated_store.get_cached_case("https://redirect-ssrf.example/") is None


def test_scan_cache_tls_bbox_and_review_flow(tmp_path, monkeypatch):
    with TestClient(app) as client:
        isolated_store = CaseStore(tmp_path)
        monkeypatch.setattr(app.state, "store", isolated_store)
        monkeypatch.setattr(app.state.scan_service, "store", isolated_store)
        fake_capture = SimpleNamespace(
            final_url="https://m0mo-nhanqua.example/",
            redirect_chain=[{"url": "https://m0mo-nhanqua.example/", "status": 200}],
            status_code=200,
            screenshot_png=b"\x89PNG\r\n\x1a\nfake",
            screenshot_sha256="a" * 64,
            html="<html><body><form><input name='otp' /></form></body></html>",
            html_sha256="b" * 64,
            dom={
                "title": "Nhan qua MoMo",
                "forms": [
                    {"action": "https://m0mo-nhanqua.example/search", "bbox": [0.0, 0.0, 1.0, 0.1], "inputs": [{"type": "text", "name": "q"}]},
                    {"action": "https://evil.example/steal", "bbox": [0.3, 0.3, 0.4, 0.4], "inputs": [{"type": "text", "name": "otp", "placeholder": "Ma OTP"}]},
                ],
                "inputs": [{"type": "text", "name": "q"}, {"type": "text", "name": "otp"}],
            },
            tls={"hostname_matches": True, "expired": False, "not_yet_valid": False, "self_signed": False, "issuer_org": "DigiCert Inc", "error": None},
            blocked_requests=[], blocked_request_count=0, page_errors=[], warnings=[], settle={}, partial=False, timings={"sandbox_ms": 120.0},
        )
        monkeypatch.setattr(
            app.state.scan_service.guard, "validate_target",
            lambda parsed: SimpleNamespace(normalized_url=parsed.normalized_url, host="m0mo-nhanqua.example", port=443, resolved_ips=("93.184.216.34",), target=SimpleNamespace(is_ip_literal=False)),
        )
        capture_mock = AsyncMock(return_value=fake_capture)
        monkeypatch.setattr(app.state.scan_service.manager, "capture", capture_mock)

        res = client.post("/api/v1/scan", json={"url": "https://m0mo-nhanqua.example/?phone=0901234567&token=secret123&tab=promo", "source": "CSKH_REPORT", "force_rescan": True})
        parsed = ScanResult.model_validate(res.json())
        assert parsed.source == "CSKH_REPORT"
        assert "0901234567" not in parsed.input_url and "secret123" not in parsed.input_url
        assert "tab=promo" in parsed.input_url
        assert parsed.capture.tls_valid is True and parsed.capture.tls_issuer == "DigiCert Inc"
        assert parsed.capture.redirect_chain == ["https://m0mo-nhanqua.example/"]
        assert parsed.signals.layer3_intention.form_bbox.x == 0.3
        assert parsed.signals.layer3_intention.external_form_action is True

        cached = client.post("/api/v1/scan", json={"url": "https://m0mo-nhanqua.example/?phone=0901234567&token=secret123&tab=promo", "source": "QR_GATEWAY"})
        assert cached.json()["case_id"] == parsed.case_id and cached.json()["source"] == "QR_GATEWAY" and capture_mock.call_count == 1
        assert client.get("/api/v1/cases").json()["total"] == 1
        rev = client.patch(f"/api/v1/cases/{parsed.case_id}/review", json={"status": "CONFIRMED_IMPOSTOR", "analyst_note": "OK", "reviewed_by": "nam@brandshield.local"})
        assert rev.status_code == 200 and rev.json()["review"]["status"] == "CONFIRMED_IMPOSTOR"


def test_layer1_layer3_and_decision_thresholds():
    assert _extract_preliminary_layer3({"forms": [], "inputs": [{"type": "text", "name": "shipping"}]})["has_credential_form"] is False
    assert "pin_6_digits" in _extract_preliminary_layer3({"forms": [], "inputs": [{"type": "text", "name": "pin_number"}]})["sensitive_fields"]
    assert _extract_preliminary_layer3({"forms": [{"action": "https://momo.vn/login", "bbox": [0.2, 0.2, 0.4, 0.4], "inputs": [{"type": "text", "name": "otp"}]}]}, host="momo.vn")["external_form_action"] is False

    t1 = Tier1Analyzer()
    assert build_decision(t1.analyze(host="shop.example.com", url="https://shop.example.com", dom={}, tls={}), {"has_credential_form": True, "sensitive_fields": ["phone", "password"]})["verdict"] == "BENIGN"
    assert build_decision(t1.analyze(host="news.example", url="https://news.example/a", dom={"title": "Khuyen mai", "text_excerpt": "MoMo nhan qua khan cap OTP"}, tls={}), {"has_credential_form": True, "sensitive_fields": ["otp_6_digits"], "external_form_action": False})["verdict"] == "ABSTAIN_NEEDS_REVIEW"
    assert build_decision(t1.analyze(host="namkiet.github.io", url="https://namkiet.github.io/c1/", dom={"title": "MoMo"}, tls={}), {"has_credential_form": True, "sensitive_fields": ["otp_6_digits"], "external_form_action": True})["verdict"] == "IMPOSTOR_SUSPECTED"
    assert _map_layer1(t1.analyze(host="xn--bcher-kva.de", url="https://xn--bcher-kva.de/", dom={}, tls={}))["homograph_detected"] is False
    assert _map_layer1(t1.analyze(host="momo-login.xyz", url="https://momo-login.xyz/", dom={}, tls={}))["suspicious_tld"] is True
    assert t1.analyze(host="vibrant.com", url="https://vibrant.com/", dom={}, tls={})["brand_match"] is None

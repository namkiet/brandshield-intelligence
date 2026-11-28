from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.main import app
from app.schemas import ScanResult
from app.services.baseline import Tier1Analyzer
from app.services.decision import build_contract_decision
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
        monkeypatch.setattr(app.state.scan_service.visual_matcher, "_loaded", True)
        monkeypatch.setattr(
            app.state.scan_service.visual_matcher,
            "match",
            lambda png, dom, host="": {
                "available": True,
                "score": 88,
                "brand_match": {"brand_id": "momo", "display_name": "MoMo", "similarity": 0.91},
                "logo_bbox": [0.4, 0.1, 0.16, 0.1],
                "duration_ms": 42.0,
            },
        )

        res = client.post("/api/v1/scan", json={"url": "https://m0mo-nhanqua.example/?phone=0901234567&token=secret123&tab=promo", "source": "CSKH_REPORT", "force_rescan": True})
        parsed = ScanResult.model_validate(res.json())
        assert parsed.source == "CSKH_REPORT"
        assert "0901234567" not in parsed.input_url and "secret123" not in parsed.input_url
        assert "tab=promo" in parsed.input_url
        assert parsed.capture.tls_valid is True and parsed.capture.tls_issuer == "DigiCert Inc"
        assert parsed.capture.redirect_chain == ["https://m0mo-nhanqua.example/"]
        assert parsed.signals.layer2_visual.detected_brand == "MoMo"
        assert parsed.signals.layer2_visual.matched_reference == "reference_brands/momo.png"
        assert parsed.signals.layer2_visual.logo_bbox is not None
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
    assert "otp_6_digits" in _extract_preliminary_layer3({"forms": [], "inputs": [{"type": "text", "placeholder": "Nhap ma xac thuc"}]})["sensitive_fields"]
    assert "phone" not in _extract_preliminary_layer3({"forms": [], "inputs": [{"type": "text", "name": "headphone_model"}]})["sensitive_fields"]
    assert "otp_6_digits" not in _extract_preliminary_layer3({"forms": [], "inputs": [{"type": "text", "name": "slotpage"}]})["sensitive_fields"]
    assert _extract_preliminary_layer3({"forms": [{"action": "https://s.example/search", "bbox": [0, 0, 1, 0.08], "inputs": [{"type": "text", "name": "q"}]}], "inputs": [{"type": "text", "name": "otp"}]})["form_bbox"] is None
    assert _extract_preliminary_layer3({"forms": [{"action": "https://momo.vn/login", "bbox": [0.2, 0.2, 0.4, 0.4], "inputs": [{"type": "text", "name": "otp"}]}]}, host="login.momo.vn")["external_form_action"] is False
    assert _extract_preliminary_layer3({"forms": [{"action": "https://shop.example/c", "bbox": [0, 0, 1, 1], "inputs": [{"type": "tel", "name": "phone"}]}]})["has_credential_form"] is False
    assert "card" in _extract_preliminary_layer3({"forms": [{"action": "https://shop.example/pay", "bbox": [0.1, 0.1, 0.4, 0.4], "inputs": [{"type": "text", "name": "card_number"}]}]})["sensitive_fields"]

    from app.config import load_settings
    from app.services.intention import IntentionAnalyzer

    ia = IntentionAnalyzer(load_settings())
    ia_res = ia.analyze(
        dom={"forms": [{"action": "https://hotel.example/", "inputs": [{"type": "text", "name": "pin"}]}], "inputs": [{"type": "text", "name": "experience"}, {"type": "text", "name": "hotel_name"}, {"type": "text", "name": "pin"}]},
        url="https://hotel.example/",
        host="hotel.example",
        tls={},
        tier1={},
        tier2={},
    )
    assert ia_res["features"]["card_fields"] == 0 and ia_res["features"]["phone_fields"] == 0
    assert ia_res["features"]["otp_fields"] == 0 and ia_res["features"]["pin_fields"] == 1
    assert ia_res["features"]["credential_form"] is True

    # Real build_contract_decision path (no dead helper)
    t1 = Tier1Analyzer()
    benign_d = build_contract_decision(
        t1.analyze(host="shop.example.com", url="https://shop.example.com", dom={}, tls={}),
        None,
        {"available": True, "score": 15, "label": "BENIGN", "features": {}},
    )
    assert benign_d["verdict"] == "BENIGN"

    # Non-brand high-lexical + ABSTAIN tier3 must stay ABSTAIN, not IMPOSTOR
    abstain_d = build_contract_decision(
        {"score": 68, "allowlisted": False, "brand_match": {"match_type": "brand_in_title"}, "signals": []},
        None,
        {"available": True, "score": 57, "label": "ABSTAIN", "features": {"brand_in_title": True}},
    )
    assert abstain_d["verdict"] == "ABSTAIN_NEEDS_REVIEW"

    # Domain/visual mismatch + IMPOSTOR tier3 -> IMPOSTOR_SUSPECTED
    imp_d = build_contract_decision(
        t1.analyze(host="m0mo-nhanqua.example", url="https://m0mo-nhanqua.example/", dom={"title": "MoMo"}, tls={}),
        None,
        {"available": True, "score": 78, "label": "IMPOSTOR", "features": {"brand_domain_mismatch": True}},
    )
    assert imp_d["verdict"] == "IMPOSTOR_SUSPECTED"
    assert _map_layer1(t1.analyze(host="xn--bcher-kva.de", url="https://xn--bcher-kva.de/", dom={}, tls={}))["homograph_detected"] is False
    assert _map_layer1(t1.analyze(host="momo-login.xyz", url="https://momo-login.xyz/", dom={}, tls={}))["suspicious_tld"] is True
    assert t1.analyze(host="vibrant.com", url="https://vibrant.com/", dom={}, tls={})["brand_match"] is None

    # P0 Modal + QR decoding
    modal_l3 = _extract_preliminary_layer3(
        {
            "forms": [],
            "modals": [{"bbox": [0.25, 0.2, 0.5, 0.5], "inputs": [{"type": "text", "name": "otp"}]}],
            "inputs": [{"type": "text", "name": "otp"}],
        },
        qr_codes=[{"text": "https://evil-qr.example/login?phone=0901234567", "type": "url", "bbox": None}],
    )
    assert modal_l3["has_modal"] is True and modal_l3["modal_credential_form"] is True
    assert modal_l3["form_bbox"]["x"] == 0.25
    assert modal_l3["qr_present"] is True and "0901234567" not in modal_l3["qr_urls"][0]

    from app.services.qr_decoder import _classify_qr_text
    assert _classify_qr_text("https://momo.vn") == "url"
    assert _classify_qr_text("00020101021238570010A000000727") == "vietqr"

from __future__ import annotations

import socket
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

import app.main as app_main
from app.main import app, settings
from app.services.sandbox import _build_pinned_request_args
from app.services.tls_probe import probe_tls
from app.services.url_guard import ScanRedactionContext, UrlGuard
from app.storage import CaseStore


def _minimal_case_payload(case_id: str, url: str, scanned_at: str) -> dict:
    return {
        "case_id": case_id,
        "input_url": url,
        "source": "QUICK_CHECK",
        "scanned_at": scanned_at,
        "capture": {"final_url": url, "final_host": "example.com"},
        "decision": {"verdict": "BENIGN", "risk_score": 10.0, "calibrated_prob": 0.1},
        "review": {"status": "PENDING", "analyst_note": "", "reviewed_by": None, "reviewed_at": None},
        "evidence_summary": {"sha256_hash": "a" * 64},
    }


def test_api_key_protects_cases_review_and_artifacts(tmp_path: Path, monkeypatch) -> None:
    store = CaseStore(tmp_path)
    patched_settings = replace(settings, api_key="secret-key-123")
    monkeypatch.setattr(app_main, "settings", patched_settings)
    monkeypatch.setattr(app.state, "settings", patched_settings, raising=False)
    monkeypatch.setattr(app.state, "store", store, raising=False)
    monkeypatch.setattr(app.state, "browser_manager", None, raising=False)
    monkeypatch.setattr(app.state, "scan_service", None, raising=False)

    client = TestClient(app)

    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/cases").status_code == 401
    assert client.get("/api/v1/cases", headers={"x-api-key": "wrong"}).status_code == 401
    assert client.patch("/api/v1/cases/case_1/review", json={"status": "CONFIRMED_IMPOSTOR", "analyst_note": "ok", "reviewed_by": "a"}).status_code == 401
    assert client.get("/api/v1/artifacts/case_1/screenshot").status_code == 401
    assert client.get("/api/v1/artifacts/case_1/html").status_code == 401

    assert client.get("/api/v1/cases", headers={"x-api-key": "secret-key-123"}).status_code == 200
    assert client.get("/api/v1/cases", headers={"Authorization": "Bearer secret-key-123"}).status_code == 200
    assert client.get("/api/v1/artifacts/case_1/screenshot", headers={"x-api-key": "secret-key-123"}).status_code == 404

    # Local fallback screenshot URL carries a case-bound HMAC ?sig= token for <img> tags
    signed_store = CaseStore(tmp_path, api_key="secret-key-123")
    monkeypatch.setattr(app.state, "store", signed_store, raising=False)
    signed_url = signed_store.save_screenshot("case_1", b"\x89PNG\r\n\x1a\nok", sync_supabase=False)
    assert "?sig=" in signed_url
    assert client.get(signed_url).status_code == 200
    sig_part = signed_url.split("?sig=", 1)[1]
    assert client.get(f"/api/v1/artifacts/case_2/screenshot?sig={sig_part}").status_code == 401
    assert client.get("/api/v1/artifacts/case_1/screenshot?sig=1.deadbeef").status_code == 401


def test_supabase_upload_uses_signed_url_never_public(tmp_path: Path, monkeypatch) -> None:
    store = CaseStore(tmp_path, supabase_url="https://demo.supabase.co", supabase_key="sb-secret")

    upload_resp = MagicMock()
    upload_resp.raise_for_status = MagicMock()

    sign_resp = MagicMock()
    sign_resp.raise_for_status = MagicMock()
    sign_resp.json.return_value = {"signedURL": "/object/sign/scan-screenshots/case_1.png?token=abc"}

    with patch("app.storage.httpx.post", side_effect=[upload_resp, sign_resp]) as mock_post:
        url = store.upload_screenshot_to_supabase("case_1", b"png-bytes")

    assert url == "https://demo.supabase.co/storage/v1/object/sign/scan-screenshots/case_1.png?token=abc"
    assert "/object/public/" not in url
    assert mock_post.call_args_list[1].kwargs["json"] == {"expiresIn": 7 * 86400}

    # If signing fails, save_screenshot falls back to private API artifact path
    sign_fail = MagicMock()
    sign_fail.raise_for_status.side_effect = RuntimeError("sign failed")
    with patch("app.storage.httpx.post", side_effect=[upload_resp, sign_fail]):
        fallback = store.save_screenshot("case_2", b"png-bytes", sync_supabase=True)
    assert fallback == "/api/v1/artifacts/case_2/screenshot"


def test_retention_cleanup_deletes_expired_rows_and_files(tmp_path: Path) -> None:
    store = CaseStore(tmp_path, retention_days=7)
    old_ts = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
    fresh_ts = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()

    store._hydrate_local(_minimal_case_payload("case_old", "https://old.example", old_ts), expires_at=old_ts)
    store._hydrate_local(_minimal_case_payload("case_new", "https://new.example", fresh_ts), expires_at=fresh_ts)
    store.save_screenshot("case_old", b"oldpng", sync_supabase=False)
    store.save_html("case_old", "<html>old</html>")
    store.save_screenshot("case_new", b"newpng", sync_supabase=False)
    store.save_html("case_new", "<html>new</html>")

    removed = store.cleanup_expired()
    assert removed == 1
    assert store.get_case("case_old") is None
    assert store.get_case("case_new") is not None
    assert store.screenshot_path("case_old") is None
    assert store.html_path("case_old") is None
    assert store.screenshot_path("case_new") is not None
    assert store.html_path("case_new") is not None


def test_redaction_preserves_registered_domain_and_brand_metadata() -> None:
    url = "https://evil.example/login?auth=momo&token=SECRET_TOK_999"
    redactor = ScanRedactionContext.from_scan(urls=[url])

    sanitized = redactor.redact_url(url)
    assert "auth=redacted_" in sanitized
    assert "SECRET_TOK_999" not in sanitized

    redacted = redactor.redact_obj(
        {
            "registered_domain": "momo.vn",
            "brand_id": "momo",
            "note": f"seen {url}",
        }
    )
    assert redacted["registered_domain"] == "momo.vn"
    assert redacted["brand_id"] == "momo"
    assert "auth=redacted_" in redacted["note"]
    assert "SECRET_TOK_999" not in redacted["note"]


def test_pinned_request_args_and_probe_tls_pin_ip() -> None:
    pinned_url, headers, extensions = _build_pinned_request_args(
        "https://evil.example:8443/login?a=1",
        "93.184.216.34",
        {"Host": "ignored", "User-Agent": "ua", "Content-Length": "99"},
    )
    assert pinned_url == "https://93.184.216.34:8443/login?a=1"
    assert headers["Host"] == "evil.example:8443"
    assert "Content-Length" not in headers
    assert extensions == {"sni_hostname": "evil.example"}

    captured: dict = {}

    class _DummySock:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_create_connection(addr, timeout=None):  # noqa: ANN001, ANN202
        captured["addr"] = addr
        return _DummySock()

    def fake_wrap(self, sock, server_hostname=None):  # noqa: ANN001, ANN202
        captured["server_hostname"] = server_hostname
        raise RuntimeError("stop-after-sni")

    with (
        patch("app.services.tls_probe.socket.create_connection", side_effect=fake_create_connection),
        patch("app.services.tls_probe.ssl.SSLContext.wrap_socket", new=fake_wrap),
    ):
        res = probe_tls("https://evil.example/", pinned_ip="93.184.216.34")

    assert captured["addr"] == ("93.184.216.34", 443)
    assert captured["server_hostname"] == "evil.example"
    assert "stop-after-sni" in (res.get("error") or "")


def test_issue_35_update_review_preserves_supabase_screenshot_url(tmp_path: Path) -> None:
    store = CaseStore(tmp_path, supabase_url="https://demo.supabase.co", supabase_key="sb-secret")
    case_id = "case_35"
    local_payload = _minimal_case_payload(case_id, "https://a.test/", datetime.now(timezone.utc).isoformat())
    local_payload["capture"]["screenshot_url"] = f"/api/v1/artifacts/{case_id}/screenshot"
    store._hydrate_local(local_payload)

    fresh_sb_url = f"https://demo.supabase.co/storage/v1/object/sign/scan-screenshots/{case_id}.png?token=fresh"
    sb_payload = _minimal_case_payload(case_id, "https://a.test/", local_payload["scanned_at"])
    sb_payload["capture"]["screenshot_url"] = fresh_sb_url

    get_resp = MagicMock()
    get_resp.raise_for_status = MagicMock()
    get_resp.json.return_value = [{"payload": sb_payload}]

    patched_bodies: list[dict] = []

    def fake_patch(url, **kwargs):  # noqa: ANN001, ANN202
        patched_bodies.append(kwargs.get("json") or {})
        r = MagicMock()
        r.raise_for_status = MagicMock()
        return r

    with patch("app.storage.httpx.get", return_value=get_resp), patch("app.storage.httpx.patch", side_effect=fake_patch):
        store.update_review(case_id, status="MARKED_BENIGN", analyst_note="ok", reviewed_by="secops")

    assert len(patched_bodies) == 1
    assert patched_bodies[0]["payload"]["capture"]["screenshot_url"] == fresh_sb_url
    assert patched_bodies[0]["payload"]["review"]["status"] == "MARKED_BENIGN"
    assert store.get_case(case_id)["capture"]["screenshot_url"] == fresh_sb_url


def test_issue_36_dns_rebinding_pinned_ip_prevents_toctou() -> None:
    dns_calls = 0

    def fake_getaddrinfo(host, port, type=0):  # noqa: ANN001, ANN202, A002
        nonlocal dns_calls
        dns_calls += 1
        ip = "93.184.216.34" if dns_calls == 1 else "127.0.0.1"
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port))]

    connect_targets: list[tuple[str, int]] = []

    class _DummySock:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_create_connection(addr, timeout=None):  # noqa: ANN001, ANN202
        connect_targets.append(addr)
        return _DummySock()

    def fake_wrap(self, sock, server_hostname=None):  # noqa: ANN001, ANN202
        raise RuntimeError("stop-after-sni")

    with (
        patch("app.services.url_guard.socket.getaddrinfo", side_effect=fake_getaddrinfo),
        patch("app.services.tls_probe.socket.create_connection", side_effect=fake_create_connection),
        patch("app.services.tls_probe.ssl.SSLContext.wrap_socket", new=fake_wrap),
    ):
        guard_res = UrlGuard().validate("https://rebind.example/")
        probe_tls("https://rebind.example/", pinned_ip=guard_res.resolved_ips[0])

    assert guard_res.resolved_ips == ("93.184.216.34",)
    assert connect_targets == [("93.184.216.34", 443)]

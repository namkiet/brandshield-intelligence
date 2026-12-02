"""Privacy & reflected-secret redaction tests for ScanService + CaseStore + SummaryGenerator."""
from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.config import load_settings
from app.services import url_guard
from app.services.sandbox import SandboxCapture
from app.services.scan_service import ScanService, compute_canonical_sha256
from app.services.url_guard import ScanRedactionContext, UrlGuard, sanitize_url
from app.storage import CaseStore


class _FakeGuard(UrlGuard):
    def resolve(self, host: str, port: int) -> tuple[str, ...]:
        return ("93.184.216.34",)


def _make_capture(*, sensitive: bool) -> SandboxCapture:
    if sensitive:
        reflected_url = "https://portal.example.com/reset?token=AUDIT_TOKEN_123&phone=0901234567#FRAG_SECRET_999"
        redirect_url = "https://sso.example.net/cb?session_id=REDIRECT_TOK_777"
        return SandboxCapture(
            requested_url=reflected_url,
            final_url=reflected_url,
            redirect_chain=[{"url": redirect_url, "status": 302}, {"url": reflected_url, "status": 200}],
            status_code=200,
            tls={"hostname_matches": True, "expired": False, "self_signed": False, "error": None},
            screenshot_png=b"\x89PNG\r\n\x1a\nfake_png_bytes",
            screenshot_sha256="a" * 64,
            html=(
                '<html><head><title>Reset password AUDIT_TOKEN_123</title></head>'
                '<body><a href="https://portal.example.com/reset?token=AUDIT_TOKEN_123&amp;phone=0901234567">Reset</a>'
                '<p>Encoded: AUDIT_TOKEN_123%20ok Frag: FRAG_SECRET_999 Redir: REDIRECT_TOK_777</p></body></html>'
            ),
            html_sha256="c" * 64,
            dom={
                "title": "Reset password - AUDIT_TOKEN_123",
                "text_excerpt": f"Welcome to portal.example.com Reset password {reflected_url} {redirect_url}",
                "text_length": 120,
                "counts": {"forms": 0, "inputs": 0, "iframes": 0},
                "inputs": [],
                "forms": [],
                "buttons": [],
            },
            blocked_requests=[],
            blocked_request_count=0,
            page_errors=[],
            warnings=[],
            partial=False,
            settle={},
            dialogs=[{"type": "alert", "message": f"Confirm {reflected_url}"}],
            opened_pages=[{"url": redirect_url, "title": "SSO REDIRECT_TOK_777"}],
            timings={"sandbox_ms": 42},
        )
    return SandboxCapture(
        requested_url="https://clean.example.com/home",
        final_url="https://clean.example.com/home",
        redirect_chain=[{"url": "https://clean.example.com/home", "status": 200}],
        status_code=200,
        tls={"hostname_matches": True, "expired": False, "self_signed": False, "error": None},
        screenshot_png=b"\x89PNG\r\n\x1a\nclean_png",
        screenshot_sha256="b" * 64,
        html="<html><head><title>Clean Merchant</title></head><body>Hello world</body></html>",
        html_sha256="d" * 64,
        dom={
            "title": "Clean Merchant",
            "text_excerpt": "Clean merchant storefront accepting payments.",
            "text_length": 45,
            "counts": {"forms": 0, "inputs": 0, "iframes": 0},
            "inputs": [],
            "forms": [],
            "buttons": [],
        },
        blocked_requests=[],
        blocked_request_count=0,
        page_errors=[],
        warnings=[],
        partial=False,
        settle={},
        dialogs=[],
        opened_pages=[],
        timings={"sandbox_ms": 25},
    )


@pytest.mark.asyncio
async def test_reflected_url_secrets_redacted_across_ai_sqlite_html_and_screenshot_blocked(tmp_path: Path) -> None:
    url = "https://portal.example.com/reset?token=AUDIT_TOKEN_123&phone=0901234567#FRAG_SECRET_999"
    capture = _make_capture(sensitive=True)
    captured_posts: list[dict] = []

    async def fake_post(self, post_url, **kwargs):  # noqa: ANN001, ANN202
        captured_posts.append({"url": str(post_url), "json": kwargs.get("json")})
        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        if "generativelanguage.googleapis.com" in str(post_url):
            mock_resp.json.return_value = {
                "candidates": [{"content": {"parts": [{"text": "Ket luan an toan cho portal.example.com"}]}}]
            }
        else:
            mock_resp.json.return_value = {
                "choices": [{"message": {"content": "Ket luan Groq cho portal.example.com"}}]
            }
        return mock_resp

    for provider_env in (
        {"gemini_api_key": "FAKE_GEMINI_KEY", "gemini_api_keys": ("FAKE_GEMINI_KEY",), "groq_api_key": "", "groq_api_keys": ()},
        {"gemini_api_key": "", "gemini_api_keys": (), "groq_api_key": "FAKE_GROQ_KEY", "groq_api_keys": ()},
        {"gemini_api_key": "", "gemini_api_keys": (), "groq_api_key": "", "groq_api_keys": ()},
    ):
        captured_posts.clear()
        settings = replace(
            load_settings(),
            data_dir=tmp_path / f"data_{bool(provider_env['gemini_api_key'])}_{bool(provider_env['groq_api_key'])}",
            visual_enabled=False,
            **provider_env,
        )
        store = CaseStore(settings.data_dir)
        browser = MagicMock()
        browser.capture = AsyncMock(return_value=capture)
        service = ScanService(settings, browser, store, _FakeGuard())

        with patch("httpx.AsyncClient.post", new=fake_post):
            result = await service.scan(url, force_rescan=True)

        # 1. AI request payloads (Gemini / Groq) must not leak reflected secrets, while keeping benign context
        if provider_env["gemini_api_key"] or provider_env["groq_api_key"]:
            assert len(captured_posts) == 1
            payload_str = json.dumps(captured_posts[0]["json"], ensure_ascii=False)
            for secret in ("AUDIT_TOKEN_123", "0901234567", "FRAG_SECRET_999", "REDIRECT_TOK_777"):
                assert secret not in payload_str
            assert "portal.example.com" in payload_str
            assert "Reset password" in payload_str
        else:
            assert len(captured_posts) == 0

        # 2. API result, SQLite record, dialogs, opened_pages, and saved HTML must be redacted
        cid = result["case_id"]
        stored = store.get_case(cid)
        assert stored is not None
        html_path = store.html_path(cid)
        assert html_path is not None
        saved_html = html_path.read_text(encoding="utf-8")

        for serialized in (
            json.dumps(result, ensure_ascii=False),
            json.dumps(stored, ensure_ascii=False),
            saved_html,
        ):
            for secret in ("AUDIT_TOKEN_123", "0901234567", "FRAG_SECRET_999", "REDIRECT_TOK_777"):
                assert secret not in serialized

        assert "portal.example.com" in saved_html

        # 3. Screenshot must NOT be saved when reflected secrets exist; sha256 matches privacy policy
        assert result["capture"]["screenshot_url"] is None
        assert store.screenshot_path(cid) is None
        expected_hash = compute_canonical_sha256(
            final_url=result["capture"]["final_url"],
            scanned_at=result["scanned_at"],
            screenshot_sha256="REDACTED_FOR_PRIVACY",
            signals=result["signals"],
        )
        assert result["evidence_summary"]["sha256_hash"] == expected_hash


@pytest.mark.asyncio
async def test_clean_page_still_saves_screenshot_and_matches_hash(tmp_path: Path) -> None:
    settings = replace(
        load_settings(),
        data_dir=tmp_path / "clean_data",
        visual_enabled=False,
        gemini_api_key="",
        gemini_api_keys=(),
        groq_api_key="",
        groq_api_keys=(),
    )
    store = CaseStore(settings.data_dir)
    browser = MagicMock()
    browser.capture = AsyncMock(return_value=_make_capture(sensitive=False))
    service = ScanService(settings, browser, store, _FakeGuard())

    result = await service.scan("https://clean.example.com/home", force_rescan=True)
    cid = result["case_id"]
    assert result["capture"]["screenshot_url"] is not None
    assert store.screenshot_path(cid) is not None
    expected_hash = compute_canonical_sha256(
        final_url=result["capture"]["final_url"],
        scanned_at=result["scanned_at"],
        screenshot_sha256="b" * 64,
        signals=result["signals"],
    )
    assert result["evidence_summary"]["sha256_hash"] == expected_hash


@pytest.mark.asyncio
async def test_benign_fragments_spa_routes_and_asset_cachebusters_keep_screenshot(tmp_path: Path) -> None:
    for idx, (scan_url, html_body) in enumerate((
        ("https://shop.example.com/products#sale", '<html><body><a href="#sale">Big sale today</a></body></html>'),
        ("https://merchant.example.com/#/login", '<html><body><p>Welcome to merchant portal</p></body></html>'),
        (
            "https://cdn.example.com/index",
            '<html><head><script src="https://cdn.example.com/app.js?v=0123456789abcdef01234567"></script></head><body>OK</body></html>',
        ),
    )):
        settings = replace(
            load_settings(),
            data_dir=tmp_path / f"benign_{idx}",
            visual_enabled=False,
            gemini_api_key="",
            gemini_api_keys=(),
            groq_api_key="",
            groq_api_keys=(),
        )
        store = CaseStore(settings.data_dir)
        cap = replace(_make_capture(sensitive=False), requested_url=scan_url, final_url=scan_url, html=html_body)
        browser = MagicMock()
        browser.capture = AsyncMock(return_value=cap)
        service = ScanService(settings, browser, store, _FakeGuard())

        res = await service.scan(scan_url, force_rescan=True)
        assert res["capture"]["screenshot_url"] is not None
        assert store.screenshot_path(res["case_id"]) is not None
        saved_html = store.html_path(res["case_id"]).read_text(encoding="utf-8")
        assert "redacted_" not in saved_html


@pytest.mark.asyncio
async def test_path_token_and_qr_token_are_redacted_and_block_screenshot(tmp_path: Path) -> None:
    settings = replace(
        load_settings(),
        data_dir=tmp_path / "path_qr",
        visual_enabled=False,
        gemini_api_key="",
        gemini_api_keys=(),
        groq_api_key="",
        groq_api_keys=(),
    )
    store = CaseStore(settings.data_dir)
    path_url = "https://portal.example.com/reset/AUDIT_TOKEN_123"
    cap = replace(
        _make_capture(sensitive=False),
        requested_url=path_url,
        final_url=path_url,
        redirect_chain=[{"url": path_url, "status": 200}],
        html='<html><body><p>Token AUDIT_TOKEN_123 and QR QRTOKEN9999</p></body></html>',
        dom={
            "title": "Reset",
            "text_excerpt": "Token AUDIT_TOKEN_123 and QR QRTOKEN9999",
            "text_length": 42,
            "counts": {"forms": 0, "inputs": 0, "iframes": 0},
            "inputs": [],
            "forms": [],
            "buttons": [],
        },
    )
    browser = MagicMock()
    browser.capture = AsyncMock(return_value=cap)
    service = ScanService(settings, browser, store, _FakeGuard())

    with patch("app.services.scan_service.decode_qr_codes", return_value=[{"type": "url", "text": "https://qr.example.com/p?token=QRTOKEN9999"}]):
        res = await service.scan(path_url, force_rescan=True)

    serialized = json.dumps(res, ensure_ascii=False)
    saved_html = store.html_path(res["case_id"]).read_text(encoding="utf-8")
    assert "AUDIT_TOKEN_123" not in serialized
    assert "QRTOKEN9999" not in serialized
    assert "AUDIT_TOKEN_123" not in saved_html
    assert "QRTOKEN9999" not in saved_html
    assert res["capture"]["screenshot_url"] is None
    assert store.screenshot_path(res["case_id"]) is None


def test_guard_detects_callback_fragments_hex12_and_short_jwts() -> None:
    jwt_tok = "eyJhbGciOiJIUzI1NiJ9.e30.abc"
    ctx = ScanRedactionContext.from_scan(
        urls=["https://portal.example.com/app#/callback?access_token=FRAGTOKEN9001"]
    )
    assert ctx.has_primary_secrets()
    assert "FRAGTOKEN9001" not in json.dumps(
        ctx.redact_obj({"html": "callback access_token=FRAGTOKEN9001"}), ensure_ascii=False
    )

    assert "abcdef123456" not in sanitize_url(
        "https://portal.example.com/account/abcdef123456"
    )
    assert jwt_tok not in sanitize_url(f"https://portal.example.com/verify/{jwt_tok}")


@pytest.mark.asyncio
async def test_p2_callback_fragments_and_short_path_tokens_never_reach_api_db_html_or_llm(
    tmp_path: Path,
) -> None:
    jwt_tok = "eyJhbGciOiJIUzI1NiJ9.e30.abc"
    callback_url = "https://portal.example.com/app#/callback?access_token=FRAGTOKEN9001"
    cases = [
        ("callback_reflected", callback_url, callback_url, "FRAGTOKEN9001", True),
        ("callback_clean_final", callback_url, "https://portal.example.com/app", "FRAGTOKEN9001", False),
        (
            "hex12_non_sensitive_parent",
            "https://portal.example.com/account/abcdef123456",
            "https://portal.example.com/account/abcdef123456",
            "abcdef123456",
            True,
        ),
        (
            "short_jwt_signature",
            f"https://portal.example.com/verify/{jwt_tok}",
            f"https://portal.example.com/verify/{jwt_tok}",
            jwt_tok,
            True,
        ),
    ]

    for idx, (label, scan_url, final_url, secret, reflected) in enumerate(cases):
        captured_posts: list[dict] = []

        async def fake_post(self, post_url, **kwargs):  # noqa: ANN001, ANN202
            captured_posts.append({"url": str(post_url), "json": kwargs.get("json")})
            mock_resp = MagicMock()
            mock_resp.raise_for_status = MagicMock()
            mock_resp.json.return_value = {
                "choices": [{"message": {"content": "Ket luan an toan cho portal.example.com"}}]
            }
            return mock_resp

        settings = replace(
            load_settings(),
            data_dir=tmp_path / f"p2_{idx}_{label}",
            visual_enabled=False,
            gemini_api_key="",
            gemini_api_keys=(),
            groq_api_key="FAKE_GROQ_KEY",
            groq_api_keys=(),
        )
        store = CaseStore(settings.data_dir)
        html = (
            f"<html><body><p>Echo {secret}</p></body></html>"
            if reflected
            else "<html><body><p>Clean page</p></body></html>"
        )
        dom = {
            "title": f"Page {secret}" if reflected else "Clean page",
            "text_excerpt": f"Echo {secret}" if reflected else "Clean page",
            "text_length": 40,
            "counts": {"forms": 0, "inputs": 0, "iframes": 0},
            "inputs": [],
            "forms": [],
            "buttons": [],
        }
        cap = replace(
            _make_capture(sensitive=False),
            requested_url=scan_url,
            final_url=final_url,
            redirect_chain=[{"url": final_url, "status": 200}],
            html=html,
            dom=dom,
        )
        browser = MagicMock()
        browser.capture = AsyncMock(return_value=cap)
        service = ScanService(settings, browser, store, _FakeGuard())

        with patch("httpx.AsyncClient.post", new=fake_post):
            res = await service.scan(scan_url, force_rescan=True)

        stored = store.get_case(res["case_id"])
        assert stored is not None
        saved_html = store.html_path(res["case_id"]).read_text(encoding="utf-8")

        for serialized in (
            json.dumps(res, ensure_ascii=False),
            json.dumps(stored, ensure_ascii=False),
            saved_html,
        ):
            assert secret not in serialized, f"{label} leaked {secret}"

        assert len(captured_posts) == 1, label
        llm_payload = json.dumps(captured_posts[0]["json"], ensure_ascii=False)
        assert secret not in llm_payload, f"{label} leaked {secret} to LLM"

        # Any URL-derived secret blocks the screenshot, even when the final URL
        # no longer carries the fragment or the secret is not reflected.
        assert res["capture"]["screenshot_url"] is None, label
        assert store.screenshot_path(res["case_id"]) is None, label


@pytest.mark.asyncio
async def test_spa_route_fragment_lowercase_hex_and_jwt_path_tokens_redacted(tmp_path: Path) -> None:
    jwt_tok = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTYifQ.abcdef123456"
    for idx, (scan_url, secret) in enumerate((
        ("https://portal.example.com/app#/callback?access_token=FRAGTOKEN9001", "FRAGTOKEN9001"),
        ("https://portal.example.com/reset/abcdef123456", "abcdef123456"),
        (f"https://portal.example.com/verify/{jwt_tok}", jwt_tok),
    )):
        settings = replace(
            load_settings(),
            data_dir=tmp_path / f"edge_{idx}",
            visual_enabled=False,
            gemini_api_key="",
            gemini_api_keys=(),
            groq_api_key="",
            groq_api_keys=(),
        )
        store = CaseStore(settings.data_dir)
        cap = replace(
            _make_capture(sensitive=False),
            requested_url=scan_url,
            final_url=scan_url,
            redirect_chain=[{"url": scan_url, "status": 200}],
            html=f"<html><body><p>Reflected {secret}</p></body></html>",
            dom={
                "title": f"Page {secret}",
                "text_excerpt": f"Reflected {secret}",
                "text_length": 32,
                "counts": {"forms": 0, "inputs": 0, "iframes": 0},
                "inputs": [],
                "forms": [],
                "buttons": [],
            },
        )
        browser = MagicMock()
        browser.capture = AsyncMock(return_value=cap)
        service = ScanService(settings, browser, store, _FakeGuard())

        res = await service.scan(scan_url, force_rescan=True)
        serialized = json.dumps(res, ensure_ascii=False)
        saved_html = store.html_path(res["case_id"]).read_text(encoding="utf-8")
        assert secret not in serialized
        assert secret not in saved_html
        assert res["capture"]["screenshot_url"] is None
        assert store.screenshot_path(res["case_id"]) is None


def test_sanitize_url_and_redactor_share_one_salted_hash(monkeypatch) -> None:
    """P3: sanitize_url must use the same salted HMAC as ScanRedactionContext."""
    monkeypatch.setattr(url_guard, "_DEFAULT_SALT", b"unit-test-salt")
    token = "AUDIT_TOKEN_123"
    url = f"https://portal.example.com/reset/{token}?token={token}"

    salted = f"redacted_{hmac.new(b'unit-test-salt', token.encode(), hashlib.sha256).hexdigest()[:8]}"
    unsalted = f"redacted_{hashlib.sha256(token.encode()).hexdigest()[:8]}"

    sanitized = sanitize_url(url)
    ctx = ScanRedactionContext.from_scan(urls=[url])

    assert salted in sanitized
    assert salted in ctx.redact_url(url)
    assert ctx.redact_text(token) == salted
    assert unsalted not in sanitized
    assert unsalted not in ctx.redact_url(url)
    # Stable within the process so case caching keeps working.
    assert sanitize_url(url) == sanitized


def test_benign_query_keys_are_not_redacted_while_credential_keys_are() -> None:
    benign = (
        "https://shop.example.com/item?id=77&author=nam&keyword=shoes"
        "&postcode=70000&zipcode=70000&hotel=abc&design=retro&monkey=business"
    )
    out = sanitize_url(benign)
    for pair in (
        "author=nam",
        "keyword=shoes",
        "postcode=70000",
        "zipcode=70000",
        "hotel=abc",
        "design=retro",
        "monkey=business",
    ):
        assert pair in out, pair
    assert "redacted_" not in out

    for secret_url in (
        "https://portal.example.com/cb?access_token=ACCESS_TOKEN_9001",
        "https://portal.example.com/cb?verification_code=123456",
        "https://portal.example.com/cb?authorization=Bearer%20abc123xyz",
        "https://portal.example.com/cb?sessionId=SESSIONTOKEN777",
        "https://portal.example.com/cb?apiKey=APIKEYVALUE123",
        "https://portal.example.com/cb?phone=0901234567",
    ):
        assert "redacted_" in sanitize_url(secret_url), secret_url


def test_p2_edge_tokens_uppercase_hex_padded_jwt_encoded_path_and_fragment_route() -> None:
    assert "ABCDEF123456" not in sanitize_url(
        "https://portal.example.com/account/ABCDEF123456"
    )
    assert "redacted_" in sanitize_url(
        "https://portal.example.com/account/ABCDEF123456"
    )

    padded_jwt = "eyJhbGciOiJIUzI1NiJ9.e30.abc="
    assert padded_jwt not in sanitize_url(f"https://portal.example.com/verify/{padded_jwt}")

    jwe = "eyJhbGciOiJSU0EtT0FFUCJ9.eyJhIjoiYiJ9.a.b.c.d"
    assert jwe not in sanitize_url(f"https://portal.example.com/x/{jwe}")

    encoded_hex = "https://portal.example.com/reset/ABCDEF%31%32%33%34%35%36"
    encoded_out = sanitize_url(encoded_hex)
    assert "ABCDEF%31%32%33%34%35%36" not in encoded_out
    assert "redacted_" in encoded_out

    # JWT under a cache-buster query key is still a credential.
    jwt_param = "https://portal.example.com/app?v=eyJhbGciOiJIUzI1NiJ9.e30.abc"
    assert "eyJhbGciOiJIUzI1NiJ9" not in sanitize_url(jwt_param)

    ctx = ScanRedactionContext.from_scan(
        urls=["https://portal.example.com/app#/callback/FRAGTOKEN9001"]
    )
    assert ctx.has_primary_secrets()
    assert "FRAGTOKEN9001" not in json.dumps(
        ctx.redact_obj({"echo": "FRAGTOKEN9001"}), ensure_ascii=False
    )


def test_sanitize_url_drops_userinfo_credentials() -> None:
    out = sanitize_url("https://user:pass@portal.example.com/reset?token=TOKEN123456")
    assert "user:pass" not in out
    assert out.startswith("https://portal.example.com/")

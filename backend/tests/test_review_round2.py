"""Regression tests for PR #20 round-2 hardening (fragment cache, negative cache, Supabase count resilience)."""
from __future__ import annotations

import asyncio
import io
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx
from PIL import Image

from app.config import load_settings
from app.services.sandbox import SandboxCapture, SandboxError
from app.services.scan_service import ScanService
from app.services.url_guard import UrlGuard
from app.storage import CaseStore

_PNG = io.BytesIO()
Image.new("RGB", (1280, 720), (255, 255, 255)).save(_PNG, format="PNG")
PNG = _PNG.getvalue()


class _FakeGuard(UrlGuard):
    def resolve(self, host: str, port: int) -> tuple[str, ...]:
        return ("93.184.216.34",)


def _capture(target, *, title: str = "page") -> SandboxCapture:  # noqa: ANN001
    return SandboxCapture(
        requested_url=target.normalized_url,
        final_url=target.normalized_url,
        status_code=200,
        screenshot_png=PNG,
        screenshot_sha256="a" * 64,
        html=f"<html><head><title>{title}</title></head><body>{title}</body></html>",
        html_sha256="b" * 64,
        dom={
            "title": title,
            "text_excerpt": f"{title} " * 60,
            "text_length": 800,
            "counts": {"forms": 0, "inputs": 0, "iframes": 0},
            "inputs": [],
            "forms": [],
            "buttons": [],
            "images": [],
        },
        redirect_chain=[{"url": target.normalized_url, "status": 200}],
        tls={"hostname_matches": True, "expired": False, "self_signed": False, "error": None},
        blocked_requests=[],
        blocked_request_count=0,
        page_errors=[],
        warnings=[],
        partial=False,
        settle={},
        timings={"sandbox_ms": 10},
        dialogs=[],
        opened_pages=[],
    )


class _FragmentAwareManager:
    def __init__(self) -> None:
        self.calls = 0

    async def capture(self, target):  # noqa: ANN001, ANN201
        self.calls += 1
        fragment = target.normalized_url.split("#", 1)[1] if "#" in target.normalized_url else ""
        return _capture(target, title=f"page /{fragment}")


def _settings(tmp_path: Path, tag: str):
    return replace(
        load_settings(),
        data_dir=tmp_path / tag,
        visual_enabled=False,
        gemini_api_key="",
        gemini_api_keys=(),
        groq_api_key="",
        groq_api_keys=(),
    )


def _payload(case_id: str, url: str, scanned_at: str = "2026-12-02T10:00:00+07:00") -> dict:
    return {
        "case_id": case_id,
        "scanned_at": scanned_at,
        "input_url": url,
        "source": "QUICK_CHECK",
        "capture": {"status": "OK", "final_url": url, "redirect_chain": [url]},
        "signals": {"layer1_lexical": {}, "layer2_visual": {}, "layer3_intention": {}},
        "decision": {"verdict": "BENIGN", "risk_score": 10.0, "calibrated_prob": 0.1},
        "evidence_summary": {"sha256_hash": "x" * 64},
        "review": {"status": "PENDING"},
    }


def test_fragment_scan_must_not_poison_cache_for_bare_url(tmp_path: Path) -> None:
    manager = _FragmentAwareManager()
    service = ScanService(
        _settings(tmp_path, "frag"), manager, CaseStore(tmp_path / "frag"), _FakeGuard()
    )

    first = asyncio.run(service.scan("https://a.test/#/admin", force_rescan=True))
    second = asyncio.run(service.scan("https://a.test/"))

    assert first["case_id"] != second["case_id"]
    assert manager.calls == 2


def test_failed_capture_unreachable_cached_but_timeout_is_not(tmp_path: Path) -> None:
    settings = _settings(tmp_path, "neg")
    unreachable_calls = {"n": 0}
    timeout_calls = {"n": 0}

    class _CountingUnreachable:
        async def capture(self, target):  # noqa: ANN001, ANN201
            unreachable_calls["n"] += 1
            raise SandboxError("NAVIGATION_FAILED", "unreachable")

    class _CountingTimeout:
        async def capture(self, target):  # noqa: ANN001, ANN201
            timeout_calls["n"] += 1
            raise SandboxError("NAVIGATION_TIMEOUT", "timed out")

    store = CaseStore(settings.data_dir)
    svc_unreach = ScanService(settings, _CountingUnreachable(), store, _FakeGuard())
    r1 = asyncio.run(svc_unreach.scan("https://dead.test/"))
    r2 = asyncio.run(svc_unreach.scan("https://dead.test/"))
    assert unreachable_calls["n"] == 1
    assert r1["case_id"] == r2["case_id"]

    svc_timeout = ScanService(settings, _CountingTimeout(), store, _FakeGuard())
    t1 = asyncio.run(svc_timeout.scan("https://slow.test/"))
    t2 = asyncio.run(svc_timeout.scan("https://slow.test/"))
    assert timeout_calls["n"] == 2
    assert t1["case_id"] != t2["case_id"]


def test_list_cases_survives_a_count_query_failure(tmp_path: Path) -> None:
    def fake_get(url, **kwargs):  # noqa: ANN001, ANN202
        params = kwargs.get("params") or {}
        resp = MagicMock()
        resp.headers = {}
        if params.get("select") == "verdict" and params.get("verdict"):
            resp.status_code = 400
            resp.raise_for_status.side_effect = RuntimeError("HTTP 400")
            return resp
        resp.status_code = 200
        resp.raise_for_status = lambda: None
        resp.headers = {"content-range": "0-0/37"}
        resp.json.return_value = [
            {
                "verdict": "IMPOSTOR_SUSPECTED",
                "payload": _payload("case_20261202_000000_bbbbbb", "https://x.test/"),
            }
        ]
        return resp

    store = CaseStore(
        tmp_path / "sb", supabase_url="https://fake.supabase.co", supabase_key="k"
    )
    with patch.object(httpx, "get", side_effect=fake_get):
        result = store.list_cases()

    assert result["total"] == 37
    assert len(result["items"]) == 1

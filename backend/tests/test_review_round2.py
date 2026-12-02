"""Reproducible regressions for the second backend review (Dec 2026).

Every test here documents a *current* failure. They are marked xfail so the
suite stays green; remove the marker once the underlying bug is fixed and the
test starts passing (strict=True turns an unexpected pass into a failure, which
is the reminder to drop it).

Run only these:
    python -m pytest tests/test_review_round2.py -rxX
"""
from __future__ import annotations

import io
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.config import load_settings
from app.main import app
from app.services.decision import build_contract_decision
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
    """Serves a different page per URL fragment and counts captures."""

    def __init__(self) -> None:
        self.calls = 0

    async def capture(self, target):  # noqa: ANN001, ANN201
        self.calls += 1
        fragment = target.normalized_url.split("#", 1)[1] if "#" in target.normalized_url else ""
        return _capture(target, title=f"page /{fragment}")


class _FailingManager:
    async def capture(self, target):  # noqa: ANN001, ANN201
        raise SandboxError("NAVIGATION_FAILED", "boom")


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

    first = __import__("asyncio").run(service.scan("https://a.test/#/admin", force_rescan=True))
    second = __import__("asyncio").run(service.scan("https://a.test/"))

    assert first["case_id"] != second["case_id"]
    assert manager.calls == 2


@pytest.mark.xfail(strict=True, reason="expired rows and artifacts are never deleted")
def test_expired_cases_and_artifacts_are_pruned(tmp_path: Path) -> None:
    store = CaseStore(tmp_path / "prune")
    store.save_case(_payload("case_20261202_000000_aaaaaa", "https://dead.test/"), 0)
    store.save_html("case_20261202_000000_aaaaaa", "<html></html>")

    assert store.list_cases()["total"] == 0
    assert store.get_case("case_20261202_000000_aaaaaa") is None


def test_failed_capture_is_negatively_cached(tmp_path: Path) -> None:
    settings = _settings(tmp_path, "neg")
    calls = {"n": 0}

    class CountingFailure(_FailingManager):
        async def capture(self, target):  # noqa: ANN001, ANN201
            calls["n"] += 1
            raise SandboxError("NAVIGATION_FAILED", "boom")

    service = ScanService(settings, CountingFailure(), CaseStore(settings.data_dir), _FakeGuard())
    first = __import__("asyncio").run(service.scan("https://dead.test/"))
    second = __import__("asyncio").run(service.scan("https://dead.test/"))

    assert calls["n"] == 1
    assert first["case_id"] == second["case_id"]


@pytest.mark.xfail(strict=True, reason="canonical evidence hash includes scanned_at, so it is never reproducible")
def test_canonical_evidence_hash_is_reproducible(tmp_path: Path) -> None:
    manager = _FragmentAwareManager()
    service = ScanService(
        _settings(tmp_path, "hash"), manager, CaseStore(tmp_path / "hash"), _FakeGuard()
    )
    first = __import__("asyncio").run(service.scan("https://a.test/", force_rescan=True))
    second = __import__("asyncio").run(service.scan("https://a.test/", force_rescan=True))

    assert first["evidence_summary"]["sha256_hash"] == second["evidence_summary"]["sha256_hash"]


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


@pytest.mark.xfail(strict=True, reason="contract drops is_preliminary/missing_tiers from final_verdict")
def test_decision_surfaces_missing_tiers() -> None:
    decision = build_contract_decision(
        {"score": 46, "label": "ABSTAIN", "signals": []},
        {"available": False, "score": 0, "brand_match": None},
        {"available": False, "score": 0},
    )
    assert decision.get("is_preliminary") is True
    assert "tier2_visual" in (decision.get("missing_tiers") or [])


@pytest.mark.xfail(strict=True, reason="no authentication on /api/v1/cases or the review route")
def test_case_review_requires_authentication(tmp_path: Path) -> None:
    store = CaseStore(tmp_path / "api")
    store.save_case(_payload("case_20261202_010101_aaaaaa", "https://phish.test/login"))
    app.state.store = store

    client = TestClient(app)
    assert client.get("/api/v1/cases").status_code in (401, 403)
    response = client.patch(
        "/api/v1/cases/case_20261202_010101_aaaaaa/review",
        json={"status": "MARKED_BENIGN", "analyst_note": "anonymous"},
    )
    assert response.status_code in (401, 403)

from __future__ import annotations

import asyncio
import hmac
import ipaddress
import json
import logging
import os
import re
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from .config import APP_DIR, load_settings
from .schemas import ReviewRequest, ScanRequest, ScanResult
from .services.sandbox import BrowserManager
from .services.scan_service import ScanRejectedError, ScanService
from .services.url_guard import ScanRedactionContext, UrlGuard, sanitize_url
from .storage import CaseStore, verify_artifact_token

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("brandshield")

settings = load_settings()
_STARTED_AT = time.monotonic()
_CASE_ID_RE = re.compile(r"^case_[0-9A-Za-z_]+$")
_BRAND_ID_RE = re.compile(r"^[a-z0-9_-]{1,40}$")
_SCAN_RATE_LIMIT = os.getenv("BRANDSHIELD_SCAN_RATE_LIMIT", "10/minute")
_TRUST_PROXY_DEFAULT = "true" if os.getenv("SPACE_ID") else "false"
_TRUST_PROXY = os.getenv("BRANDSHIELD_TRUST_PROXY", _TRUST_PROXY_DEFAULT).strip().lower() in {
    "1",
    "true",
    "yes",
}
try:
    _TRUSTED_PROXY_HOPS = max(0, int(os.getenv("BRANDSHIELD_TRUSTED_PROXY_HOPS", "1")))
except ValueError:
    _TRUSTED_PROXY_HOPS = 1


def _client_ip(request: Request) -> str:
    peer = get_remote_address(request)
    if not _TRUST_PROXY or _TRUSTED_PROXY_HOPS <= 0:
        return peer
    forwarded = request.headers.get("x-forwarded-for", "")
    if not forwarded:
        return peer
    chain = [p.strip() for p in forwarded.split(",") if p.strip()]
    chain.append(peer)
    if len(chain) < _TRUSTED_PROXY_HOPS + 1:
        return peer
    candidate = chain[-(_TRUSTED_PROXY_HOPS + 1)]
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return peer


limiter = Limiter(key_func=_client_ip)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.allow_private_targets:
        logger.warning(
            "BRANDSHIELD_ALLOW_PRIVATE=true — SSRF guard is disabled for private ranges. "
            "Never use this on the public deployment."
        )

    store = CaseStore(
        settings.data_dir,
        supabase_url=settings.supabase_url,
        supabase_key=settings.supabase_service_role_key,
        supabase_bucket=settings.supabase_storage_bucket,
        retention_days=settings.retention_days,
        api_key=settings.api_key,
    )
    removed = await asyncio.to_thread(store.cleanup_expired)
    if removed:
        logger.info("Cleaned up %d expired scan cases on startup", removed)
    guard = UrlGuard(
        max_url_length=settings.max_url_length,
        allowed_ports=settings.allowed_ports,
        allow_private=settings.allow_private_targets,
    )
    manager = BrowserManager(settings, guard)
    service = ScanService(settings, manager, store, guard)

    app.state.settings = settings
    app.state.store = store
    app.state.browser_manager = manager
    app.state.scan_service = service

    try:
        await manager.start()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Sandbox browser is not ready at startup: %s", exc)

    app.state.warmup_task = None
    if settings.visual_enabled:
        app.state.warmup_task = asyncio.create_task(
            asyncio.to_thread(service.visual_matcher.warmup)
        )

    yield
    if app.state.warmup_task is not None and not app.state.warmup_task.done():
        app.state.warmup_task.cancel()
    await service.drain_background_tasks(timeout=10.0)
    await manager.stop()


app = FastAPI(
    title="BrandShield Intelligence API",
    version=settings.version,
    description="Pre-transaction Anti-Phishing & Brand Impersonation API (v1.0.0).",
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def _rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        headers={"Retry-After": "60"},
        content={
            "detail": {
                "code": "RATE_LIMITED",
                "message": f"Vượt quá giới hạn tần suất quét ({_SCAN_RATE_LIMIT}). Vui lòng thử lại sau.",
                "detail": str(exc.detail),
            }
        },
    )

origins = list(settings.cors_origins) or ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    return response


_LAB_UI_DIR = APP_DIR / "lab_ui"
if _LAB_UI_DIR.is_dir():
    app.mount("/lab", StaticFiles(directory=str(_LAB_UI_DIR), html=True), name="lab_ui")


@app.get("/", include_in_schema=False)
async def root_lab_ui():
    index_path = _LAB_UI_DIR / "index.html"
    if index_path.is_file():
        return FileResponse(index_path)
    return {"service": "brandshield-backend", "docs": "/api/docs"}


@app.get("/health")
async def health() -> dict:
    manager = getattr(app.state, "browser_manager", None)
    service = getattr(app.state, "scan_service", None)
    onnx_ready = bool(service is not None and service.visual_matcher.ready)
    visual_error = service.visual_matcher.error if service is not None else None
    return {
        "status": "ok" if manager is not None and manager.ready else "degraded",
        "service": "brandshield-backend",
        "version": settings.version,
        "chromium_ready": bool(manager is not None and manager.ready),
        "onnx_ready": onnx_ready,
        "visual_error": visual_error,
        "uptime_sec": round(time.monotonic() - _STARTED_AT, 1),
    }


@app.post("/api/v1/scan", response_model=ScanResult)
@limiter.limit(_SCAN_RATE_LIMIT)
async def scan(request: Request, payload: ScanRequest):
    service: ScanService = app.state.scan_service
    try:
        return await service.scan(
            payload.url,
            source=payload.source,
            force_rescan=payload.force_rescan,
        )
    except ScanRejectedError as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "code": exc.code,
                "message": exc.message,
                "detail": exc.detail,
            },
        ) from exc
    except Exception as exc:  # noqa: BLE001
        safe_url = sanitize_url(payload.url)
        logger.exception("Unhandled scan error for %s", safe_url)
        safe_detail = ScanRedactionContext.from_scan(urls=[payload.url]).redact_text(str(exc)[:300])
        raise HTTPException(
            status_code=500,
            detail={
                "code": "INTERNAL_ERROR",
                "message": "Lỗi xử lý scan.",
                "detail": safe_detail,
            },
        ) from exc


def _require_api_key(request: Request) -> None:
    expected = getattr(getattr(request.app.state, "settings", None), "api_key", None) or settings.api_key
    if not expected:
        return
    provided = (request.headers.get("x-api-key") or "").strip()
    if not provided:
        auth = (request.headers.get("authorization") or "").strip()
        if auth.lower().startswith("bearer "):
            provided = auth[7:].strip()
    if not provided or not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/api/v1/cases", dependencies=[Depends(_require_api_key)])
async def list_cases(
    verdict: str | None = Query(default=None),
    review_status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict:
    store: CaseStore = app.state.store
    return await asyncio.to_thread(
        store.list_cases,
        verdict=verdict,
        review_status=review_status,
        limit=limit,
        offset=offset,
    )


@app.patch("/api/v1/cases/{case_id}/review", dependencies=[Depends(_require_api_key)])
async def review_case(case_id: str, payload: ReviewRequest) -> dict:
    if not _CASE_ID_RE.fullmatch(case_id):
        raise HTTPException(status_code=404, detail="Case not found")
    store: CaseStore = app.state.store
    updated = await asyncio.to_thread(
        store.update_review,
        case_id,
        status=payload.status,
        analyst_note=payload.analyst_note,
        reviewed_by=payload.reviewed_by,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return updated


@app.get("/api/v1/benchmark")
async def get_benchmark():
    results_path = settings.benchmark_dir / "benchmark_results.json"
    if results_path.is_file():
        return JSONResponse(json.loads(results_path.read_text(encoding="utf-8")))

    contract_path = settings.shared_dir / "api_contract.json"
    if contract_path.is_file():
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        benchmark = contract.get("mock_data", {}).get("benchmark")
        if benchmark is not None:
            return JSONResponse(benchmark)

    raise HTTPException(status_code=404, detail="Benchmark data not found")


@app.get("/api/v1/brands/{brand_id}/reference")
async def get_brand_reference(brand_id: str):
    if not _BRAND_ID_RE.fullmatch(brand_id):
        raise HTTPException(status_code=404, detail="Brand reference not found")
    ref_dir = APP_DIR / "data" / "reference_brands"
    for ext, media in ((".png", "image/png"), (".jpg", "image/jpeg"), (".webp", "image/webp")):
        path = ref_dir / f"{brand_id}{ext}"
        if path.is_file():
            return FileResponse(
                path,
                media_type=media,
                headers={"Cache-Control": "public, max-age=86400"},
            )
    raise HTTPException(status_code=404, detail="Brand reference not found")


@app.get("/api/v1/artifacts/{case_id}/screenshot")
async def get_screenshot(case_id: str, request: Request):
    expected = getattr(getattr(request.app.state, "settings", None), "api_key", None) or settings.api_key
    if expected:
        sig = request.query_params.get("sig", "")
        if not (sig and verify_artifact_token(case_id, sig, expected)):
            _require_api_key(request)
    if not _CASE_ID_RE.fullmatch(case_id):
        raise HTTPException(status_code=404, detail="Artifact not found")
    store: CaseStore = app.state.store
    path = store.screenshot_path(case_id)
    if path is None:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return FileResponse(
        path,
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=3600"},
    )


@app.get("/api/v1/artifacts/{case_id}/html", dependencies=[Depends(_require_api_key)])
async def get_html(case_id: str):
    if not _CASE_ID_RE.fullmatch(case_id):
        raise HTTPException(status_code=404, detail="Artifact not found")
    store: CaseStore = app.state.store
    path = store.html_path(case_id)
    if path is None:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return FileResponse(
        path,
        media_type="text/plain",
        headers={
            "Content-Disposition": f'attachment; filename="{case_id}.html"',
            "Cache-Control": "no-store",
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.port, reload=False)

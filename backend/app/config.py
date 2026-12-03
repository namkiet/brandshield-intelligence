from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
APP_DIR = Path(__file__).resolve().parent

load_dotenv(BACKEND_DIR / ".env")

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    shared_dir: Path
    benchmark_dir: Path
    allow_private_targets: bool
    max_url_length: int
    allowed_ports: tuple[int, ...]
    nav_timeout_ms: int
    screenshot_timeout_ms: int
    settle_timeout_ms: int
    settle_no_skeleton_timeout_ms: int
    capture_budget_ms: int
    scan_timeout_s: int
    max_concurrent_scans: int
    max_requests_per_scan: int
    max_html_bytes: int
    user_agent: str
    cors_origins: tuple[str, ...]
    port: int
    supabase_url: str | None
    supabase_service_role_key: str | None
    supabase_storage_bucket: str
    gemini_api_key: str | None
    gemini_api_keys: tuple[str, ...]
    gemini_model: str
    groq_api_key: str | None
    groq_model: str
    summary_timeout_s: int
    visual_enabled: bool
    visual_model: str
    visual_max_candidates: int
    visual_min_score: int
    visual_torch_threads: int
    visual_reference_dir: Path
    visual_reference_include_variants: bool
    tier3_model_path: str
    groq_api_keys: tuple[str, ...] = ()
    api_key: str | None = None
    retention_days: int = 7
    version: str = "1.0.0"


def load_settings() -> Settings:
    data_dir = Path(
        os.getenv("BRANDSHIELD_DATA_DIR", str(BACKEND_DIR / "data"))
    ).expanduser().resolve()
    origins = os.getenv(
        "ALLOWED_ORIGINS",
        os.getenv(
            "BRANDSHIELD_CORS_ORIGINS",
            "http://localhost:3000,https://brandshield-intelligence.vercel.app",
        ),
    )
    scan_timeout_s = _env_int(
        "SCAN_TIMEOUT_SEC",
        _env_int("BRANDSHIELD_SCAN_TIMEOUT_S", 25),
    )
    max_concurrent = _env_int(
        "MAX_CONCURRENT_BROWSERS",
        _env_int("BRANDSHIELD_MAX_CONCURRENT_SCANS", 2),
    )
    return Settings(
        data_dir=data_dir,
        shared_dir=Path(os.getenv("BRANDSHIELD_SHARED_DIR", str(REPO_ROOT / "shared"))),
        benchmark_dir=Path(os.getenv("BRANDSHIELD_BENCHMARK_DIR", str(REPO_ROOT / "benchmark"))),
        allow_private_targets=_env_bool("BRANDSHIELD_ALLOW_PRIVATE", False),
        max_url_length=_env_int("BRANDSHIELD_MAX_URL_LENGTH", 2048),
        allowed_ports=(80, 443),
        nav_timeout_ms=_env_int("BRANDSHIELD_NAV_TIMEOUT_MS", 6000),
        screenshot_timeout_ms=_env_int("BRANDSHIELD_SCREENSHOT_TIMEOUT_MS", 3000),
        settle_timeout_ms=_env_int("BRANDSHIELD_SETTLE_TIMEOUT_MS", 3800),
        settle_no_skeleton_timeout_ms=_env_int(
            "BRANDSHIELD_SETTLE_NO_SKELETON_TIMEOUT_MS", 1800
        ),
        capture_budget_ms=_env_int("BRANDSHIELD_CAPTURE_BUDGET_MS", 5500),
        scan_timeout_s=scan_timeout_s,
        max_concurrent_scans=max_concurrent,
        max_requests_per_scan=_env_int("BRANDSHIELD_MAX_REQUESTS_PER_SCAN", 300),
        max_html_bytes=_env_int("BRANDSHIELD_MAX_HTML_BYTES", 800_000),
        user_agent=os.getenv("BRANDSHIELD_USER_AGENT", DEFAULT_USER_AGENT),
        cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
        port=_env_int("PORT", 7860),
        supabase_url=os.getenv("SUPABASE_URL") or None,
        supabase_service_role_key=os.getenv("SUPABASE_SERVICE_ROLE_KEY") or None,
        supabase_storage_bucket=os.getenv(
            "SUPABASE_STORAGE_BUCKET", "scan-screenshots"
        ),
        gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
        gemini_api_keys=tuple(
            dict.fromkeys(
                k.strip()
                for k in (
                    (os.getenv("GEMINI_API_KEYS", "") + "," + os.getenv("GEMINI_API_KEY", "")).split(",")
                )
                if k.strip()
            )
        ),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-flash-latest"),
        groq_api_key=(
            os.getenv("GROQ_API_KEY")
            or next((k.strip() for k in os.getenv("GROQ_API_KEYS", "").split(",") if k.strip()), None)
        ),
        groq_api_keys=tuple(
            dict.fromkeys(
                k.strip()
                for k in (
                    (os.getenv("GROQ_API_KEYS", "") + "," + os.getenv("GROQ_API_KEY", "")).split(",")
                )
                if k.strip()
            )
        ),
        groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        summary_timeout_s=_env_int("BRANDSHIELD_SUMMARY_TIMEOUT_S", 15),
        visual_enabled=_env_bool("BRANDSHIELD_VISUAL_ENABLED", True),
        visual_model=os.getenv(
            "BRANDSHIELD_VISUAL_MODEL", "google/siglip2-base-patch16-224"
        ),
        visual_max_candidates=_env_int("BRANDSHIELD_VISUAL_MAX_CANDIDATES", 6),
        visual_min_score=_env_int("BRANDSHIELD_VISUAL_MIN_SCORE", 35),
        visual_torch_threads=_env_int("BRANDSHIELD_VISUAL_TORCH_THREADS", 4),
        visual_reference_dir=Path(
            os.getenv("BRANDSHIELD_REFERENCE_DIR")
            or str(APP_DIR / "data" / "reference_brands")
        ).expanduser().resolve(),
        visual_reference_include_variants=_env_bool(
            "BRANDSHIELD_REFERENCE_INCLUDE_VARIANTS", False
        ),
        tier3_model_path=os.getenv("BRANDSHIELD_TIER3_MODEL_PATH", ""),
        api_key=(os.getenv("BRANDSHIELD_API_KEY") or "").strip() or None,
        retention_days=max(0, _env_int("BRANDSHIELD_RETENTION_DAYS", 7)),
    )

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import sqlite3
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

VN_TZ = timezone(timedelta(hours=7))
logger = logging.getLogger(__name__)


def _to_utc_iso(value: str | datetime) -> str:
    if isinstance(value, datetime):
        dt = value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    raw = str(value).strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except ValueError:
        return raw


def sign_artifact_token(case_id: str, api_key: str, *, ttl_s: int = 3600) -> str:
    exp = int(time.time()) + max(60, int(ttl_s))
    mac = hmac.new(api_key.encode("utf-8"), f"{case_id}:{exp}".encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return f"{exp}.{mac}"


def verify_artifact_token(case_id: str, token: str, api_key: str) -> bool:
    exp_str, sep, mac = (token or "").strip().partition(".")
    if not sep or not exp_str.isdigit() or int(exp_str) < int(time.time()):
        return False
    expected = hmac.new(
        api_key.encode("utf-8"),
        f"{case_id}:{exp_str}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:24]
    return hmac.compare_digest(mac, expected)


class CaseStore:
    """Case & artifact store: uses Supabase Postgres/Storage when configured, SQLite locally."""

    def __init__(
        self,
        data_dir: Path,
        *,
        supabase_url: str | None = None,
        supabase_key: str | None = None,
        supabase_bucket: str = "scan-screenshots",
        retention_days: int = 7,
        api_key: str | None = None,
    ) -> None:
        self.data_dir = data_dir
        self.screenshots_dir = data_dir / "screenshots"
        self.html_dir = data_dir / "html"
        self.db_path = data_dir / "brandshield.sqlite3"
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.html_dir.mkdir(parents=True, exist_ok=True)
        sb_url = (supabase_url or "").strip().rstrip("/")
        if sb_url.endswith("/rest/v1"):
            sb_url = sb_url[: -len("/rest/v1")].rstrip("/")
        self.supabase_url = sb_url or None
        self.supabase_key = supabase_key or None
        self.supabase_bucket = supabase_bucket or "scan-screenshots"
        self.retention_days = max(0, int(retention_days))
        self.api_key = (api_key or "").strip() or None
        self._sb_counts_cache: tuple[float, dict[str, int]] | None = None
        self._sb_counts_ttl_s: float = 15.0
        self._init_db()

    @property
    def supabase_enabled(self) -> bool:
        return bool(self.supabase_url and self.supabase_key)

    def _sb_headers(self, *, content_type: str = "application/json") -> dict[str, str]:
        return {
            "apikey": self.supabase_key or "",
            "Authorization": f"Bearer {self.supabase_key or ''}",
            "Content-Type": content_type,
        }

    @staticmethod
    def _parse_content_range_total(resp: httpx.Response, *, fallback: int) -> int:
        headers = getattr(resp, "headers", None)
        if not headers:
            return fallback
        raw = headers.get("content-range") if hasattr(headers, "get") else None
        if not isinstance(raw, str) or "/" not in raw:
            return fallback
        total_part = raw.rsplit("/", 1)[-1].strip()
        if total_part.isdigit():
            return int(total_part)
        return fallback

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _init_db(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS scan_cases (
                    case_id TEXT PRIMARY KEY,
                    input_url TEXT NOT NULL,
                    final_url TEXT,
                    source TEXT NOT NULL DEFAULT 'QUICK_CHECK',
                    verdict TEXT NOT NULL,
                    risk_score REAL NOT NULL,
                    calibrated_prob REAL NOT NULL,
                    review_status TEXT NOT NULL DEFAULT 'PENDING',
                    analyst_note TEXT DEFAULT '',
                    reviewed_by TEXT,
                    reviewed_at TEXT,
                    sha256_hash TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    scanned_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_scan_cases_input_url ON scan_cases(input_url)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_scan_cases_scanned_at ON scan_cases(scanned_at DESC)"
            )

    def save_case(
        self,
        result: dict,
        ttl_minutes: float = 15,
        *,
        sync_supabase: bool = True,
    ) -> str:
        decision = result.get("decision") or {}
        capture = result.get("capture") or {}
        review = result.get("review") or {}
        evidence = result.get("evidence_summary") or {}
        now = datetime.now(timezone.utc)
        expires_at = (now + timedelta(minutes=ttl_minutes)).isoformat()

        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO scan_cases (
                    case_id, input_url, final_url, source, verdict,
                    risk_score, calibrated_prob, review_status, analyst_note,
                    reviewed_by, reviewed_at, sha256_hash, payload,
                    scanned_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result["case_id"],
                    result["input_url"],
                    capture.get("final_url"),
                    result.get("source", "QUICK_CHECK"),
                    decision.get("verdict", "ABSTAIN_NEEDS_REVIEW"),
                    float(decision.get("risk_score", 0.0)),
                    float(decision.get("calibrated_prob", 0.0)),
                    review.get("status", "PENDING"),
                    review.get("analyst_note", ""),
                    review.get("reviewed_by"),
                    review.get("reviewed_at"),
                    evidence.get("sha256_hash", ""),
                    json.dumps(result, ensure_ascii=False),
                    result["scanned_at"],
                    expires_at,
                ),
            )
        self._sb_counts_cache = None

        if sync_supabase and self.supabase_enabled:
            self.sync_case_to_supabase(result, expires_at)
        return expires_at

    def upload_and_patch_screenshot_url(self, case_id: str, png: bytes) -> str | None:
        """Upload screenshot PNG to Supabase Storage and PATCH only payload.capture.screenshot_url.

        Never touches review_* columns so a concurrent HITL review cannot be overwritten.
        """
        if not self.supabase_enabled:
            return None
        uploaded_url = self.upload_screenshot_to_supabase(case_id, png)
        if uploaded_url is None:
            return None

        updated_payload: dict | None = None
        try:
            with self._connect() as connection:
                row = connection.execute(
                    "SELECT payload FROM scan_cases WHERE case_id = ?",
                    (case_id,),
                ).fetchone()
                if row is not None:
                    updated_payload = json.loads(row["payload"])
                    capture = dict(updated_payload.get("capture") or {})
                    capture["screenshot_url"] = uploaded_url
                    updated_payload["capture"] = capture
                    connection.execute(
                        "UPDATE scan_cases SET payload = ? WHERE case_id = ?",
                        (json.dumps(updated_payload, ensure_ascii=False), case_id),
                    )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Local SQLite screenshot_url update failed: %s", type(exc).__name__)

        if updated_payload is not None:
            try:
                httpx.patch(
                    f"{self.supabase_url}/rest/v1/scan_cases?case_id=eq.{case_id}",
                    headers=self._sb_headers(),
                    json={"payload": updated_payload},
                    timeout=5.0,
                ).raise_for_status()
            except Exception as exc:  # noqa: BLE001
                logger.warning("Supabase screenshot_url patch failed: %s", type(exc).__name__)
        return uploaded_url

    def sync_case_to_supabase(
        self,
        result: dict,
        expires_at: str,
    ) -> None:
        if not self.supabase_enabled:
            return
        decision = result.get("decision") or {}
        capture = result.get("capture") or {}
        review = result.get("review") or {}
        evidence = result.get("evidence_summary") or {}
        try:
            row = {
                "case_id": result["case_id"],
                "input_url": result["input_url"],
                "final_url": capture.get("final_url"),
                "source": result.get("source", "QUICK_CHECK"),
                "verdict": decision.get("verdict", "ABSTAIN_NEEDS_REVIEW"),
                "risk_score": float(decision.get("risk_score", 0.0)),
                "calibrated_prob": float(decision.get("calibrated_prob", 0.0)),
                "review_status": review.get("status", "PENDING"),
                "analyst_note": review.get("analyst_note", ""),
                "reviewed_by": review.get("reviewed_by"),
                "reviewed_at": review.get("reviewed_at"),
                "sha256_hash": evidence.get("sha256_hash", ""),
                "payload": result,
                "scanned_at": result["scanned_at"],
                "expires_at": expires_at,
            }
            resp = httpx.post(
                f"{self.supabase_url}/rest/v1/scan_cases",
                headers={
                    **self._sb_headers(),
                    "Prefer": "resolution=merge-duplicates",
                },
                json=row,
                timeout=5.0,
            )
            if resp.status_code == 400 and "expires_at" in row:
                fallback_row = {k: v for k, v in row.items() if k != "expires_at"}
                resp = httpx.post(
                    f"{self.supabase_url}/rest/v1/scan_cases",
                    headers={
                        **self._sb_headers(),
                        "Prefer": "resolution=merge-duplicates",
                    },
                    json=fallback_row,
                    timeout=5.0,
                )
            resp.raise_for_status()
            self._sb_counts_cache = None
        except Exception as exc:  # noqa: BLE001
            logger.warning("Supabase save_case failed (SQLite kept): %s", type(exc).__name__)

    def _hydrate_local(self, payload: dict, *, expires_at: str | None = None) -> None:
        decision = payload.get("decision") or {}
        review = payload.get("review") or {}
        capture = payload.get("capture") or {}
        evidence = payload.get("evidence_summary") or {}
        exp = (
            _to_utc_iso(expires_at)
            if expires_at
            else (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
        )
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO scan_cases (
                    case_id, input_url, final_url, source, verdict,
                    risk_score, calibrated_prob, review_status, analyst_note,
                    reviewed_by, reviewed_at, sha256_hash, payload,
                    scanned_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload["case_id"],
                    payload["input_url"],
                    capture.get("final_url"),
                    payload.get("source", "QUICK_CHECK"),
                    decision.get("verdict", "ABSTAIN_NEEDS_REVIEW"),
                    float(decision.get("risk_score", 0.0)),
                    float(decision.get("calibrated_prob", 0.0)),
                    review.get("status", "PENDING"),
                    review.get("analyst_note", ""),
                    review.get("reviewed_by"),
                    review.get("reviewed_at"),
                    evidence.get("sha256_hash", ""),
                    json.dumps(payload, ensure_ascii=False),
                    payload["scanned_at"],
                    exp,
                ),
            )

    def get_cached_case(self, input_url: str) -> dict | None:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT payload FROM scan_cases
                WHERE input_url = ? AND expires_at > ?
                ORDER BY scanned_at DESC
                LIMIT 1
                """,
                (input_url, now_iso),
            ).fetchone()
        if row is not None:
            return json.loads(row["payload"])

        if self.supabase_enabled:
            try:
                resp = httpx.get(
                    f"{self.supabase_url}/rest/v1/scan_cases",
                    headers=self._sb_headers(),
                    params={
                        "input_url": f"eq.{input_url}",
                        "expires_at": f"gt.{now_iso}",
                        "order": "scanned_at.desc",
                        "limit": "1",
                        "select": "payload,expires_at",
                    },
                    timeout=5.0,
                )
                if resp.status_code == 400:
                    resp = httpx.get(
                        f"{self.supabase_url}/rest/v1/scan_cases",
                        headers=self._sb_headers(),
                        params={
                            "input_url": f"eq.{input_url}",
                            "order": "scanned_at.desc",
                            "limit": "1",
                            "select": "payload,scanned_at",
                        },
                        timeout=5.0,
                    )
                resp.raise_for_status()
                items = resp.json()
                if isinstance(items, list) and items and isinstance(items[0].get("payload"), dict):
                    item0 = items[0]
                    if "expires_at" not in item0 and item0.get("scanned_at"):
                        scanned_dt = datetime.fromisoformat(str(item0["scanned_at"]))
                        if scanned_dt + timedelta(minutes=15) <= datetime.now(VN_TZ):
                            return None
                    self._hydrate_local(item0["payload"], expires_at=item0.get("expires_at"))
                    return item0["payload"]
            except Exception as exc:  # noqa: BLE001
                logger.warning("Supabase get_cached_case failed: %s", type(exc).__name__)
        return None

    def get_case(self, case_id: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM scan_cases WHERE case_id = ?",
                (case_id,),
            ).fetchone()
        if row is not None:
            return json.loads(row["payload"])

        if self.supabase_enabled:
            try:
                resp = httpx.get(
                    f"{self.supabase_url}/rest/v1/scan_cases",
                    headers=self._sb_headers(),
                    params={"case_id": f"eq.{case_id}", "select": "payload,expires_at", "limit": "1"},
                    timeout=5.0,
                )
                resp.raise_for_status()
                items = resp.json()
                if isinstance(items, list) and items and isinstance(items[0].get("payload"), dict):
                    self._hydrate_local(items[0]["payload"], expires_at=items[0].get("expires_at"))
                    return items[0]["payload"]
            except Exception as exc:  # noqa: BLE001
                logger.warning("Supabase get_case failed: %s", type(exc).__name__)
        return None

    def list_cases(
        self,
        *,
        verdict: str | None = None,
        review_status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict:
        if self.supabase_enabled:
            try:
                params: dict[str, str] = {
                    "order": "scanned_at.desc",
                    "select": "verdict,payload",
                    "limit": str(limit),
                    "offset": str(offset),
                }
                if verdict:
                    params["verdict"] = f"eq.{verdict}"
                if review_status:
                    params["review_status"] = f"eq.{review_status}"
                resp = httpx.get(
                    f"{self.supabase_url}/rest/v1/scan_cases",
                    headers={**self._sb_headers(), "Prefer": "count=exact"},
                    params=params,
                    timeout=5.0,
                )
                resp.raise_for_status()
                page_rows = resp.json()
                total = self._parse_content_range_total(resp, fallback=len(page_rows))
                summary_counts = {
                    "IMPOSTOR_SUSPECTED": 0,
                    "ABSTAIN_NEEDS_REVIEW": 0,
                    "BENIGN": 0,
                }
                now_mono = time.monotonic()
                if (
                    self._sb_counts_cache is not None
                    and (now_mono - self._sb_counts_cache[0]) < self._sb_counts_ttl_s
                ):
                    summary_counts = dict(self._sb_counts_cache[1])
                else:
                    def _fetch_verdict_count(v_key: str) -> tuple[str, int | None]:
                        try:
                            c_resp = httpx.get(
                                f"{self.supabase_url}/rest/v1/scan_cases",
                                headers={**self._sb_headers(), "Prefer": "count=exact"},
                                params={"select": "verdict", "verdict": f"eq.{v_key}", "limit": "1"},
                                timeout=5.0,
                            )
                            c_resp.raise_for_status()
                            c_total = self._parse_content_range_total(c_resp, fallback=-1)
                            if c_total >= 0:
                                return v_key, c_total
                            rows_v = c_resp.json()
                            return v_key, sum(
                                1 for r in rows_v if isinstance(r, dict) and r.get("verdict") == v_key
                            )
                        except Exception as exc:  # noqa: BLE001
                            logger.warning(
                                "Supabase count query failed for %s (keeping page): %s",
                                v_key,
                                type(exc).__name__,
                            )
                            return v_key, None

                    all_ok = True
                    with ThreadPoolExecutor(max_workers=3) as pool:
                        for v_key, cnt in pool.map(_fetch_verdict_count, list(summary_counts.keys())):
                            if cnt is None:
                                all_ok = False
                            else:
                                summary_counts[v_key] = cnt
                    if all_ok:
                        self._sb_counts_cache = (now_mono, dict(summary_counts))
                return {
                    "total": total,
                    "limit": limit,
                    "offset": offset,
                    "summary_counts": summary_counts,
                    "items": [r["payload"] for r in page_rows if isinstance(r.get("payload"), dict)],
                }
            except Exception as exc:  # noqa: BLE001
                logger.warning("Supabase list_cases failed (falling back to SQLite): %s", type(exc).__name__)
        clauses: list[str] = []
        params: list[object] = []
        if verdict:
            clauses.append("verdict = ?")
            params.append(verdict)
        if review_status:
            clauses.append("review_status = ?")
            params.append(review_status)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        with self._connect() as connection:
            total = connection.execute(
                f"SELECT COUNT(*) AS n FROM scan_cases {where_sql}",
                tuple(params),
            ).fetchone()["n"]

            count_rows = connection.execute(
                "SELECT verdict, COUNT(*) AS n FROM scan_cases GROUP BY verdict"
            ).fetchall()
            summary_counts = {
                "IMPOSTOR_SUSPECTED": 0,
                "ABSTAIN_NEEDS_REVIEW": 0,
                "BENIGN": 0,
            }
            for crow in count_rows:
                v = crow["verdict"]
                if v in summary_counts:
                    summary_counts[v] = int(crow["n"])

            rows = connection.execute(
                f"""
                SELECT payload FROM scan_cases
                {where_sql}
                ORDER BY scanned_at DESC
                LIMIT ? OFFSET ?
                """,
                (*params, limit, offset),
            ).fetchall()

        return {
            "total": int(total),
            "limit": limit,
            "offset": offset,
            "summary_counts": summary_counts,
            "items": [json.loads(r["payload"]) for r in rows],
        }

    def update_review(
        self,
        case_id: str,
        *,
        status: str,
        analyst_note: str,
        reviewed_by: str,
    ) -> dict | None:
        existing = self.get_case(case_id)
        if existing is None:
            return None

        if self.supabase_enabled:
            try:
                sb_resp = httpx.get(
                    f"{self.supabase_url}/rest/v1/scan_cases",
                    headers=self._sb_headers(),
                    params={"case_id": f"eq.{case_id}", "select": "payload", "limit": "1"},
                    timeout=5.0,
                )
                sb_resp.raise_for_status()
                sb_rows = sb_resp.json()
                if sb_rows and isinstance(sb_rows[0], dict) and isinstance(sb_rows[0].get("payload"), dict):
                    existing = dict(sb_rows[0]["payload"])
            except Exception as exc:  # noqa: BLE001
                logger.warning("Supabase update_review pre-fetch failed: %s", type(exc).__name__)

        reviewed_at = datetime.now(VN_TZ).isoformat()
        review_obj = {
            "status": status,
            "analyst_note": analyst_note,
            "reviewed_by": reviewed_by,
            "reviewed_at": reviewed_at,
        }
        existing["review"] = review_obj
        payload_json = json.dumps(existing, ensure_ascii=False)

        with self._connect() as connection:
            connection.execute(
                """
                UPDATE scan_cases
                SET review_status = ?, analyst_note = ?, reviewed_by = ?, reviewed_at = ?, payload = ?
                WHERE case_id = ?
                """,
                (status, analyst_note, reviewed_by, reviewed_at, payload_json, case_id),
            )

        if self.supabase_enabled:
            try:
                httpx.patch(
                    f"{self.supabase_url}/rest/v1/scan_cases?case_id=eq.{case_id}",
                    headers=self._sb_headers(),
                    json={
                        "review_status": status,
                        "analyst_note": analyst_note,
                        "reviewed_by": reviewed_by,
                        "reviewed_at": reviewed_at,
                        "payload": existing,
                    },
                    timeout=5.0,
                ).raise_for_status()
            except Exception as exc:  # noqa: BLE001
                logger.warning("Supabase update_review failed: %s", type(exc).__name__)

        self._sb_counts_cache = None
        return {"case_id": case_id, "review": review_obj}

    def upload_screenshot_to_supabase(
        self,
        case_id: str,
        png: bytes,
        *,
        signed_ttl_s: int | None = None,
    ) -> str | None:
        if not self.supabase_enabled:
            return None
        try:
            obj_path = f"{case_id}.png"
            httpx.post(
                f"{self.supabase_url}/storage/v1/object/{self.supabase_bucket}/{obj_path}",
                headers={
                    **self._sb_headers(content_type="image/png"),
                    "x-upsert": "true",
                },
                content=png,
                timeout=8.0,
            ).raise_for_status()
            ttl = (
                max(3600, self.retention_days * 86400)
                if signed_ttl_s is None
                else max(60, int(signed_ttl_s))
            )
            sign_resp = httpx.post(
                f"{self.supabase_url}/storage/v1/object/sign/{self.supabase_bucket}/{obj_path}",
                headers=self._sb_headers(),
                json={"expiresIn": ttl},
                timeout=5.0,
            )
            sign_resp.raise_for_status()
            raw_signed = (sign_resp.json() or {}).get("signedURL")
            if not isinstance(raw_signed, str) or not raw_signed.strip():
                return None
            signed_path = raw_signed.strip()
            if signed_path.startswith("http://") or signed_path.startswith("https://"):
                return signed_path
            if not signed_path.startswith("/"):
                signed_path = "/" + signed_path
            if not signed_path.startswith("/storage/v1/"):
                signed_path = f"/storage/v1{signed_path}"
            return f"{self.supabase_url}{signed_path}"
        except Exception as exc:  # noqa: BLE001
            logger.warning("Supabase screenshot upload failed: %s", type(exc).__name__)
            return None

    def cleanup_expired(self, *, retention_days: int | None = None) -> int:
        days = self.retention_days if retention_days is None else max(0, int(retention_days))
        if days <= 0:
            return 0
        cutoff_iso = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        expired_ids: list[str] = []
        with self._connect() as connection:
            rows = connection.execute("SELECT case_id, scanned_at FROM scan_cases").fetchall()
            for row in rows:
                if _to_utc_iso(row["scanned_at"]) < cutoff_iso:
                    expired_ids.append(row["case_id"])
            for idx in range(0, len(expired_ids), 500):
                batch = expired_ids[idx : idx + 500]
                placeholders = ",".join("?" for _ in batch)
                connection.execute(
                    f"DELETE FROM scan_cases WHERE case_id IN ({placeholders})",
                    tuple(batch),
                )
        for cid in expired_ids:
            (self.screenshots_dir / f"{cid}.png").unlink(missing_ok=True)
            (self.html_dir / f"{cid}.html").unlink(missing_ok=True)

        if self.supabase_enabled:
            try:
                httpx.delete(
                    f"{self.supabase_url}/rest/v1/scan_cases",
                    headers=self._sb_headers(),
                    params={"scanned_at": f"lt.{cutoff_iso}"},
                    timeout=5.0,
                ).raise_for_status()
                self._sb_counts_cache = None
            except Exception as exc:  # noqa: BLE001
                logger.warning("Supabase retention cleanup failed: %s", type(exc).__name__)
        return len(expired_ids)

    def save_screenshot(
        self,
        case_id: str,
        png: bytes,
        *,
        sync_supabase: bool = True,
    ) -> str:
        path = self.screenshots_dir / f"{case_id}.png"
        path.write_bytes(png)
        if sync_supabase and self.supabase_enabled:
            uploaded = self.upload_screenshot_to_supabase(case_id, png)
            if uploaded is not None:
                return uploaded
        base_url = f"/api/v1/artifacts/{case_id}/screenshot"
        if self.api_key:
            ttl = max(3600, self.retention_days * 86400)
            return f"{base_url}?sig={sign_artifact_token(case_id, self.api_key, ttl_s=ttl)}"
        return base_url

    def save_html(self, case_id: str, html: str) -> Path:
        path = self.html_dir / f"{case_id}.html"
        path.write_text(html, encoding="utf-8")
        return path

    def screenshot_path(self, case_id: str) -> Path | None:
        path = self.screenshots_dir / f"{case_id}.png"
        return path if path.is_file() else None

    def html_path(self, case_id: str) -> Path | None:
        path = self.html_dir / f"{case_id}.html"
        return path if path.is_file() else None

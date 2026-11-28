from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

VN_TZ = timezone(timedelta(hours=7))


class CaseStore:
    """Local SQLite + artifact store mirroring Supabase `scan_cases` schema."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.screenshots_dir = data_dir / "screenshots"
        self.html_dir = data_dir / "html"
        self.db_path = data_dir / "brandshield.sqlite3"
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.html_dir.mkdir(parents=True, exist_ok=True)
        self._init_db()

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

    def save_case(self, result: dict, ttl_minutes: int = 15) -> None:
        decision = result.get("decision") or {}
        capture = result.get("capture") or {}
        review = result.get("review") or {}
        evidence = result.get("evidence_summary") or {}
        now = datetime.now(VN_TZ)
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

    def get_cached_case(self, input_url: str) -> dict | None:
        now_iso = datetime.now(VN_TZ).isoformat()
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
        if row is None:
            return None
        return json.loads(row["payload"])

    def get_case(self, case_id: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM scan_cases WHERE case_id = ?",
                (case_id,),
            ).fetchone()
        if row is None:
            return None
        return json.loads(row["payload"])

    def list_cases(
        self,
        *,
        verdict: str | None = None,
        review_status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict:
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

        return {"case_id": case_id, "review": review_obj}

    def save_screenshot(self, case_id: str, png: bytes) -> Path:
        path = self.screenshots_dir / f"{case_id}.png"
        path.write_bytes(png)
        return path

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

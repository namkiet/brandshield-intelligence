"""
BrandShield Autonomous Innovation Lab — Dataset Validation Engine (Agent 04)

Safely downloads, parses, and inspects candidate datasets from HTTP URLs,
compressed archives (zip/gz), and Hugging Face Hub without executing any
downloaded scripts or untrusted HTML.

Outputs:
- research/datasets/dataset_registry.csv
- research/datasets/dataset_access_log.csv
- research/datasets/samples/<dataset_id>_inspection.json
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import os
import time
import zipfile
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import requests

LAB_ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = LAB_ROOT / "research" / "datasets" / "samples"
REGISTRY_CSV = LAB_ROOT / "research" / "datasets" / "dataset_registry.csv"
ACCESS_LOG_CSV = LAB_ROOT / "research" / "datasets" / "dataset_access_log.csv"

MAX_DOWNLOAD_BYTES = 50 * 1024 * 1024  # 50 MB hard cap per file
MAX_INSPECT_ROWS = 50_000
REQUEST_TIMEOUT = 30
USER_AGENT = "BrandShield-Innovation-Lab-Validator/1.0 (+research-only)"


@dataclass
class DatasetSpec:
    dataset_id: str
    name: str
    source_type: str  # "http_csv", "http_json", "http_jsonl", "http_parquet", "http_zip_csv", "http_gz_csv", "hf_streaming"
    url_or_repo: str
    hf_config: Optional[str] = None
    hf_split: str = "train"
    zip_member_pattern: Optional[str] = None
    required_fields: List[str] = field(default_factory=list)
    label_column: Optional[str] = None
    time_column: Optional[str] = None
    license_claimed: str = "UNKNOWN"
    target_tasks: str = ""
    notes: str = ""


def _safe_preview(df: pd.DataFrame, n: int = 3) -> List[Dict[str, Any]]:
    """Return a sanitized sample preview truncating long strings (e.g., raw HTML)."""
    rows = []
    for _, row in df.head(n).iterrows():
        rec = {}
        for col, val in row.items():
            s = str(val)
            if len(s) > 160:
                s = s[:160] + "...[TRUNCATED]"
            rec[str(col)] = s
        rows.append(rec)
    return rows


def _download_bounded(url: str, max_bytes: int = MAX_DOWNLOAD_BYTES, max_wall_sec: float = 25.0) -> tuple[bytes, int, str]:
    """Stream-download up to max_bytes safely with strict wall-clock deadline."""
    headers = {"User-Agent": USER_AGENT}
    t_start = time.perf_counter()
    with requests.get(url, headers=headers, stream=True, timeout=(10, 15), allow_redirects=True) as r:
        status = r.status_code
        ctype = r.headers.get("Content-Type", "")
        r.raise_for_status()
        buf = io.BytesIO()
        total = 0
        for chunk in r.iter_content(chunk_size=65536):
            if not chunk:
                continue
            total += len(chunk)
            if total > max_bytes:
                buf.write(chunk[: max_bytes - (total - len(chunk))])
                break
            buf.write(chunk)
            if time.perf_counter() - t_start > max_wall_sec:
                raise TimeoutError(f"Download exceeded wall-clock limit of {max_wall_sec}s after {total} bytes")
        return buf.getvalue(), status, ctype


def _parse_bytes_to_df(data: bytes, source_type: str, zip_member_pattern: Optional[str] = None) -> pd.DataFrame:
    if source_type == "http_csv":
        return pd.read_csv(io.BytesIO(data), nrows=MAX_INSPECT_ROWS, low_memory=False, on_bad_lines="skip")
    if source_type == "http_gz_csv":
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as gz:
            return pd.read_csv(gz, nrows=MAX_INSPECT_ROWS, low_memory=False, on_bad_lines="skip")
    if source_type == "http_parquet":
        return pd.read_parquet(io.BytesIO(data)).head(MAX_INSPECT_ROWS)
    if source_type == "http_json":
        obj = json.loads(data.decode("utf-8", errors="replace"))
        if isinstance(obj, list):
            return pd.DataFrame(obj[:MAX_INSPECT_ROWS])
        if isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(v, list):
                    return pd.DataFrame(v[:MAX_INSPECT_ROWS])
            return pd.DataFrame([obj])
        raise ValueError(f"Unsupported JSON root type: {type(obj)}")
    if source_type == "http_jsonl":
        records = []
        for line in data.decode("utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
            if len(records) >= MAX_INSPECT_ROWS:
                break
        return pd.DataFrame(records)
    if source_type == "http_zip_csv":
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            members = [m for m in zf.namelist() if not m.endswith("/") and ".." not in m and not m.startswith("/")]
            target = None
            if zip_member_pattern:
                for m in members:
                    if zip_member_pattern.lower() in m.lower():
                        target = m
                        break
            if target is None:
                csvs = [m for m in members if m.lower().endswith((".csv", ".txt", ".arff"))]
                target = csvs[0] if csvs else None
            if target is None:
                raise ValueError(f"No readable CSV/TXT member found in zip. Members: {members[:10]}")
            info = zf.getinfo(target)
            if info.file_size > MAX_DOWNLOAD_BYTES * 3:
                raise ValueError(f"Zip member {target} exceeds safe decompression limit ({info.file_size} bytes)")
            with zf.open(target) as f:
                raw = f.read()
                if target.lower().endswith(".arff"):
                    return _parse_arff_bytes(raw)
                return pd.read_csv(io.BytesIO(raw), nrows=MAX_INSPECT_ROWS, low_memory=False, on_bad_lines="skip")
    raise ValueError(f"Unsupported source_type: {source_type}")


def _parse_arff_bytes(raw: bytes) -> pd.DataFrame:
    """Safely parse Weka ARFF files (e.g. UCI Phishing Websites) without scipy arff quirks."""
    lines = raw.decode("utf-8", errors="replace").splitlines()
    cols = []
    data_rows = []
    in_data = False
    for line in lines:
        s = line.strip()
        if not s or s.startswith("%"):
            continue
        low = s.lower()
        if not in_data:
            if low.startswith("@attribute"):
                parts = s.split()
                if len(parts) >= 2:
                    cols.append(parts[1].strip("'\""))
            elif low.startswith("@data"):
                in_data = True
        else:
            row = [x.strip() for x in s.split(",")]
            if len(row) == len(cols):
                data_rows.append(row)
            if len(data_rows) >= MAX_INSPECT_ROWS:
                break
    return pd.DataFrame(data_rows, columns=cols)


def _load_hf_streaming(repo_id: str, config: Optional[str], split: str, max_rows: int = 500) -> tuple[pd.DataFrame, str]:
    """Fetch bounded sample from Hugging Face Datasets Server REST API (fast, no huge shard hang) with license check."""
    # Check license via HF Hub API
    license_meta = "UNKNOWN"
    try:
        r = requests.get(f"https://huggingface.co/api/datasets/{repo_id}", timeout=12)
        if r.ok:
            meta = r.json()
            tags = meta.get("tags", [])
            lic_tags = [t.replace("license:", "") for t in tags if t.startswith("license:")]
            if lic_tags:
                license_meta = ", ".join(lic_tags)
    except Exception:
        pass

    # Discover splits/configs via datasets-server
    cfg = config
    sp = split
    if not cfg:
        sr = requests.get(f"https://datasets-server.huggingface.co/splits?dataset={repo_id}", timeout=15)
        sr.raise_for_status()
        splits_data = sr.json().get("splits", [])
        if not splits_data:
            raise ValueError(f"No splits available on datasets-server for {repo_id}")
        cfg = splits_data[0]["config"]
        sp = splits_data[0]["split"]

    # Fetch up to 500 rows (5 pages x 100 rows) via datasets-server /rows
    rows = []
    page_size = 100
    for offset in range(0, min(max_rows, 500), page_size):
        rr = requests.get(
            "https://datasets-server.huggingface.co/rows",
            params={"dataset": repo_id, "config": cfg, "split": sp, "offset": offset, "length": page_size},
            timeout=15,
        )
        if rr.status_code == 404 or rr.status_code == 422:
            break
        rr.raise_for_status()
        batch = rr.json().get("rows", [])
        if not batch:
            break
        for item in batch:
            rows.append(item.get("row", {}))
        if len(batch) < page_size:
            break
    df = pd.DataFrame(rows)
    return df, license_meta


def validate_dataset(spec: DatasetSpec, save_sample_csv: bool = True) -> Dict[str, Any]:
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).isoformat()
    t0 = time.perf_counter()

    result: Dict[str, Any] = {
        "dataset_id": spec.dataset_id,
        "name": spec.name,
        "source_type": spec.source_type,
        "url_or_repo": spec.url_or_repo,
        "timestamp": ts,
        "status": "BLOCKED",
        "http_status": None,
        "bytes_downloaded": 0,
        "sha256_sample": "",
        "rows_inspected": 0,
        "num_columns": 0,
        "columns": [],
        "dtypes": {},
        "null_pct_max": None,
        "duplicate_row_pct": None,
        "label_column": spec.label_column,
        "label_distribution": {},
        "required_fields_present": [],
        "required_fields_missing": [],
        "has_time_column": False,
        "license_assessed": spec.license_claimed,
        "leakage_risk_notes": "",
        "usability_conclusion": "",
        "error": "",
        "elapsed_sec": 0.0,
        "sample_preview": [],
        "local_sample_path": "",
    }

    try:
        if spec.source_type == "hf_streaming":
            df, hf_lic = _load_hf_streaming(spec.url_or_repo, spec.hf_config, spec.hf_split, max_rows=min(MAX_INSPECT_ROWS, 5000))
            result["http_status"] = 200
            if hf_lic != "UNKNOWN":
                result["license_assessed"] = hf_lic
            csv_bytes = df.head(2000).to_csv(index=False).encode("utf-8", errors="replace")
            result["bytes_downloaded"] = len(csv_bytes)
            result["sha256_sample"] = hashlib.sha256(csv_bytes).hexdigest()[:16]
        else:
            raw, status, _ = _download_bounded(spec.url_or_repo)
            result["http_status"] = status
            result["bytes_downloaded"] = len(raw)
            result["sha256_sample"] = hashlib.sha256(raw).hexdigest()[:16]
            df = _parse_bytes_to_df(raw, spec.source_type, spec.zip_member_pattern)

        if df is None or df.empty:
            result["status"] = "REJECTED"
            result["error"] = "Parsed DataFrame is empty."
            result["usability_conclusion"] = "REJECTED: No usable rows parsed."
        else:
            result["rows_inspected"] = int(len(df))
            result["num_columns"] = int(len(df.columns))
            result["columns"] = [str(c) for c in df.columns]
            result["dtypes"] = {str(c): str(dt) for c, dt in df.dtypes.items()}

            null_pcts = (df.isna().mean() * 100.0).round(2)
            result["null_pct_max"] = float(null_pcts.max()) if len(null_pcts) else 0.0

            # Duplicate check on hashable stringified subset
            try:
                dup_pct = float(df.duplicated().mean() * 100.0)
            except TypeError:
                dup_pct = float(df.astype(str).duplicated().mean() * 100.0)
            result["duplicate_row_pct"] = round(dup_pct, 2)

            # Label distribution
            col_lower_map = {str(c).lower(): str(c) for c in df.columns}
            lbl_col = None
            if spec.label_column:
                if spec.label_column in df.columns:
                    lbl_col = spec.label_column
                elif spec.label_column.lower() in col_lower_map:
                    lbl_col = col_lower_map[spec.label_column.lower()]
            if lbl_col:
                vc = df[lbl_col].astype(str).value_counts(dropna=False).head(10).to_dict()
                result["label_distribution"] = {str(k): int(v) for k, v in vc.items()}

            # Required fields check (case-insensitive)
            present, missing = [], []
            for rf in spec.required_fields:
                if rf in df.columns or rf.lower() in col_lower_map:
                    present.append(rf)
                else:
                    missing.append(rf)
            result["required_fields_present"] = present
            result["required_fields_missing"] = missing

            # Time column check
            if spec.time_column and (spec.time_column in df.columns or spec.time_column.lower() in col_lower_map):
                result["has_time_column"] = True

            # Leakage assessment
            leak_notes = []
            if dup_pct > 1.0:
                leak_notes.append(f"Duplicate rows={dup_pct:.2f}% (must deduplicate before split).")
            if not result["has_time_column"]:
                leak_notes.append("No explicit timestamp column; must use domain/apex-grouped split (GroupKFold by eTLD+1) to avoid domain leakage.")
            else:
                leak_notes.append("Timestamp present; supports strict temporal + domain-grouped split.")
            result["leakage_risk_notes"] = " ".join(leak_notes)

            # Status classification
            has_labels = len(result["label_distribution"]) >= 2 if spec.label_column else True
            if len(missing) == 0 and has_labels and result["rows_inspected"] >= 200:
                if result["license_assessed"] in ("UNKNOWN", "", None):
                    result["status"] = "PARTIAL"
                    result["usability_conclusion"] = "PARTIAL: Parsed and fields/labels verified, but license requires explicit confirmation."
                else:
                    result["status"] = "VERIFIED"
                    result["usability_conclusion"] = "VERIFIED: File retrieved, parsed, required fields & labels confirmed, license assessed, ready for leakage-resistant PoC."
            elif result["rows_inspected"] > 0:
                result["status"] = "PARTIAL"
                result["usability_conclusion"] = f"PARTIAL: Parsed {result['rows_inspected']} rows; missing fields={missing}, labels_ok={has_labels}."
            else:
                result["status"] = "REJECTED"

            result["sample_preview"] = _safe_preview(df, 3)

            if save_sample_csv:
                sample_path = SAMPLES_DIR / f"{spec.dataset_id}_sample.parquet"
                # Save up to 20,000 rows locally for reproducible experiments without re-downloading
                try:
                    df.head(20_000).to_parquet(sample_path, index=False)
                    result["local_sample_path"] = str(sample_path)
                except Exception:
                    sample_csv = SAMPLES_DIR / f"{spec.dataset_id}_sample.csv"
                    df.head(20_000).to_csv(sample_csv, index=False)
                    result["local_sample_path"] = str(sample_csv)

    except Exception as e:
        result["status"] = "BLOCKED"
        result["error"] = f"{type(e).__name__}: {e}"
        result["usability_conclusion"] = f"BLOCKED: Retrieval or parse failed ({type(e).__name__})."

    result["elapsed_sec"] = round(time.perf_counter() - t0, 2)

    # Write individual inspection JSON
    insp_path = SAMPLES_DIR / f"{spec.dataset_id}_inspection.json"
    with open(insp_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    return result


def write_registry_and_logs(specs: List[DatasetSpec], results: List[Dict[str, Any]]) -> None:
    REGISTRY_CSV.parent.mkdir(parents=True, exist_ok=True)
    spec_map = {s.dataset_id: s for s in specs}

    reg_fields = [
        "dataset_id", "name", "status", "source_type", "url_or_repo",
        "rows_inspected", "num_columns", "null_pct_max", "duplicate_row_pct",
        "label_column", "label_distribution", "has_time_column",
        "license_assessed", "target_tasks", "leakage_risk_notes",
        "usability_conclusion", "local_sample_path", "timestamp"
    ]
    with open(REGISTRY_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=reg_fields)
        w.writeheader()
        for r in results:
            sp = spec_map[r["dataset_id"]]
            w.writerow({
                "dataset_id": r["dataset_id"],
                "name": r["name"],
                "status": r["status"],
                "source_type": r["source_type"],
                "url_or_repo": r["url_or_repo"],
                "rows_inspected": r["rows_inspected"],
                "num_columns": r["num_columns"],
                "null_pct_max": r["null_pct_max"],
                "duplicate_row_pct": r["duplicate_row_pct"],
                "label_column": r["label_column"],
                "label_distribution": json.dumps(r["label_distribution"], ensure_ascii=False),
                "has_time_column": r["has_time_column"],
                "license_assessed": r["license_assessed"],
                "target_tasks": sp.target_tasks,
                "leakage_risk_notes": r["leakage_risk_notes"],
                "usability_conclusion": r["usability_conclusion"],
                "local_sample_path": r["local_sample_path"],
                "timestamp": r["timestamp"],
            })

    log_fields = [
        "timestamp", "dataset_id", "source_type", "url_or_repo",
        "http_status", "bytes_downloaded", "sha256_sample",
        "elapsed_sec", "status", "error"
    ]
    file_exists = ACCESS_LOG_CSV.exists()
    with open(ACCESS_LOG_CSV, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=log_fields)
        if not file_exists:
            w.writeheader()
        for r in results:
            w.writerow({k: r.get(k, "") for k in log_fields})


if __name__ == "__main__":
    print("Dataset Validator module loaded successfully. Run via validation batch script.")

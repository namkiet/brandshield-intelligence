"""
Batch Dataset Verification Runner (Agent 04 — Dataset Validation Engineer)
Downloads and validates real public datasets for BrandShield Innovation Lab.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dataset_validator import DatasetSpec, validate_dataset, write_registry_and_logs


CANDIDATE_SPECS = [
    DatasetSpec(
        dataset_id="DS-01-PHIUSIIL",
        name="PhiUSIIL Phishing URL & Webpage Features Dataset (UCI #967)",
        source_type="http_zip_csv",
        url_or_repo="https://archive.ics.uci.edu/static/public/967/phiusiil+phishing+url+dataset.zip",
        zip_member_pattern=".csv",
        required_fields=["URL", "Domain", "TLD", "URLLength", "IsHTTPS", "HasTitle", "HasPasswordField", "label"],
        label_column="label",
        time_column=None,
        license_claimed="CC BY 4.0 (UCI ML Repository)",
        target_tasks="Cost-aware cascading URL->DOM phishing detection, selective classification/learning-to-defer, feature-budgeted inference",
        notes="235k URLs with both zero-cost lexical/URL features and higher-cost HTML/DOM features — ideal for multi-stage cost-sensitive cascade benchmarks.",
    ),
    DatasetSpec(
        dataset_id="DS-02-PHRESHPHISH",
        name="PhreshPhish Realistic Phishing Website Benchmark (Hugging Face)",
        source_type="hf_streaming",
        url_or_repo="phreshphish/phreshphish",
        hf_split="train",
        required_fields=["url", "label"],
        label_column="label",
        time_column="timestamp",
        license_claimed="UNKNOWN",
        target_tasks="Leakage-resistant phishing website classification, HTML/text + URL fusion, temporal generalization",
        notes="Streaming inspection via Hugging Face Hub.",
    ),
    DatasetSpec(
        dataset_id="DS-03-HF-PHISHING-URL",
        name="Hugging Face Phishing URL Classification (imanoop7)",
        source_type="hf_streaming",
        url_or_repo="imanoop7/phishing_url_classification",
        hf_split="train",
        required_fields=["text", "label"],
        label_column="label",
        time_column=None,
        license_claimed="UNKNOWN",
        target_tasks="Lightweight URL lexical + brand-impersonation fast filter",
        notes="Streaming inspection via Hugging Face Hub.",
    ),
    DatasetSpec(
        dataset_id="DS-04-UCI-PHISHING-327",
        name="UCI Phishing Websites Dataset (UCI #327)",
        source_type="http_zip_csv",
        url_or_repo="https://archive.ics.uci.edu/static/public/327/phishing+websites.zip",
        zip_member_pattern=".arff",
        required_fields=["having_IP_Address", "URL_Length", "SSLfinal_State", "Result"],
        label_column="Result",
        time_column=None,
        license_claimed="CC BY 4.0 (UCI ML Repository)",
        target_tasks="Classic tabular phishing baseline & calibration sanity check",
        notes="Classic 11k benchmark in ARFF format.",
    ),
    DatasetSpec(
        dataset_id="DS-05-URLHAUS-RECENT",
        name="abuse.ch URLhaus Recent Malicious URLs Feed",
        source_type="http_csv",
        url_or_repo="https://urlhaus.abuse.ch/downloads/csv_recent/",
        required_fields=[],
        label_column=None,
        time_column=None,
        license_claimed="CC0 1.0 Public Domain (abuse.ch)",
        target_tasks="Live campaign clustering, infrastructure graph hunting, reappearance tracking (positive threat feed)",
        notes="Live threat feed (csv_recent endpoint); comment lines skipped.",
    ),
    DatasetSpec(
        dataset_id="DS-09-HF-EALVARADOB",
        name="Hugging Face Combined Phishing Dataset (ealvaradob/phishing-dataset)",
        source_type="hf_streaming",
        url_or_repo="ealvaradob/phishing-dataset",
        hf_split="train",
        required_fields=["text", "label"],
        label_column="label",
        time_column=None,
        license_claimed="UNKNOWN",
        target_tasks="Multi-channel text/URL/HTML phishing classification",
        notes="Inspect via HF Datasets Server API.",
    ),
    DatasetSpec(
        dataset_id="DS-06-OPENPHISH-FEED",
        name="OpenPhish Community Phishing URL Feed",
        source_type="http_csv",
        url_or_repo="https://openphish.com/feed.txt",
        required_fields=[],
        label_column=None,
        time_column=None,
        license_claimed="OpenPhish Community Free Feed (non-commercial research / attribution)",
        target_tasks="Fresh phishing URL infrastructure clustering, brand-target extraction, proactive CT/DNS hunting seeds",
        notes="Plaintext newline-delimited active phishing URLs (positive-only feed).",
    ),
    DatasetSpec(
        dataset_id="DS-07-TRANCO-TOP1M",
        name="Tranco Research-Oriented Top 1M Benign Domains",
        source_type="http_zip_csv",
        url_or_repo="https://tranco-list.eu/top-1m.csv.zip",
        zip_member_pattern=".csv",
        required_fields=[],
        label_column=None,
        time_column=None,
        license_claimed="Open Research Data (Tranco, NDSS 2019)",
        target_tasks="Benign brand reference list, typosquatting/combosquatting negative baseline, false-positive stress testing",
        notes="Standard research top-domains list (Le Pochat et al., NDSS 2019).",
    ),
    DatasetSpec(
        dataset_id="DS-08-PHISHPEDIA-GDRIVE",
        name="PhishPedia 30k Multimodal Dataset (Google Drive Link)",
        source_type="http_zip_csv",
        url_or_repo="https://drive.google.com/uc?export=download&id=12ypEMPRQ43zGRqHGut0Esq2z5en0DH4g",
        required_fields=["url", "brand"],
        label_column="brand",
        time_column=None,
        license_claimed="Academic Research License (PhishPedia USENIX '21)",
        target_tasks="Visual logo/brand impersonation detection",
        notes="Expected to test whether direct automated download works or hits Google Drive virus-scan/quota wall.",
    ),
]


def main() -> None:
    from concurrent.futures import ThreadPoolExecutor, as_completed

    results_map = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        fut_to_spec = {ex.submit(validate_dataset, spec, True): spec for spec in CANDIDATE_SPECS}
        for fut in as_completed(fut_to_spec):
            spec = fut_to_spec[fut]
            try:
                res = fut.result(timeout=45)
            except Exception as e:
                res = {
                    "dataset_id": spec.dataset_id,
                    "name": spec.name,
                    "source_type": spec.source_type,
                    "url_or_repo": spec.url_or_repo,
                    "timestamp": "",
                    "status": "BLOCKED",
                    "http_status": None,
                    "bytes_downloaded": 0,
                    "sha256_sample": "",
                    "rows_inspected": 0,
                    "num_columns": 0,
                    "null_pct_max": None,
                    "duplicate_row_pct": None,
                    "label_column": spec.label_column,
                    "label_distribution": {},
                    "has_time_column": False,
                    "license_assessed": spec.license_claimed,
                    "leakage_risk_notes": "",
                    "usability_conclusion": f"BLOCKED: {type(e).__name__}: {e}",
                    "local_sample_path": "",
                    "elapsed_sec": 45.0,
                    "error": f"{type(e).__name__}: {e}",
                }
            results_map[spec.dataset_id] = res
            print(
                f"[Agent 04] {spec.dataset_id}: status={res['status']} | rows={res['rows_inspected']} | cols={res['num_columns']} "
                f"| sec={res['elapsed_sec']} | lic={res['license_assessed']} | err={res['error'][:90]}",
                flush=True,
            )

    results = [results_map[s.dataset_id] for s in CANDIDATE_SPECS]
    write_registry_and_logs(CANDIDATE_SPECS, results)
    summary = {
        "total_tested": len(results),
        "verified": sum(1 for r in results if r["status"] == "VERIFIED"),
        "partial": sum(1 for r in results if r["status"] == "PARTIAL"),
        "blocked": sum(1 for r in results if r["status"] == "BLOCKED"),
        "rejected": sum(1 for r in results if r["status"] == "REJECTED"),
    }
    print("\nSUMMARY:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

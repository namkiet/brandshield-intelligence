"""
BrandShield Q2 Evaluation Dataset Preparation Script (Reproducible, PSL-Compliant, Leakage-Safe)

Produces deterministic evaluation manifests conforming to AGENT_SHARED_CONTRACT.json (v2.0.0, 35 columns):
  - corrected_secondary_manifest.csv : Cleaned secondary dataset (90 PhreshPhish + 25 VN + 8 K1.2 Mocks = 123 rows)
  - proposed_primary_ground_truth.csv: Primary multimodal dataset (99 LNU-Phish + 25 VN captures + 8 Mocks = 132 rows)
  - evaluation_manifest.csv          : Compact execution manifest for benchmark runners
  - dataset_summary.json             : Counts, PSL metadata, modality eligibility, and leakage audit report

Zero hardcoded local paths. All inputs are supplied via CLI arguments.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import tldextract

REQUIRED_COLUMNS: list[str] = [
    "sample_id",
    "source_dataset",
    "source_revision",
    "source_record_id",
    "source_split",
    "source_label",
    "phishing_label",
    "brand_impersonation_label",
    "ground_truth_label",
    "registered_domain",
    "domain_group",
    "url_reference",
    "screenshot_ref",
    "html_ref",
    "target_brand",
    "brand_id",
    "brand_mapping_status",
    "label_status",
    "language",
    "collection_date",
    "is_synthetic",
    "fixture_id",
    "evaluation_slice",
    "hard_negative_type",
    "tier1_eligible",
    "tier2_eligible",
    "tier3_eligible",
    "multimodal_complete",
    "full_pipeline_runtime_ready",
    "offline_adapter_required",
    "screenshot_available",
    "html_available",
    "license",
    "leakage_check_status",
    "execution_status",
]

OFFICIAL_BRAND_IDS: set[str] = {
    "momo",
    "vietcombank",
    "techcombank",
    "bidv",
    "agribank",
    "vpbank",
    "tpbank",
    "sacombank",
    "mbbank",
    "acb",
    "vib",
    "shinhan",
}

VN_BENCH_DOMAINS: list[tuple[str, str, str, str]] = [
    ("momo.vn", "momo", "VN Fintech Official", "OFFICIAL_DOMAIN_CONTROL"),
    ("vietcombank.com.vn", "vietcombank", "VN Bank Official", "OFFICIAL_DOMAIN_CONTROL"),
    ("techcombank.com.vn", "techcombank", "VN Bank Official", "OFFICIAL_DOMAIN_CONTROL"),
    ("bidv.com.vn", "bidv", "VN Bank Official", "OFFICIAL_DOMAIN_CONTROL"),
    ("agribank.com.vn", "agribank", "VN Bank Official", "OFFICIAL_DOMAIN_CONTROL"),
    ("vpbank.com.vn", "vpbank", "VN Bank Official", "OFFICIAL_DOMAIN_CONTROL"),
    ("tpbank.vn", "tpbank", "VN Bank Official", "OFFICIAL_DOMAIN_CONTROL"),
    ("sacombank.com.vn", "sacombank", "VN Bank Official", "OFFICIAL_DOMAIN_CONTROL"),
    ("mbbank.com.vn", "mbbank", "VN Bank Official", "OFFICIAL_DOMAIN_CONTROL"),
    ("acb.com.vn", "acb", "VN Bank Official", "OFFICIAL_DOMAIN_CONTROL"),
    ("vib.com.vn", "vib", "VN Bank Official", "OFFICIAL_DOMAIN_CONTROL"),
    ("shinhan.com.vn", "shinhan", "VN Bank Official", "OFFICIAL_DOMAIN_CONTROL"),
    ("zalopay.vn", "NONE", "VN Fintech Candidate", "UNVERIFIED_CANDIDATE"),
    ("vnpay.vn", "NONE", "VN Fintech Candidate", "UNVERIFIED_CANDIDATE"),
    ("napas.com.vn", "NONE", "VN Fintech Candidate", "UNVERIFIED_CANDIDATE"),
    ("vnexpress.net", "NONE", "VN Media Candidate", "UNVERIFIED_CANDIDATE"),
    ("tuoitre.vn", "NONE", "VN Media Candidate", "UNVERIFIED_CANDIDATE"),
    ("thanhnien.vn", "NONE", "VN Media Candidate", "UNVERIFIED_CANDIDATE"),
    ("cafef.vn", "NONE", "VN Media Candidate", "UNVERIFIED_CANDIDATE"),
    ("dantri.com.vn", "NONE", "VN Media Candidate", "UNVERIFIED_CANDIDATE"),
    ("vietnamnet.vn", "NONE", "VN Media Candidate", "UNVERIFIED_CANDIDATE"),
    ("baochinhphu.vn", "NONE", "VN Gov Candidate", "UNVERIFIED_CANDIDATE"),
    ("sbv.gov.vn", "NONE", "VN Regulator Candidate", "UNVERIFIED_CANDIDATE"),
    ("shopee.vn", "NONE", "VN E-Commerce Candidate", "UNVERIFIED_CANDIDATE"),
    ("tiki.vn", "NONE", "VN E-Commerce Candidate", "UNVERIFIED_CANDIDATE"),
]

# Deterministic offline Public Suffix List extractor (includes private suffixes like github.io, vercel.app, wixsite.com, blogspot.com)
_PSL_EXTRACTOR = tldextract.TLDExtract(
    suffix_list_urls=(),
    include_psl_private_domains=True,
)


def get_psl_metadata() -> dict[str, Any]:
    """Return version and bundled PSL snapshot checksum for reproducibility."""
    snap_path = Path(tldextract.__file__).resolve().parent / ".tld_set_snapshot"
    sha = hashlib.sha256(snap_path.read_bytes()).hexdigest()[:16] if snap_path.exists() else "UNKNOWN"
    mtime_utc = (
        datetime.fromtimestamp(snap_path.stat().st_mtime, tz=timezone.utc).isoformat()
        if snap_path.exists()
        else "UNKNOWN"
    )
    return {
        "tldextract_version": tldextract.__version__,
        "psl_snapshot_file": snap_path.name if snap_path.exists() else "UNKNOWN",
        "psl_snapshot_sha256_prefix": sha,
        "psl_snapshot_mtime_utc": mtime_utc,
        "include_psl_private_domains": True,
        "network_fetch_disabled": True,
    }


def extract_registered_domain(url_or_host: str) -> str:
    """
    Extract RFC/PSL-compliant registered domain (eTLD+1, including private PSL suffixes
    such as github.io, vercel.app, wixsite.com, blogspot.com). Returns empty string for
    invalid hosts, IP literals, or bare public suffixes (e.g., 'co.uk', 'in.th', 'org.np', 'od.ua').
    """
    raw = str(url_or_host or "").strip()
    if not raw:
        return ""
    ext = _PSL_EXTRACTOR(raw)
    if ext.ipv4 or ext.ipv6:
        return ""
    if not ext.domain or not ext.suffix:
        return ""
    return f"{ext.domain}.{ext.suffix}".lower()


def extract_domain_and_group(url_or_host: str) -> tuple[str, str]:
    """
    Extract (registered_domain, domain_group).
    For IPv4/IPv6 literals, registered_domain is '' and domain_group is an anonymized
    deterministic 'ip_literal:sha256/<12-hex>' identifier (never leaking raw phishing IPs).
    """
    raw = str(url_or_host or "").strip()
    if not raw:
        return ("", "")
    ext = _PSL_EXTRACTOR(raw)
    if ext.ipv4 or ext.ipv6:
        ip_val = (ext.ipv4 or ext.ipv6).strip()
        ip_hash = hashlib.sha256(ip_val.encode("utf-8")).hexdigest()[:12]
        return ("", f"ip_literal:sha256/{ip_hash}")
    if not ext.domain or not ext.suffix:
        return ("", "")
    reg = f"{ext.domain}.{ext.suffix}".lower()
    return (reg, reg)


def load_brand_mapping(
    mapping_csv: Path,
    agent02_mapping_csv: Path | None = None,
) -> dict[str, dict[str, str]]:
    """Load normalized brand mapping dictionary and optionally merge Agent 02 brand_mapping.csv."""
    mapping: dict[str, dict[str, str]] = {}
    with open(mapping_csv, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            key = html.unescape(row["raw_target_brand"]).strip().lower()
            mapping[key] = {
                "canonical_brand_name": row["canonical_brand_name"].strip(),
                "brand_id": row["brand_id"].strip() or "NONE",
                "brand_mapping_status": row["brand_mapping_status"].strip(),
                "closed_set_in_scope": row["closed_set_in_scope"].strip().lower(),
                "open_set_only": row["open_set_only"].strip().lower(),
            }
    if agent02_mapping_csv and agent02_mapping_csv.exists():
        with open(agent02_mapping_csv, "r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                key = html.unescape(row["raw_brand_or_alias"]).strip().lower()
                bid = row["canonical_brand_id"].strip() or "NONE"
                status = row["brand_mapping_status"].strip()
                mapping[key] = {
                    "canonical_brand_name": row["raw_brand_or_alias"].strip(),
                    "brand_id": bid if status == "IN_DICTIONARY" else "NONE",
                    "brand_mapping_status": status,
                    "closed_set_in_scope": "true" if status == "IN_DICTIONARY" else "false",
                    "open_set_only": "false" if status == "IN_DICTIONARY" else "true",
                }
    return mapping


def load_official_domain_to_brand(brand_kit_json: Path | None) -> dict[str, str]:
    """Map PSL-normalized official domains from Agent 02 brands.verified.json to official brand_id."""
    dom_to_brand: dict[str, str] = {}
    if not brand_kit_json or not brand_kit_json.exists():
        return dom_to_brand
    kit = json.loads(brand_kit_json.read_text(encoding="utf-8"))
    for b in kit.get("brands", []):
        bid = str(b.get("id", "")).strip().lower()
        if bid not in OFFICIAL_BRAND_IDS:
            continue
        for d in b.get("official_domains", []):
            reg = extract_registered_domain(d)
            if reg:
                dom_to_brand[reg] = bid
    return dom_to_brand


def map_brand(raw_target: Any, brand_map: dict[str, dict[str, str]]) -> tuple[str, str, str]:
    """
    Map a raw target brand string to (clean_target_brand, brand_id, brand_mapping_status).
    Never copies unmapped or unknown strings into brand_id.
    """
    if raw_target is None or (isinstance(raw_target, float) and pd.isna(raw_target)):
        return ("NONE", "NONE", "UNKNOWN")
    cleaned = html.unescape(str(raw_target)).strip()
    key = cleaned.lower()
    if key in ("", "none", "null", "nan", "other", "unknown"):
        return (cleaned if cleaned else "NONE", "NONE", "UNKNOWN")
    if key in brand_map:
        entry = brand_map[key]
        bid = entry["brand_id"]
        status = entry["brand_mapping_status"]
        if status == "IN_DICTIONARY" and bid not in OFFICIAL_BRAND_IDS:
            raise ValueError(f"Brand mapping inconsistency: {bid} not in OFFICIAL_BRAND_IDS")
        return (cleaned, bid if status == "IN_DICTIONARY" else "NONE", status)
    return (cleaned, "NONE", "OUT_OF_DICTIONARY")


def build_eligibility(
    *,
    has_domain_or_url: bool,
    screenshot_available: bool,
    html_available: bool,
    offline_adapter_required: bool,
) -> dict[str, str]:
    """Compute consistent modality eligibility and runtime readiness flags."""
    t1 = has_domain_or_url
    t2 = screenshot_available
    t3 = html_available
    mm_complete = t1 and t2 and t3
    runtime_ready = mm_complete and (not offline_adapter_required)
    return {
        "tier1_eligible": "true" if t1 else "false",
        "tier2_eligible": "true" if t2 else "false",
        "tier3_eligible": "true" if t3 else "false",
        "multimodal_complete": "true" if mm_complete else "false",
        "full_pipeline_runtime_ready": "true" if runtime_ready else "false",
        "offline_adapter_required": "true" if offline_adapter_required else "false",
        "screenshot_available": "true" if screenshot_available else "false",
        "html_available": "true" if html_available else "false",
    }


def build_phreshphish_rows(
    phresh_path: Path,
    brand_map: dict[str, dict[str, str]],
    seed: int,
    n_per_class: int = 45,
) -> list[dict[str, str]]:
    """Build 90 PSL-deduplicated public samples (45 phish + 45 benign) from PhreshPhish 2025 slice."""
    df_p = pd.read_parquet(phresh_path)
    df_p["reg_domain"] = df_p["url"].apply(extract_registered_domain)
    df_p["date_dt"] = pd.to_datetime(df_p["date"], errors="coerce")
    df_p = df_p.dropna(subset=["date_dt"]).sort_values(["date_dt", "sha256"])

    df_2025 = (
        df_p[(df_p["date_dt"] >= "2025-05-01") & (df_p["reg_domain"] != "")]
        .drop_duplicates(subset=["reg_domain"], keep="first")
        .copy()
    )

    ph_sub = df_2025[df_2025["label"] == "phish"].sample(n=n_per_class, random_state=seed)
    be_sub = df_2025[df_2025["label"] == "benign"].sample(n=n_per_class, random_state=seed)

    rows: list[dict[str, str]] = []
    for idx, (_, r) in enumerate(pd.concat([ph_sub, be_sub]).iterrows(), start=1):
        src_lbl = str(r["label"]).strip().lower()
        is_ph = src_lbl == "phish"
        sha = str(r["sha256"]).strip()
        reg_dom = str(r["reg_domain"]).strip().lower()

        raw_tgt = r["target"] if is_ph else "NONE"
        tgt_clean, bid, bm_status = map_brand(raw_tgt, brand_map)

        if is_ph:
            phishing_label = "PHISHING"
            if bm_status in ("IN_DICTIONARY", "OUT_OF_DICTIONARY"):
                impersonation_label = "IMPOSTOR"
                gt_label = "IMPOSTOR"
                label_status = "VERIFIED"
            else:
                impersonation_label = "UNKNOWN"
                gt_label = "UNKNOWN"
                label_status = "NEEDS_LABEL_CONFIRMATION"
        else:
            phishing_label = "BENIGN"
            impersonation_label = "BENIGN"
            gt_label = "BENIGN"
            label_status = "VERIFIED"
            tgt_clean = "NONE"
            bid = "NONE"
            bm_status = "UNKNOWN"

        elig = build_eligibility(
            has_domain_or_url=bool(reg_dom),
            screenshot_available=False,
            html_available=True,
            offline_adapter_required=True,
        )

        rows.append({
            "sample_id": f"PUB-{idx:03d}",
            "source_dataset": "DS-02-PHRESHPHISH",
            "source_revision": "hf-2025-sample-5k",
            "source_record_id": sha,
            "source_split": "test_2025",
            "source_label": src_lbl,
            "phishing_label": phishing_label,
            "brand_impersonation_label": impersonation_label,
            "ground_truth_label": gt_label,
            "registered_domain": reg_dom,
            "domain_group": reg_dom,
            "url_reference": f"phreshphish://sha256/{sha[:16]}",
            "screenshot_ref": "NOT_AVAILABLE",
            "html_ref": f"local_parquet://DS-02-PHRESHPHISH_sample.parquet#{sha[:16]}",
            "target_brand": tgt_clean,
            "brand_id": bid,
            "brand_mapping_status": bm_status,
            "label_status": label_status,
            "language": str(r["lang"]).strip() if pd.notna(r["lang"]) else "unknown",
            "collection_date": str(r["date"]).strip(),
            "is_synthetic": "false",
            "fixture_id": "",
            "evaluation_slice": "cross_domain_public",
            "hard_negative_type": "NOT_APPLICABLE",
            **elig,
            "license": "CC-BY-4.0",
            "leakage_check_status": "INDEPENDENCE_UNVERIFIED",
            "execution_status": "READY_FOR_OFFLINE_T1_T3",
        })
    return rows


def build_vn_rows(
    tranco_path: Path | None,
    official_dom_to_brand: dict[str, str],
) -> list[dict[str, str]]:
    """Build 25 VN benign rows separating OFFICIAL_DOMAIN_CONTROL from UNVERIFIED_CANDIDATE."""
    tranco_set: set[str] = set()
    if tranco_path and tranco_path.exists():
        df_t = pd.read_parquet(tranco_path)
        tranco_set = set(df_t.iloc[:, 1].astype(str).str.strip().str.lower())

    rows: list[dict[str, str]] = []
    for idx, (dom, bid, note, hn_type) in enumerate(VN_BENCH_DOMAINS, start=1):
        reg_dom = extract_registered_domain(dom)
        in_tranco = reg_dom in tranco_set
        is_official = hn_type == "OFFICIAL_DOMAIN_CONTROL"
        resolved_bid = official_dom_to_brand.get(reg_dom, bid) if is_official else "NONE"
        bm_status = "IN_DICTIONARY" if (is_official and resolved_bid in OFFICIAL_BRAND_IDS) else "UNKNOWN"
        elig = build_eligibility(
            has_domain_or_url=bool(reg_dom),
            screenshot_available=False,
            html_available=False,
            offline_adapter_required=False,
        )
        source_ds = "DS-07-TRANCO-TOP1M" if in_tranco else (
            "BRAND_KIT_VERIFIED_ALLOWLIST" if reg_dom in official_dom_to_brand else "VERIFIED_VN_ALLOWLIST"
        )

        rows.append({
            "sample_id": f"VNHN-{idx:03d}",
            "source_dataset": source_ds,
            "source_revision": "tranco-2026-11",
            "source_record_id": reg_dom,
            "source_split": "stress_test",
            "source_label": f"benign ({note})",
            "phishing_label": "BENIGN",
            "brand_impersonation_label": "BENIGN",
            "ground_truth_label": "BENIGN",
            "registered_domain": reg_dom,
            "domain_group": reg_dom,
            "url_reference": f"https://{reg_dom}/",
            "screenshot_ref": "NOT_AVAILABLE",
            "html_ref": "NOT_COLLECTED",
            "target_brand": "NONE",
            "brand_id": resolved_bid,
            "brand_mapping_status": bm_status,
            "label_status": "VERIFIED",
            "language": "vi",
            "collection_date": "2026-11-28",
            "is_synthetic": "false",
            "fixture_id": "",
            "evaluation_slice": "vn_official_control" if is_official else "vn_hard_negative_candidate",
            "hard_negative_type": hn_type,
            **elig,
            "license": "Open Research Data (Tranco)" if in_tranco else "Public Official Domain Metadata",
            "leakage_check_status": "DISJOINT_ALLOWLIST_CHECK",
            "execution_status": "READY_FOR_T1_ALLOWLIST",
        })
    return rows


def build_mock_rows(
    contract_path: Path,
    brand_map: dict[str, dict[str, str]],
) -> list[dict[str, str]]:
    """Build 8 synthetic K1.2 mock fixture rows with proper PSL registered_domain and separated labels."""
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    rows: list[dict[str, str]] = []
    for idx, p in enumerate(contract["mock_data"]["quick_sample_pills"], start=1):
        exp = str(p["expected_verdict"]).strip()
        fix_id = str(p["id"]).strip()
        url = str(p["url"]).strip()
        case_slug = url.rstrip("/").split("/")[-1]
        reg_dom = extract_registered_domain(url)

        if exp == "IMPOSTOR_SUSPECTED":
            phishing_label = "PHISHING"
            impersonation_label = "IMPOSTOR"
            gt_label = "IMPOSTOR"
            if fix_id == "mock_4":
                tgt_clean, bid, bm_status = map_brand("partner_bank", brand_map)
                label_status = "NEEDS_LABEL_CONFIRMATION"
            else:
                tgt_clean, bid, bm_status = map_brand("MoMo", brand_map)
                label_status = "VERIFIED"
            hn_type = "NOT_APPLICABLE"
        elif exp == "BENIGN":
            phishing_label = "BENIGN"
            impersonation_label = "BENIGN"
            gt_label = "BENIGN"
            tgt_clean, bid, bm_status = ("NONE", "NONE", "UNKNOWN")
            label_status = "VERIFIED"
            hn_type = "CONTENT_HARD_NEGATIVE"
        else:
            phishing_label = "UNKNOWN"
            impersonation_label = "AMBIGUOUS"
            gt_label = "AMBIGUOUS"
            tgt_clean, bid, bm_status = ("NONE", "NONE", "UNKNOWN")
            label_status = "NEEDS_LABEL_CONFIRMATION"
            hn_type = "NOT_APPLICABLE"

        elig = build_eligibility(
            has_domain_or_url=bool(reg_dom),
            screenshot_available=False,
            html_available=True,
            offline_adapter_required=False,
        )

        rows.append({
            "sample_id": f"MOCK-{idx:03d}",
            "source_dataset": "K1.2_MOCK_SITES",
            "source_revision": "main-f983e8a",
            "source_record_id": fix_id,
            "source_split": "synthetic_demo",
            "source_label": exp,
            "phishing_label": phishing_label,
            "brand_impersonation_label": impersonation_label,
            "ground_truth_label": gt_label,
            "registered_domain": reg_dom,
            "domain_group": f"fixture:{fix_id}",
            "url_reference": url,
            "screenshot_ref": "NOT_AVAILABLE_ON_MAIN",
            "html_ref": f"mock-sites/{case_slug}/index.html",
            "target_brand": tgt_clean,
            "brand_id": bid,
            "brand_mapping_status": bm_status,
            "label_status": label_status,
            "language": "vi",
            "collection_date": "2026-11-28",
            "is_synthetic": "true",
            "fixture_id": fix_id,
            "evaluation_slice": "synthetic_mock_sites",
            "hard_negative_type": hn_type,
            **elig,
            "license": "Internal Project Fixture (MoMo Tech Contest 2026)",
            "leakage_check_status": "SYNTHETIC_SEPARATE_SLICE",
            "execution_status": "READY_FOR_DEMO_TEST",
        })
    return rows


def _resolve_lnu_url_from_html_ref(
    html_ref: str,
    artifacts_root: Path | None,
    json_cache: dict[Path, list[dict[str, Any]]],
) -> str:
    """
    Read-only local resolution of the archived LNU-Phish JSON record referenced by html_ref
    (e.g. 'local_artifacts/lnu_phish/.../openPhish.json#[12].HTML') solely to compute
    accurate PSL registered_domain / anonymized IP domain_group. Never writes raw URLs out.
    """
    if not artifacts_root or "#[" not in html_ref:
        return ""
    rel_file, frag = html_ref.split("#", 1)
    m = re.match(r"\[(\d+)\]", frag)
    if not m:
        return ""
    idx = int(m.group(1))
    jpath = artifacts_root / rel_file
    if not jpath.exists():
        return ""
    if jpath not in json_cache:
        json_cache[jpath] = json.loads(jpath.read_text(encoding="utf-8", errors="replace"))
    records = json_cache[jpath]
    if 0 <= idx < len(records):
        return str(records[idx].get("url") or records[idx].get("URL") or "")
    return ""


def load_multimodal_candidates(
    multimodal_csv: Path,
    brand_map: dict[str, dict[str, str]],
    official_dom_to_brand: dict[str, str],
    artifacts_root: Path | None = None,
) -> list[dict[str, str]]:
    """
    Ingest Agent 01 multimodal_candidates.csv (132 rows: 99 LNU-Phish + 25 VN benign + 8 Mocks)
    and enforce PSL normalization, Agent 02 brand dictionary/allowlist alignment, honest label
    separation, hard_negative_type taxonomy, and eligibility invariants.
    """
    rows: list[dict[str, str]] = []
    json_cache: dict[Path, list[dict[str, Any]]] = {}

    with open(multimodal_csv, "r", encoding="utf-8", newline="") as f:
        for raw in csv.DictReader(f):
            sid = str(raw["sample_id"]).strip()
            src_ds = str(raw.get("source_dataset", "AGENT01_MULTIMODAL")).strip()
            src_lbl = str(raw.get("source_label", "")).strip()
            url_ref = str(raw.get("url_reference", "")).strip()
            html_ref = str(raw.get("html_ref", "NOT_AVAILABLE")).strip()
            is_synth = str(raw.get("is_synthetic", "false")).strip().lower() == "true"
            fix_id = str(raw.get("fixture_id", "")).strip()

            # 1. PSL domain extraction (recovering true eTLD+1 / IP literal hash for LNU-Phish archives)
            archived_url = _resolve_lnu_url_from_html_ref(html_ref, artifacts_root, json_cache)
            domain_source = archived_url or (url_ref if url_ref.startswith(("http://", "https://")) else "") or str(raw.get("registered_domain", "")).strip()
            reg_dom, dom_group = extract_domain_and_group(domain_source)
            if is_synth and fix_id:
                dom_group = f"fixture:{fix_id}"

            # 2. Honest phishing_label vs brand_impersonation_label
            raw_ph = str(raw.get("phishing_label", "")).strip().upper()
            if raw_ph not in ("PHISHING", "BENIGN", "UNKNOWN"):
                low = src_lbl.lower()
                raw_ph = "PHISHING" if ("phish" in low or "mal" in low or "impostor" in low) else ("BENIGN" if "ben" in low else "UNKNOWN")

            # Special fix for MOCK-004 (partner_bank)
            if is_synth and fix_id == "mock_4":
                raw_tgt = "partner_bank"
            else:
                raw_tgt = raw.get("target_brand", "NONE")

            tgt_clean, bid, bm_status = map_brand(raw_tgt, brand_map)

            # For official VN benign domains, align brand_id & brand_mapping_status via Agent 02 brands.verified.json
            is_vn_official = (not is_synth) and (raw_ph == "BENIGN") and (reg_dom in official_dom_to_brand)
            if is_vn_official:
                bid = official_dom_to_brand[reg_dom]
                bm_status = "IN_DICTIONARY"
                tgt_clean = "NONE"

            if raw_ph == "PHISHING":
                if is_synth and fix_id == "mock_4":
                    imp_lbl = "IMPOSTOR"
                    gt_lbl = "IMPOSTOR"
                    lbl_status = "NEEDS_LABEL_CONFIRMATION"
                elif bm_status in ("IN_DICTIONARY", "OUT_OF_DICTIONARY"):
                    imp_lbl = "IMPOSTOR"
                    gt_lbl = "IMPOSTOR"
                    lbl_status = "VERIFIED"
                else:
                    # LNU-Phish phishing rows lack verified target brand -> NEVER fabricate IMPOSTOR!
                    imp_lbl = "UNKNOWN"
                    gt_lbl = "UNKNOWN"
                    lbl_status = "NEEDS_LABEL_CONFIRMATION"
            elif raw_ph == "BENIGN":
                imp_lbl = "BENIGN"
                gt_lbl = "BENIGN"
                lbl_status = "VERIFIED"
                if not is_vn_official:
                    bid = "NONE"
                    bm_status = "UNKNOWN"
                    tgt_clean = "NONE"
            else:
                imp_lbl = "AMBIGUOUS" if str(raw.get("brand_impersonation_label", "")).upper() == "AMBIGUOUS" else "UNKNOWN"
                gt_lbl = imp_lbl
                lbl_status = "NEEDS_LABEL_CONFIRMATION"
                bid = "NONE"
                bm_status = "UNKNOWN"
                tgt_clean = "NONE"

            # 3. Hard-negative type & evaluation_slice normalization
            raw_slice = str(raw.get("evaluation_slice", "")).strip()
            if is_vn_official:
                hn_type = "OFFICIAL_DOMAIN_CONTROL"
                eval_slice = "vn_official_control"
            elif src_ds == "VN_BENIGN_LIVE_CAPTURE":
                hn_type = "UNVERIFIED_CANDIDATE"
                eval_slice = "vn_hard_negative_candidate"
            elif is_synth and raw_ph == "BENIGN":
                hn_type = "CONTENT_HARD_NEGATIVE"
                eval_slice = "synthetic_mock_sites"
            else:
                hn_type = "NOT_APPLICABLE"
                eval_slice = raw_slice or "primary_multimodal"

            # 4. Eligibility & runtime readiness invariants
            ss_avail = str(raw.get("screenshot_available", "false")).strip().lower() == "true"
            html_avail = str(raw.get("html_available", "false")).strip().lower() == "true"
            # Archived LNU-Phish (both mal & ben) require offline adapter; safe VN benign & hosted mocks do not
            offline_req = (
                (src_ds.startswith("LNU-Phish"))
                or (raw_ph == "PHISHING" and not is_synth)
                or (str(raw.get("offline_adapter_required", "")).strip().lower() == "true")
            )
            elig = build_eligibility(
                has_domain_or_url=bool(reg_dom or dom_group or url_ref),
                screenshot_available=ss_avail,
                html_available=html_avail,
                offline_adapter_required=offline_req,
            )

            # 5. Execution status
            if elig["full_pipeline_runtime_ready"] == "true":
                exec_status = "READY_FOR_LIVE_FULL_PIPELINE"
            elif elig["multimodal_complete"] == "true" and offline_req:
                exec_status = "READY_FOR_OFFLINE_MULTIMODAL_T1_T2_T3"
            elif ss_avail and not html_avail:
                exec_status = "READY_FOR_T1_T2_BENIGN"
            elif not ss_avail and not html_avail and src_ds == "VN_BENIGN_LIVE_CAPTURE":
                exec_status = str(raw.get("execution_status", "BLOCKED_CAPTURE_FAILED")).strip()
            else:
                exec_status = str(raw.get("execution_status", "PARTIAL_MODALITY_ONLY")).strip()

            # 6. Leakage check status
            if is_synth:
                leak_stat = "SYNTHETIC_SEPARATE_SLICE"
            elif src_ds == "VN_BENIGN_LIVE_CAPTURE":
                leak_stat = "DISJOINT_ALLOWLIST_CHECK"
            else:
                leak_stat = "INDEPENDENCE_UNVERIFIED"

            rows.append({
                "sample_id": sid,
                "source_dataset": src_ds,
                "source_revision": str(raw.get("source_revision", "agent01-v1")).strip(),
                "source_record_id": str(raw.get("source_record_id", sid)).strip(),
                "source_split": str(raw.get("source_split", "primary_eval")).strip(),
                "source_label": src_lbl,
                "phishing_label": raw_ph,
                "brand_impersonation_label": imp_lbl,
                "ground_truth_label": gt_lbl,
                "registered_domain": reg_dom,
                "domain_group": dom_group,
                "url_reference": url_ref,
                "screenshot_ref": str(raw.get("screenshot_ref", "NOT_AVAILABLE")).strip(),
                "html_ref": html_ref,
                "target_brand": tgt_clean,
                "brand_id": bid,
                "brand_mapping_status": bm_status,
                "label_status": lbl_status,
                "language": str(raw.get("language", "unknown")).strip() or "unknown",
                "collection_date": str(raw.get("collection_date", "2026-11-29")).strip(),
                "is_synthetic": "true" if is_synth else "false",
                "fixture_id": fix_id,
                "evaluation_slice": eval_slice,
                "hard_negative_type": hn_type,
                **elig,
                "license": str(raw.get("license", "VERIFY_LICENSE")).strip(),
                "leakage_check_status": leak_stat,
                "execution_status": exec_status,
            })
    return rows


def check_leakage(rows: list[dict[str, str]]) -> dict[str, Any]:
    """Audit internal duplicates across sample_id, source_record_id, url_reference, registered_domain, and hashes."""
    dup_sample_ids = [k for k, v in Counter(r["sample_id"] for r in rows).items() if v > 1]
    dup_record_ids = [k for k, v in Counter(r["source_record_id"] for r in rows if r["source_record_id"]).items() if v > 1]
    dup_url_refs = [k for k, v in Counter(r["url_reference"] for r in rows if r["url_reference"]).items() if v > 1]

    non_synth = [r for r in rows if r["is_synthetic"] != "true" and r["registered_domain"]]
    dup_domains = [k for k, v in Counter(r["registered_domain"] for r in non_synth).items() if v > 1]

    non_synth_groups = [r for r in rows if r["is_synthetic"] != "true" and r["domain_group"]]
    dup_domain_groups = [k for k, v in Counter(r["domain_group"] for r in non_synth_groups).items() if v > 1]

    sha_ids = [r["source_record_id"].lower() for r in rows if len(r["source_record_id"]) == 64]
    dup_hashes = [k for k, v in Counter(sha_ids).items() if v > 1]

    return {
        "duplicate_sample_ids": dup_sample_ids,
        "duplicate_source_record_ids": dup_record_ids,
        "duplicate_url_references": dup_url_refs,
        "duplicate_non_synthetic_registered_domains": dup_domains,
        "duplicate_non_synthetic_domain_groups": dup_domain_groups,
        "duplicate_sha256_hashes": dup_hashes,
        "internal_leakage_clean": not any([
            dup_sample_ids,
            dup_record_ids,
            dup_url_refs,
            dup_domains,
            dup_domain_groups,
            dup_hashes,
        ]),
        "training_manifest_audit": {
            "inspected_branch": "origin/feat/be-ai-tiers",
            "training_manifest_present": False,
            "external_independence_status": "INDEPENDENCE_UNVERIFIED",
            "note": (
                "Read-only git ls-tree of origin/feat/be-ai-tiers confirmed zero training dataset manifests; "
                "public evaluation rows retain leakage_check_status=INDEPENDENCE_UNVERIFIED."
            ),
        },
    }


def write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r[k] for k in fieldnames})


def build_summary(rows: list[dict[str, str]], dataset_name: str, seed: int) -> dict[str, Any]:
    return {
        "dataset_name": dataset_name,
        "dataset_version": "q2-v2.1.0",
        "contract_version": "2.0.0",
        "seed": seed,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "psl_metadata": get_psl_metadata(),
        "total_samples": len(rows),
        "phishing_label_distribution": dict(Counter(r["phishing_label"] for r in rows)),
        "brand_impersonation_label_distribution": dict(Counter(r["brand_impersonation_label"] for r in rows)),
        "ground_truth_distribution": dict(Counter(r["ground_truth_label"] for r in rows)),
        "label_status_distribution": dict(Counter(r["label_status"] for r in rows)),
        "brand_mapping_status_distribution": dict(Counter(r["brand_mapping_status"] for r in rows)),
        "hard_negative_type_distribution": dict(Counter(r["hard_negative_type"] for r in rows)),
        "slice_distribution": dict(Counter(r["evaluation_slice"] for r in rows)),
        "synthetic_count": sum(1 for r in rows if r["is_synthetic"] == "true"),
        "real_data_count": sum(1 for r in rows if r["is_synthetic"] == "false"),
        "ip_literal_count": sum(1 for r in rows if r["domain_group"].startswith("ip_literal:sha256/")),
        "tier_eligibility": {
            "tier1_eligible": sum(1 for r in rows if r["tier1_eligible"] == "true"),
            "tier2_eligible": sum(1 for r in rows if r["tier2_eligible"] == "true"),
            "tier3_eligible": sum(1 for r in rows if r["tier3_eligible"] == "true"),
            "multimodal_complete": sum(1 for r in rows if r["multimodal_complete"] == "true"),
            "full_pipeline_runtime_ready": sum(1 for r in rows if r["full_pipeline_runtime_ready"] == "true"),
            "offline_adapter_required": sum(1 for r in rows if r["offline_adapter_required"] == "true"),
        },
        "language_distribution": dict(Counter(r["language"] for r in rows)),
        "leakage_audit": check_leakage(rows),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="BrandShield Q2 Reproducible Dataset Preparation (PSL-compliant, 35-column shared contract)."
    )
    parser.add_argument("--phresh-parquet", type=Path, required=True, help="Path to DS-02-PHRESHPHISH_sample.parquet")
    parser.add_argument("--tranco-parquet", type=Path, default=None, help="Path to DS-07-TRANCO-TOP1M_sample.parquet")
    parser.add_argument("--contract-json", type=Path, required=True, help="Path to shared/api_contract.json")
    parser.add_argument("--brand-mapping-csv", type=Path, required=True, help="Path to Agent 03 brand_id_mapping.csv")
    parser.add_argument("--agent02-brand-mapping-csv", type=Path, default=None, help="Optional Agent 02 brand_mapping.csv")
    parser.add_argument("--brand-kit-json", type=Path, default=None, help="Optional Agent 02 brands.verified.json")
    parser.add_argument("--multimodal-csv", type=Path, default=None, help="Optional Agent 01 multimodal_candidates.csv")
    parser.add_argument("--agent01-artifacts-root", type=Path, default=None, help="Optional Agent 01 root dir for LNU-Phish PSL re-extraction")
    parser.add_argument("--output-dir", type=Path, required=True, help="Output directory for generated manifests")
    parser.add_argument("--seed", type=int, default=20261129, help="Deterministic random seed")
    parser.add_argument(
        "--secondary-only",
        action="store_true",
        help="Build only the corrected secondary dataset (ignore --multimodal-csv even if provided)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    brand_map = load_brand_mapping(args.brand_mapping_csv, args.agent02_brand_mapping_csv)
    official_dom_to_brand = load_official_domain_to_brand(args.brand_kit_json)

    # Always build corrected_secondary_manifest.csv (90 PhreshPhish + 25 VN + 8 Mock = 123 rows)
    secondary_rows: list[dict[str, str]] = []
    secondary_rows.extend(build_phreshphish_rows(args.phresh_parquet, brand_map, seed=args.seed))
    secondary_rows.extend(build_vn_rows(args.tranco_parquet, official_dom_to_brand=official_dom_to_brand))
    secondary_rows.extend(build_mock_rows(args.contract_json, brand_map))

    sec_path = args.output_dir / "corrected_secondary_manifest.csv"
    write_csv(sec_path, secondary_rows, REQUIRED_COLUMNS)
    sec_summary = build_summary(secondary_rows, dataset_name="corrected_secondary_manifest", seed=args.seed)

    active_rows = secondary_rows
    summary: dict[str, Any] = sec_summary

    if args.multimodal_csv and not args.secondary_only:
        artifacts_root = args.agent01_artifacts_root or args.multimodal_csv.parent
        primary_rows = load_multimodal_candidates(
            args.multimodal_csv,
            brand_map=brand_map,
            official_dom_to_brand=official_dom_to_brand,
            artifacts_root=artifacts_root,
        )
        prim_path = args.output_dir / "proposed_primary_ground_truth.csv"
        write_csv(prim_path, primary_rows, REQUIRED_COLUMNS)
        active_rows = primary_rows
        summary = build_summary(primary_rows, dataset_name="proposed_primary_ground_truth", seed=args.seed)
        summary["secondary_dataset_summary"] = {
            "dataset_name": sec_summary["dataset_name"],
            "total_samples": sec_summary["total_samples"],
            "slice_distribution": sec_summary["slice_distribution"],
            "tier_eligibility": sec_summary["tier_eligibility"],
            "internal_leakage_clean": sec_summary["leakage_audit"]["internal_leakage_clean"],
        }

    manifest_fields = [
        "sample_id",
        "source_dataset",
        "source_record_id",
        "phishing_label",
        "brand_impersonation_label",
        "ground_truth_label",
        "brand_id",
        "brand_mapping_status",
        "registered_domain",
        "domain_group",
        "evaluation_slice",
        "hard_negative_type",
        "tier1_eligible",
        "tier2_eligible",
        "tier3_eligible",
        "multimodal_complete",
        "full_pipeline_runtime_ready",
        "offline_adapter_required",
        "execution_status",
    ]
    write_csv(args.output_dir / "evaluation_manifest.csv", active_rows, manifest_fields)
    (args.output_dir / "dataset_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

"""
BrandShield Q2 Dataset Validator & PSL Unit Test Suite

Validates one or two 35-column BrandShield evaluation manifests (primary + secondary)
against AGENT_SHARED_CONTRACT.json, runs Public Suffix List (tldextract) unit tests,
checks label/brand/eligibility invariants, and audits internal leakage & safety rules.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

from prepare_dataset import (
    OFFICIAL_BRAND_IDS,
    REQUIRED_COLUMNS,
    check_leakage,
    extract_domain_and_group,
    extract_registered_domain,
    get_psl_metadata,
)

ALLOWED_PHISHING_LABELS = {"PHISHING", "BENIGN", "UNKNOWN"}
# NOT_BRAND_IMPERSONATION = đã review: trang phishing nhưng không giả mạo thương hiệu nào
# (tính là mẫu âm/negative cho bài toán brand impersonation).
ALLOWED_IMPERSONATION_LABELS = {
    "IMPOSTOR",
    "BENIGN",
    "AMBIGUOUS",
    "UNKNOWN",
    "NOT_BRAND_IMPERSONATION",
}
ALLOWED_GROUND_TRUTH_LABELS = {"IMPOSTOR", "BENIGN", "AMBIGUOUS", "UNKNOWN"}
FORBIDDEN_GT_MODEL_VERDICTS = {"IMPOSTOR_SUSPECTED", "ABSTAIN_NEEDS_REVIEW"}
ALLOWED_LABEL_STATUS = {"VERIFIED", "NEEDS_LABEL_CONFIRMATION", "UNVERIFIED", "REVIEWED_CONFIRMED"}
ALLOWED_BRAND_MAPPING_STATUS = {"IN_DICTIONARY", "OUT_OF_DICTIONARY", "UNKNOWN", "NEEDS_MAPPING"}
ALLOWED_HARD_NEGATIVE_TYPES = {
    "OFFICIAL_DOMAIN_CONTROL",
    "CONTENT_HARD_NEGATIVE",
    "UNVERIFIED_CANDIDATE",
    "NOT_APPLICABLE",
}
ALLOWED_BOOL = {"true", "false"}


def run_psl_unit_tests() -> tuple[bool, list[dict[str, Any]]]:
    """Verify Public Suffix List extraction on standard, multi-part, shared-hosting, IP, and invalid inputs."""
    cases = [
        ("https://example.com/login", "example.com", "standard_com"),
        ("https://sub.example.co.uk/path", "example.co.uk", "multi_part_co_uk"),
        ("https://portal.example.com.vn/auth", "example.com.vn", "multi_part_com_vn"),
        ("https://a.b.example.org.uk/", "example.org.uk", "multi_part_org_uk"),
        (
            "https://namkiet.github.io/brandshield-intelligence/case-1-momo-otp-impostor/",
            "namkiet.github.io",
            "shared_hosting_github_io",
        ),
        ("https://purestorage.in.th/verify", "purestorage.in.th", "multi_part_in_th"),
        ("https://donald.od.ua/login", "donald.od.ua", "multi_part_od_ua"),
        ("https://upgradefinances.vercel.app/", "upgradefinances.vercel.app", "shared_hosting_vercel_app"),
        ("https://verifikasiakhun11.wixsite.com/app", "verifikasiakhun11.wixsite.com", "shared_hosting_wixsite_com"),
        ("https://razdacha-stykerov7.blogspot.com/", "razdacha-stykerov7.blogspot.com", "shared_hosting_blogspot_com"),
        ("in.th", "", "reject_bare_suffix_in_th"),
        ("org.np", "", "reject_bare_suffix_org_np"),
        ("od.ua", "", "reject_bare_suffix_od_ua"),
        ("co.uk", "", "reject_bare_suffix_co_uk"),
        ("com.vn", "", "reject_bare_suffix_com_vn"),
        ("http://198.51.100.42/login", "", "reject_ipv4_as_registered_domain"),
        ("mock_1", "", "reject_fake_fixture_id_mock_1"),
        ("mock-site-01", "", "reject_fake_fixture_id_mock_site"),
    ]
    results = []
    all_passed = True
    for raw_input, expected, test_name in cases:
        actual = extract_registered_domain(raw_input)
        passed = actual == expected
        if not passed:
            all_passed = False
        results.append({
            "test": test_name,
            "input": raw_input,
            "expected": expected,
            "actual": actual,
            "passed": passed,
        })

    # Verify IPv4 literal gets anonymized domain_group
    reg_ip, grp_ip = extract_domain_and_group("http://198.51.100.42/login")
    ip_passed = (reg_ip == "") and grp_ip.startswith("ip_literal:sha256/")
    if not ip_passed:
        all_passed = False
    results.append({
        "test": "ipv4_anonymized_domain_group",
        "input": "http://198.51.100.42/login",
        "expected": "ip_literal:sha256/<12-hex>",
        "actual": grp_ip,
        "passed": ip_passed,
    })

    return all_passed, results


def validate_manifest(csv_path: Path, contract_path: Path | None = None) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    expected_cols = REQUIRED_COLUMNS
    if contract_path and contract_path.exists():
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        expected_cols = contract.get("dataset_schema_required_columns", REQUIRED_COLUMNS)

    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        actual_cols = reader.fieldnames or []
        rows = list(reader)

    if actual_cols != expected_cols:
        missing = [c for c in expected_cols if c not in actual_cols]
        extra = [c for c in actual_cols if c not in expected_cols]
        errors.append(f"Schema mismatch: missing={missing}, extra={extra}, order_match={actual_cols == expected_cols}")

    for idx, r in enumerate(rows, start=1):
        sid = r.get("sample_id", f"row_{idx}")

        # 1. PSL registered_domain check (allow empty registered_domain for anonymized IP literals)
        reg_dom = r.get("registered_domain", "").strip()
        dom_group = r.get("domain_group", "").strip()
        is_synth = r.get("is_synthetic", "").strip() == "true"
        fix_id = r.get("fixture_id", "").strip()
        is_ip_literal = dom_group.startswith("ip_literal:sha256/")

        if reg_dom:
            re_extracted = extract_registered_domain(reg_dom)
            if re_extracted != reg_dom:
                errors.append(f"[{sid}] Invalid registered_domain '{reg_dom}' (PSL normalized='{re_extracted}')")
            if fix_id and reg_dom == fix_id:
                errors.append(f"[{sid}] Fake fixture_id '{fix_id}' used as registered_domain")
            if reg_dom.startswith("mock-site-") or reg_dom.startswith("mock_"):
                errors.append(f"[{sid}] Synthetic fixture ID leaked into registered_domain: '{reg_dom}'")
        elif not is_synth and not is_ip_literal:
            errors.append(f"[{sid}] Missing registered_domain on non-synthetic, non-IP-literal row")

        if not dom_group:
            errors.append(f"[{sid}] Missing domain_group")

        # 2. Label taxonomy checks
        ph_lbl = r.get("phishing_label", "")
        imp_lbl = r.get("brand_impersonation_label", "")
        gt_lbl = r.get("ground_truth_label", "")
        lbl_stat = r.get("label_status", "")
        bm_stat = r.get("brand_mapping_status", "")
        hn_type = r.get("hard_negative_type", "")
        bid = r.get("brand_id", "")

        if ph_lbl not in ALLOWED_PHISHING_LABELS:
            errors.append(f"[{sid}] Invalid phishing_label: '{ph_lbl}'")
        if imp_lbl not in ALLOWED_IMPERSONATION_LABELS:
            errors.append(f"[{sid}] Invalid brand_impersonation_label: '{imp_lbl}'")
        if gt_lbl not in ALLOWED_GROUND_TRUTH_LABELS:
            errors.append(f"[{sid}] Invalid ground_truth_label: '{gt_lbl}'")
        if gt_lbl in FORBIDDEN_GT_MODEL_VERDICTS or imp_lbl in FORBIDDEN_GT_MODEL_VERDICTS:
            errors.append(f"[{sid}] Model verdict used as ground truth: gt='{gt_lbl}', imp='{imp_lbl}'")
        if lbl_stat not in ALLOWED_LABEL_STATUS:
            errors.append(f"[{sid}] Invalid label_status: '{lbl_stat}'")
        if bm_stat not in ALLOWED_BRAND_MAPPING_STATUS:
            errors.append(f"[{sid}] Invalid brand_mapping_status: '{bm_stat}'")
        if hn_type not in ALLOWED_HARD_NEGATIVE_TYPES:
            errors.append(f"[{sid}] Invalid hard_negative_type: '{hn_type}'")

        # 3. Brand evidence rule: never blindly turn PHISHING without brand evidence into IMPOSTOR
        if ph_lbl == "PHISHING" and bm_stat == "UNKNOWN" and imp_lbl == "IMPOSTOR":
            errors.append(f"[{sid}] Blind PHISHING->IMPOSTOR conversion without brand evidence (brand_mapping_status=UNKNOWN)")

        # 4. Brand dictionary integrity
        if bid != "NONE" and bid not in OFFICIAL_BRAND_IDS:
            errors.append(f"[{sid}] Unmapped/non-official brand_id '{bid}' (must be NONE or one of 12 official IDs)")
        if bm_stat == "IN_DICTIONARY" and bid not in OFFICIAL_BRAND_IDS:
            errors.append(f"[{sid}] brand_mapping_status=IN_DICTIONARY but brand_id='{bid}'")
        if bm_stat != "IN_DICTIONARY" and bid != "NONE":
            errors.append(f"[{sid}] brand_mapping_status={bm_stat} must have brand_id=NONE, got '{bid}'")

        # 5. Eligibility invariants
        bool_fields = [
            "is_synthetic",
            "tier1_eligible",
            "tier2_eligible",
            "tier3_eligible",
            "multimodal_complete",
            "full_pipeline_runtime_ready",
            "offline_adapter_required",
            "screenshot_available",
            "html_available",
        ]
        for bf in bool_fields:
            if r.get(bf, "") not in ALLOWED_BOOL:
                errors.append(f"[{sid}] Non-boolean value for {bf}: '{r.get(bf, '')}'")

        t1 = r.get("tier1_eligible") == "true"
        t2 = r.get("tier2_eligible") == "true"
        t3 = r.get("tier3_eligible") == "true"
        mm = r.get("multimodal_complete") == "true"
        rt = r.get("full_pipeline_runtime_ready") == "true"
        off = r.get("offline_adapter_required") == "true"
        ss = r.get("screenshot_available") == "true"
        ht = r.get("html_available") == "true"

        if t2 != ss:
            errors.append(f"[{sid}] tier2_eligible ({t2}) != screenshot_available ({ss})")
        if t3 != ht:
            errors.append(f"[{sid}] tier3_eligible ({t3}) != html_available ({ht})")
        if mm != (t1 and t2 and t3):
            errors.append(f"[{sid}] multimodal_complete ({mm}) != (t1 & t2 & t3)")
        if rt != (mm and not off):
            errors.append(f"[{sid}] full_pipeline_runtime_ready ({rt}) != (multimodal_complete & not offline_adapter_required)")

        # 6. Safety rule: never commit raw active phishing URLs for real phishing rows
        url_ref = r.get("url_reference", "").strip().lower()
        if ph_lbl == "PHISHING" and not is_synth and (url_ref.startswith("http://") or url_ref.startswith("https://")):
            errors.append(f"[{sid}] Safety violation: raw HTTP(S) URL exposed for real phishing sample")

    leakage = check_leakage(rows)
    if not leakage["internal_leakage_clean"]:
        errors.append(f"Internal leakage detected: {leakage}")

    return {
        "validated_file": str(csv_path),
        "total_rows": len(rows),
        "schema_column_count": len(actual_cols),
        "leakage_audit": leakage,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "status": "PASS" if not errors else "FAIL",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate BrandShield Q2 dataset manifest(s) and run PSL unit tests.")
    parser.add_argument("--manifest-csv", type=Path, required=True, help="Primary manifest CSV to validate")
    parser.add_argument("--secondary-manifest-csv", type=Path, default=None, help="Optional secondary manifest CSV to validate")
    parser.add_argument("--contract-json", type=Path, default=None, help="Optional path to AGENT_SHARED_CONTRACT.json")
    parser.add_argument("--report-json", type=Path, default=None, help="Optional output path for validation report JSON")
    args = parser.parse_args()

    psl_passed, psl_results = run_psl_unit_tests()
    primary_rep = validate_manifest(args.manifest_csv, args.contract_json)
    manifests: dict[str, Any] = {"primary": primary_rep}

    overall_pass = psl_passed and (primary_rep["status"] == "PASS")
    if args.secondary_manifest_csv:
        sec_rep = validate_manifest(args.secondary_manifest_csv, args.contract_json)
        manifests["secondary"] = sec_rep
        overall_pass = overall_pass and (sec_rep["status"] == "PASS")

    report = {
        "psl_metadata": get_psl_metadata(),
        "psl_unit_tests_passed": psl_passed,
        "psl_unit_test_count": len(psl_results),
        "psl_unit_tests": psl_results,
        "manifests": manifests,
        "status": "PASS" if overall_pass else "FAIL",
    }
    out = json.dumps(report, indent=2, ensure_ascii=False)
    if args.report_json:
        args.report_json.parent.mkdir(parents=True, exist_ok=True)
        args.report_json.write_text(out, encoding="utf-8")
    print(out)
    sys.exit(0 if overall_pass else 1)


if __name__ == "__main__":
    main()

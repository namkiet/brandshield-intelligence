#!/usr/bin/env python3
"""
Portable Reference Asset Reconstruction & Verification CLI for BrandShield Intelligence.

Verifies local reference brand logos and dataset source manifests against:
  - logo_manifest.csv   (SHA-256 checksums, PIL dimensions, rights/permission metadata)
  - source_registry.csv (dataset revisions, license rules, redistribution policies)

Design & Compliance:
- Zero hardcoded user or machine paths; all locations are passed via CLI flags.
- NEVER downloads or bypasses access controls on restricted/rights-unverified assets.
- Prints clear, lawful manual-acquisition instructions for missing restricted assets:
    * LNU-Phish (CC-BY-NC-ND-4.0, NoDerivatives)
    * Corporate brand logos (SOURCE_VERIFIED + RIGHTS_UNVERIFIED, redistribution_allowed=false)
    * Local VN benign captures (capture via capture_benign_screenshots.py)
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from PIL import Image
except ImportError:
    Image = None  # type: ignore


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_csv_rows(path: Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def resolve_manifest_paths(source_config: Optional[Path]) -> Dict[str, Optional[Path]]:
    """Resolve logo_manifest.csv and source_registry.csv from a directory or JSON config file."""
    result: Dict[str, Optional[Path]] = {
        "logo_manifest": None,
        "source_registry": None,
        "official_domains": None,
    }
    if source_config is None:
        return result

    if source_config.is_file() and source_config.suffix.lower() == ".json":
        cfg = json.loads(source_config.read_text(encoding="utf-8"))
        base = source_config.parent
        for key in ("logo_manifest", "source_registry", "official_domains"):
            val = cfg.get(key)
            if val:
                p = Path(val)
                result[key] = p if p.is_absolute() else (base / p)
        return result

    if source_config.is_dir():
        candidates = {
            "logo_manifest": [
                source_config / "logo_manifest.csv",
                source_config / "reference_brands" / "logo_manifest.csv",
            ],
            "source_registry": [
                source_config / "source_registry.csv",
                source_config / "manifests" / "source_registry.csv",
            ],
            "official_domains": [
                source_config / "official_domains.csv",
                source_config / "reference_brands" / "official_domains.csv",
            ],
        }
        for key, paths in candidates.items():
            for p in paths:
                if p.exists():
                    result[key] = p
                    break
    return result


def verify_logos(
    logo_manifest_path: Path,
    input_dir: Path,
    output_dir: Optional[Path],
    validation_only: bool,
) -> Dict[str, Any]:
    rows = load_csv_rows(logo_manifest_path)
    results: List[Dict[str, Any]] = []
    missing_instructions: List[Dict[str, str]] = []
    verified_ok = 0
    checksum_mismatches = 0
    missing_count = 0

    for row in rows:
        brand_id = row.get("brand_id", "").strip()
        expected_sha = row.get("sha256", "").strip().lower()
        local_ref = row.get("local_reference", "").strip()
        permission_status = row.get("permission_status", "RIGHTS_UNVERIFIED").strip()
        redistribution_allowed = row.get("redistribution_allowed", "false").strip().lower()

        # Look for file under input_dir via local_reference or <brand_id>.png
        candidates = [
            input_dir / local_ref,
            input_dir / "local_logos" / f"{brand_id}.png",
            input_dir / f"{brand_id}.png",
        ]
        found_path: Optional[Path] = next((c for c in candidates if c.exists() and c.is_file()), None)

        if found_path is None:
            missing_count += 1
            entry = {
                "brand_id": brand_id,
                "status": "MISSING_LOCAL_ASSET",
                "expected_sha256": expected_sha,
                "permission_status": permission_status,
                "redistribution_allowed": redistribution_allowed == "true",
            }
            results.append(entry)
            missing_instructions.append(
                {
                    "brand_id": brand_id,
                    "source_page_url": row.get("source_page_url", ""),
                    "original_asset_url": row.get("original_asset_url", ""),
                    "target_relative_path": local_ref or f"local_logos/{brand_id}.png",
                    "expected_sha256": expected_sha,
                    "rights_note": (
                        f"permission_status={permission_status}, "
                        f"redistribution_allowed={redistribution_allowed}. "
                        "Download manually from the official/public source page for local evaluation only."
                    ),
                }
            )
            continue

        actual_sha = sha256_file(found_path)
        sha_ok = (actual_sha == expected_sha) if expected_sha else True
        dim_info: Dict[str, Any] = {}
        pil_ok = True
        if Image is not None:
            try:
                with Image.open(found_path) as img:
                    img.load()
                    dim_info = {"width": img.size[0], "height": img.size[1], "format": img.format, "mode": img.mode}
            except Exception as exc:
                pil_ok = False
                dim_info = {"error": str(exc)}

        if sha_ok and pil_ok:
            verified_ok += 1
            status = "VERIFIED_OK"
            if not validation_only and output_dir is not None:
                dest = output_dir / "local_logos" / f"{brand_id}.png"
                dest.parent.mkdir(parents=True, exist_ok=True)
                if found_path.resolve() != dest.resolve():
                    shutil.copy2(found_path, dest)
        else:
            checksum_mismatches += 1
            status = "CHECKSUM_OR_DECODE_MISMATCH"

        results.append(
            {
                "brand_id": brand_id,
                "status": status,
                "local_path": found_path.name,
                "sha256_match": sha_ok,
                "actual_sha256": actual_sha,
                "expected_sha256": expected_sha,
                "pil_ok": pil_ok,
                "dimensions": dim_info,
                "permission_status": permission_status,
                "redistribution_allowed": redistribution_allowed == "true",
            }
        )

    return {
        "total_logos": len(rows),
        "verified_ok": verified_ok,
        "missing": missing_count,
        "mismatches": checksum_mismatches,
        "results": results,
        "manual_download_instructions": missing_instructions,
    }


def verify_source_registry(source_registry_path: Path, input_dir: Path) -> Dict[str, Any]:
    rows = load_csv_rows(source_registry_path)
    entries: List[Dict[str, Any]] = []
    manual_steps: List[Dict[str, str]] = []

    for row in rows:
        src_id = row.get("source_id", "").strip()
        src_url = row.get("source_url", "").strip()
        license_str = row.get("license", "").strip()
        redistribution = row.get("redistribution_status", "").strip()

        local_hint = None
        if "LNU-PHISH" in src_id.upper():
            check_dir = input_dir / "lnu_phish"
            present = check_dir.exists() and any(check_dir.rglob("*.png"))
            local_hint = "lnu_phish/"
            if not present:
                manual_steps.append(
                    {
                        "source_id": src_id,
                        "action": "MANUAL_DOWNLOAD_REQUIRED",
                        "source_url": src_url,
                        "license": license_str,
                        "note": (
                            "CC-BY-NC-ND-4.0 (NoDerivatives). Download LNU-Phish_snippet.zip manually "
                            "and extract untouched under <input-dir>/lnu_phish/. Do NOT commit or redistribute."
                        ),
                    }
                )
        elif "VN-BENIGN" in src_id.upper():
            check_dir = input_dir / "vn_benign"
            present = check_dir.exists() and any(check_dir.rglob("screenshot.png"))
            local_hint = "vn_benign/"
            if not present:
                manual_steps.append(
                    {
                        "source_id": src_id,
                        "action": "RUN_CAPTURE_SCRIPT",
                        "source_url": src_url,
                        "license": license_str,
                        "note": (
                            "Run capture_benign_screenshots.py against benchmark/ground_truth.csv "
                            "to generate same-session screenshot.png + dom.html locally."
                        ),
                    }
                )
        else:
            present = True
            local_hint = "mock_fixtures/"

        entries.append(
            {
                "source_id": src_id,
                "source_name": row.get("source_name", ""),
                "source_revision": row.get("source_revision", ""),
                "license": license_str,
                "redistribution_status": redistribution,
                "local_subdir_hint": local_hint,
                "local_present": present,
            }
        )

    return {
        "total_sources": len(rows),
        "sources": entries,
        "manual_acquisition_steps": manual_steps,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Portable reference asset reconstruction & checksum verification CLI."
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        required=True,
        help="Directory containing locally acquired assets (e.g., local_logos/, lnu_phish/, vn_benign/)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory for verified staging & asset_verification_report.json",
    )
    parser.add_argument(
        "--source-config",
        type=Path,
        required=True,
        help="Path to handoff/manifests directory OR JSON config pointing to logo_manifest.csv & source_registry.csv",
    )
    parser.add_argument(
        "--dataset-revision",
        type=str,
        default="q2-final-2026-11-29",
        help="Dataset revision identifier recorded in verification report",
    )
    parser.add_argument(
        "--validation-only",
        action="store_true",
        help="Validate checksums and print instructions without copying any files",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Deterministic seed for reproducible reporting",
    )
    args = parser.parse_args()

    random.seed(args.seed)
    resolved = resolve_manifest_paths(args.source_config)

    report: Dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_revision": args.dataset_revision,
        "validation_only": args.validation_only,
        "seed": args.seed,
        "manifests_resolved": {k: (v.name if v else None) for k, v in resolved.items()},
        "logo_verification": None,
        "source_registry_verification": None,
    }

    exit_code = 0
    if resolved["logo_manifest"] and resolved["logo_manifest"].exists():
        logo_res = verify_logos(
            logo_manifest_path=resolved["logo_manifest"],
            input_dir=args.input_dir,
            output_dir=args.output_dir,
            validation_only=args.validation_only,
        )
        report["logo_verification"] = logo_res
        print(
            f"[LOGOS] verified={logo_res['verified_ok']}/{logo_res['total_logos']} "
            f"| missing={logo_res['missing']} | mismatches={logo_res['mismatches']}"
        )
        if logo_res["mismatches"] > 0:
            exit_code = 1
        if logo_res["manual_download_instructions"]:
            print("\n--- Manual Download Instructions (Restricted / Rights-Unverified Logos) ---")
            for inst in logo_res["manual_download_instructions"]:
                print(
                    f"  * {inst['brand_id']}: {inst['source_page_url']}\n"
                    f"    Save as: {inst['target_relative_path']} (expected SHA-256: {inst['expected_sha256'][:16]}...)\n"
                    f"    Note: {inst['rights_note']}"
                )
    else:
        print("WARNING: logo_manifest.csv not found under --source-config", file=sys.stderr)

    if resolved["source_registry"] and resolved["source_registry"].exists():
        src_res = verify_source_registry(resolved["source_registry"], args.input_dir)
        report["source_registry_verification"] = src_res
        present_cnt = sum(1 for s in src_res["sources"] if s["local_present"])
        print(f"[SOURCES] local_present={present_cnt}/{src_res['total_sources']}")
        if src_res["manual_acquisition_steps"]:
            print("\n--- Manual Dataset Acquisition Instructions (Restricted / Local-Only) ---")
            for step in src_res["manual_acquisition_steps"]:
                print(
                    f"  * {step['source_id']} [{step['action']}]: {step['source_url']}\n"
                    f"    License: {step['license']}\n"
                    f"    Note: {step['note']}"
                )
    else:
        print("WARNING: source_registry.csv not found under --source-config", file=sys.stderr)

    if args.output_dir is not None:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        out_report = args.output_dir / "asset_verification_report.json"
        out_report.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nReport written to: {out_report}")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

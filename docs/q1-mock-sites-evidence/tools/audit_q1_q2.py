#!/usr/bin/env python3
"""
BrandShield Intelligence — Reusable Automated Q1/Q2 Audit Tool (Agent 02 QA)

Strictly read-only against the target repository (--repo-root). Writes reports ONLY
to --output-dir:
  - Q1_Q2_AUDIT_RESULTS.json
  - Q1_Q2_AUDIT_RESULTS.csv
  - Q1_Q2_AUDIT_SUMMARY.md

Exit codes:
  0 — All mandatory checks pass, 0 validation failures, 0 critical blockers
  1 — One or more validation failures (FAIL)
  2 — One or more critical checks blocked (BLOCKED)
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import unquote

try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False


RESULT_COLUMNS = [
    "check_id",
    "task_id",
    "check_category",
    "file_path",
    "expected_result",
    "actual_result",
    "severity",
    "status",
    "evidence",
    "suggested_action",
]

WINDOWS_ABS_RE = re.compile(r"^[A-Za-z]:[\\/]")
POSIX_LOCAL_ABS_RE = re.compile(r"^/(?:Users|home|mnt|var|tmp|opt|etc|root|c|d|e)/", re.IGNORECASE)
MD_INLINE_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+[\"'][^\"']*[\"'])?\)")
MD_REF_LINK_RE = re.compile(r"^\s*\[[^\]]+\]:\s*(\S+)", re.MULTILINE)
BACKTICK_RE = re.compile(r"`([^`\n]+)`")


@dataclass
class AuditRecord:
    check_id: str
    task_id: str
    check_category: str
    file_path: str
    expected_result: str
    actual_result: str
    severity: str  # P0, P1, P2, INFO
    status: str    # PASS, FAIL, BLOCKED, NEEDS_REVIEW, NOT_RUN
    evidence: str
    suggested_action: str


class AuditRunner:
    def __init__(
        self,
        repo_root: Path,
        config: dict[str, Any],
        rtm_csv: Path | None = None,
        local_artifacts_root: Path | None = None,
    ) -> None:
        self.repo_root = repo_root.resolve()
        self.config = config
        self.rtm_csv = rtm_csv.resolve() if rtm_csv else None
        self.local_artifacts_root = local_artifacts_root.resolve() if local_artifacts_root else None
        self.records: list[AuditRecord] = []
        self._seq: dict[str, int] = {}
        self._repo_basename_index: dict[str, list[str]] = {}

    def _next_id(self, prefix: str) -> str:
        n = self._seq.get(prefix, 0) + 1
        self._seq[prefix] = n
        return f"{prefix}-{n:03d}"

    def add(
        self,
        prefix: str,
        task_id: str,
        category: str,
        file_path: str,
        expected: str,
        actual: str,
        severity: str,
        status: str,
        evidence: str,
        action: str,
    ) -> None:
        self.records.append(
            AuditRecord(
                check_id=self._next_id(prefix),
                task_id=task_id,
                check_category=category,
                file_path=file_path,
                expected_result=expected,
                actual_result=actual,
                severity=severity,
                status=status,
                evidence=evidence,
                suggested_action=action,
            )
        )

    def _build_repo_index(self) -> None:
        if self._repo_basename_index or not self.repo_root.exists():
            return
        skip_dirs = {".git", "node_modules", ".next", "__pycache__", ".pytest_cache", ".venv", "venv"}
        for root, dirs, files in os.walk(self.repo_root):
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            for fname in files:
                full = Path(root) / fname
                rel = full.relative_to(self.repo_root).as_posix()
                self._repo_basename_index.setdefault(fname, []).append(rel)

    @staticmethod
    def _strip_fenced_code_blocks(text: str) -> str:
        """Replace fenced code block lines with empty lines to preserve line numbers."""
        out: list[str] = []
        in_fence = False
        fence_char = ""
        for line in text.splitlines():
            stripped = line.lstrip()
            if not in_fence and (stripped.startswith("```") or stripped.startswith("~~~")):
                in_fence = True
                fence_char = stripped[:3]
                out.append("")
            elif in_fence and stripped.startswith(fence_char):
                in_fence = False
                out.append("")
            elif in_fence:
                out.append("")
            else:
                out.append(line)
        return "\n".join(out)

    @staticmethod
    def _is_valid_relative_path(path_str: str) -> bool:
        if not path_str or not path_str.strip():
            return False
        p = path_str.strip()
        if p.startswith("/") or p.startswith("\\") or WINDOWS_ABS_RE.match(p):
            return False
        parts = Path(p.replace("\\", "/")).parts
        if ".." in parts:
            return False
        return True

    @staticmethod
    def _infer_task_id(rel_path: str) -> str:
        norm = rel_path.replace("\\", "/")
        if norm.startswith("docs/q1-mock-sites-evidence"):
            return "Q1"
        if norm.startswith("benchmark"):
            return "Q2"
        return "GLOBAL"

    # ------------------------------------------------------------------
    # Category 1: File Existence Check (from RTM CSV)
    # ------------------------------------------------------------------
    def run_file_existence_checks(self) -> None:
        if self.rtm_csv is None:
            self.add(
                "EXIST",
                "GLOBAL",
                "FILE_EXISTENCE",
                "(none)",
                "RTM CSV provided for requirement file existence verification",
                "Skipped (--rtm-csv not provided)",
                "INFO",
                "NOT_RUN",
                "No --rtm-csv argument was supplied.",
                "Pass --rtm-csv <path/to/REQUIREMENTS_TRACEABILITY_MATRIX.csv> to enable RTM checks.",
            )
            return

        if not self.rtm_csv.is_file():
            self.add(
                "EXIST",
                "GLOBAL",
                "FILE_EXISTENCE",
                str(self.rtm_csv),
                "RTM CSV file exists and is readable",
                "File not found",
                "P0",
                "BLOCKED",
                f"Specified --rtm-csv does not exist: {self.rtm_csv}",
                "Provide a valid path to REQUIREMENTS_TRACEABILITY_MATRIX.csv.",
            )
            return

        try:
            with open(self.rtm_csv, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                rows = list(reader)
        except Exception as exc:
            self.add(
                "EXIST",
                "GLOBAL",
                "FILE_EXISTENCE",
                str(self.rtm_csv),
                "Valid UTF-8 CSV file",
                f"Read error: {exc}",
                "P0",
                "BLOCKED",
                str(exc),
                "Fix CSV encoding or syntax in REQUIREMENTS_TRACEABILITY_MATRIX.csv.",
            )
            return

        if not rows:
            self.add(
                "EXIST",
                "GLOBAL",
                "FILE_EXISTENCE",
                str(self.rtm_csv),
                "At least 1 requirement row",
                "0 rows",
                "P0",
                "BLOCKED",
                "RTM CSV has header only and no requirement rows.",
                "Populate REQUIREMENTS_TRACEABILITY_MATRIX.csv with Q1/Q2 requirements.",
            )
            return

        for row in rows:
            req_id = (row.get("requirement_id") or "UNKNOWN").strip()
            task_id = (row.get("task_id") or "GLOBAL").strip()
            exp_path = (row.get("expected_path") or "").strip()
            priority = (row.get("priority") or "MANDATORY").strip().upper()
            severity = "P0" if priority == "MANDATORY" else ("P1" if priority == "CONDITIONAL" else "P2")

            if not self._is_valid_relative_path(exp_path):
                self.add(
                    "EXIST",
                    task_id,
                    "FILE_EXISTENCE",
                    exp_path or "(empty)",
                    f"{req_id}: valid relative path inside repo",
                    f"Invalid path: '{exp_path}'",
                    severity,
                    "FAIL",
                    f"RTM row {req_id} has invalid/non-relative expected_path.",
                    f"Update expected_path for {req_id} to a clean relative path.",
                )
                continue

            target = self.repo_root / exp_path
            if not target.exists():
                self.add(
                    "EXIST",
                    task_id,
                    "FILE_EXISTENCE",
                    exp_path,
                    f"{req_id}: file exists and is non-empty ({priority})",
                    "MISSING",
                    severity,
                    "FAIL",
                    f"{req_id} ({row.get('requirement_description', '').strip()}): not found at {exp_path}",
                    f"Create or restore {exp_path} to satisfy {req_id}.",
                )
            elif target.is_file() and target.stat().st_size == 0:
                self.add(
                    "EXIST",
                    task_id,
                    "FILE_EXISTENCE",
                    exp_path,
                    f"{req_id}: non-empty file ({priority})",
                    "EMPTY (0 bytes)",
                    severity,
                    "FAIL",
                    f"{req_id}: file exists at {exp_path} but is 0 bytes.",
                    f"Populate {exp_path} with required deliverable content.",
                )
            else:
                size_bytes = target.stat().st_size if target.is_file() else -1
                self.add(
                    "EXIST",
                    task_id,
                    "FILE_EXISTENCE",
                    exp_path,
                    f"{req_id}: file exists and is non-empty ({priority})",
                    f"EXISTS ({size_bytes} bytes)" if size_bytes >= 0 else "EXISTS (directory)",
                    "INFO",
                    "PASS",
                    f"{req_id} verified at {exp_path}.",
                    "None",
                )

    # ------------------------------------------------------------------
    # Category 2: Markdown Hyperlink Check
    # ------------------------------------------------------------------
    def run_markdown_link_checks(self) -> None:
        scan_roots = self.config.get("markdown_scan_roots", ["docs/q1-mock-sites-evidence", "benchmark"])
        for root_rel in scan_roots:
            root_dir = self.repo_root / root_rel
            task_id = self._infer_task_id(root_rel)
            if not root_dir.exists():
                self.add(
                    "LINK",
                    task_id,
                    "MARKDOWN_LINKS",
                    root_rel,
                    "Markdown scan directory exists",
                    "MISSING",
                    "P0",
                    "FAIL",
                    f"Configured markdown scan root does not exist: {root_rel}",
                    f"Ensure directory {root_rel} exists in repository.",
                )
                continue

            md_files = sorted(root_dir.rglob("*.md"))
            total_links = 0
            broken_count = 0

            for md_file in md_files:
                rel_md = md_file.relative_to(self.repo_root).as_posix()
                try:
                    raw_text = md_file.read_text(encoding="utf-8")
                except Exception as exc:
                    self.add(
                        "LINK",
                        task_id,
                        "MARKDOWN_LINKS",
                        rel_md,
                        "Readable UTF-8 Markdown file",
                        f"Read error: {exc}",
                        "P0",
                        "FAIL",
                        str(exc),
                        f"Fix UTF-8 encoding in {rel_md}.",
                    )
                    broken_count += 1
                    continue

                clean_text = self._strip_fenced_code_blocks(raw_text)
                for line_no, line in enumerate(clean_text.splitlines(), start=1):
                    targets = MD_INLINE_LINK_RE.findall(line) + MD_REF_LINK_RE.findall(line)
                    for raw_target in targets:
                        target = raw_target.strip().strip("<>")
                        if not target or target.startswith("#"):
                            continue
                        lower = target.lower()
                        if lower.startswith("http://") or lower.startswith("https://") or lower.startswith("mailto:"):
                            continue

                        total_links += 1

                        # Flag local absolute paths or file:// URIs
                        if lower.startswith("file://") or WINDOWS_ABS_RE.match(target) or POSIX_LOCAL_ABS_RE.match(target):
                            broken_count += 1
                            self.add(
                                "LINK",
                                task_id,
                                "MARKDOWN_LINKS",
                                rel_md,
                                "Relative repo hyperlink (no local absolute path)",
                                f"Local absolute path at line {line_no}: {target}",
                                "P0",
                                "FAIL",
                                f"{rel_md}:{line_no} links to machine-specific absolute path '{target}'.",
                                f"Replace '{target}' with a portable relative path inside the repository.",
                            )
                            continue

                        # Strip anchor and query string
                        path_part = unquote(target.split("#", 1)[0].split("?", 1)[0]).strip()
                        if not path_part:
                            continue

                        resolved = (md_file.parent / path_part).resolve()
                        try:
                            resolved.relative_to(self.repo_root)
                            inside_repo = True
                        except ValueError:
                            inside_repo = False

                        if not inside_repo or not resolved.exists():
                            broken_count += 1
                            sev = "P1" if "/mock-sites-detail/" in rel_md else "P0"
                            self.add(
                                "LINK",
                                task_id,
                                "MARKDOWN_LINKS",
                                rel_md,
                                "Target file/directory exists inside repository",
                                f"Broken relative link at line {line_no}: {target}",
                                sev,
                                "FAIL",
                                f"{rel_md}:{line_no} -> '{target}' does not resolve to an existing repo path.",
                                f"Fix link target '{target}' or create the missing file.",
                            )

            if broken_count == 0:
                self.add(
                    "LINK",
                    task_id,
                    "MARKDOWN_LINKS",
                    root_rel,
                    "0 broken relative links or local absolute paths",
                    f"All {total_links} relative links across {len(md_files)} .md files valid",
                    "INFO",
                    "PASS",
                    f"Scanned {len(md_files)} markdown files and verified {total_links} relative links in {root_rel}.",
                    "None",
                )

    # ------------------------------------------------------------------
    # Category 3: Semantic Reference Check (backtick / table / plain-text)
    # ------------------------------------------------------------------
    def run_semantic_reference_checks(self) -> None:
        self._build_repo_index()
        scan_roots = self.config.get("markdown_scan_roots", ["docs/q1-mock-sites-evidence", "benchmark"])
        exts = self.config.get("semantic_reference_extensions", [".md", ".csv", ".json", ".py"])
        mandatory_names = set(self.config.get("semantic_reference_mandatory_files", []))
        ignore_names = set(self.config.get("semantic_reference_ignore_names", []))

        ext_group = "|".join(re.escape(e.lstrip(".")) for e in exts)
        file_ref_re = re.compile(
            rf"(?<![A-Za-z0-9_/@:-])((?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.(?:{ext_group}))(?![A-Za-z0-9_.-])"
        )

        for root_rel in scan_roots:
            root_dir = self.repo_root / root_rel
            task_id = self._infer_task_id(root_rel)
            if not root_dir.exists():
                continue

            md_files = sorted(root_dir.rglob("*.md"))
            verified_refs = 0
            unresolved_count = 0

            for md_file in md_files:
                rel_md = md_file.relative_to(self.repo_root).as_posix()
                try:
                    raw_text = md_file.read_text(encoding="utf-8")
                except Exception:
                    continue

                clean_text = self._strip_fenced_code_blocks(raw_text)
                seen_unresolved_in_file: set[str] = set()

                for line_no, line in enumerate(clean_text.splitlines(), start=1):
                    # Remove http(s) URLs so domain/path fragments aren't misread as local files
                    line_no_urls = re.sub(r"https?://\S+", " ", line)
                    # Remove markdown link targets (already checked in Category 2)
                    line_no_urls = MD_INLINE_LINK_RE.sub(" ", line_no_urls)

                    candidates: list[str] = []
                    # 1. Backtick spans
                    for bt in BACKTICK_RE.findall(line_no_urls):
                        candidates.extend(file_ref_re.findall(bt))
                    # 2. Markdown table cells & plain text
                    candidates.extend(file_ref_re.findall(line_no_urls))

                    for ref in dict.fromkeys(candidates):
                        ref_clean = ref.strip().lstrip("./")
                        base = Path(ref_clean).name
                        if not base or base in ignore_names:
                            continue
                        # Skip version/domain-like false positives (e.g., v1.4.md unlikely, e.g., foo.com)
                        if ref_clean.startswith("http") or ".." in ref_clean:
                            continue

                        # Resolve relative to md_file.parent, repo_root, or anywhere in repo basename index
                        resolved_local = (md_file.parent / ref_clean).exists()
                        resolved_repo = (self.repo_root / ref_clean).exists()
                        resolved_index = base in self._repo_basename_index

                        if resolved_local or resolved_repo or resolved_index:
                            verified_refs += 1
                            continue

                        if ref_clean in seen_unresolved_in_file:
                            continue
                        seen_unresolved_in_file.add(ref_clean)
                        unresolved_count += 1

                        is_mandatory = base in mandatory_names
                        status = "FAIL" if is_mandatory else "NEEDS_REVIEW"
                        sev = "P0" if is_mandatory else "P1"
                        self.add(
                            "SEMREF",
                            task_id,
                            "SEMANTIC_REFERENCES",
                            rel_md,
                            "Referenced filename/path exists in repository",
                            f"Unresolved reference at line {line_no}: '{ref_clean}'",
                            sev,
                            status,
                            f"{rel_md}:{line_no} references '{ref_clean}' (mandatory={is_mandatory}) which was not found in repo.",
                            f"Create '{ref_clean}', fix the filename reference, or mark it explicitly as planned/external.",
                        )

            if unresolved_count == 0:
                self.add(
                    "SEMREF",
                    task_id,
                    "SEMANTIC_REFERENCES",
                    root_rel,
                    "All backtick/table/plain-text filename references resolve",
                    f"Verified {verified_refs} references across {len(md_files)} .md files (0 unresolved)",
                    "INFO",
                    "PASS",
                    f"All semantic file references in {root_rel} resolved cleanly.",
                    "None",
                )

    # ------------------------------------------------------------------
    # Category 4: Schema & JSON/CSV Validation
    # ------------------------------------------------------------------
    def _validate_json_against_schema_basic(self, instance: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
        """Fallback lightweight validator when jsonschema package is unavailable."""
        errs: list[str] = []
        expected_type = schema.get("type")
        type_map = {
            "object": dict,
            "array": list,
            "string": str,
            "integer": int,
            "number": (int, float),
            "boolean": bool,
            "null": type(None),
        }
        if expected_type:
            types = expected_type if isinstance(expected_type, list) else [expected_type]
            matched = False
            for t in types:
                py_t = type_map.get(t)
                if t == "integer" and isinstance(instance, bool):
                    continue
                if t == "number" and isinstance(instance, bool):
                    continue
                if py_t is not None and isinstance(instance, py_t):
                    matched = True
                    break
            if not matched:
                errs.append(f"{path}: expected type {expected_type}, got {type(instance).__name__}")
                return errs

        if "const" in schema and instance != schema["const"]:
            errs.append(f"{path}: expected const {schema['const']!r}, got {instance!r}")
        if "enum" in schema and instance not in schema["enum"]:
            errs.append(f"{path}: value {instance!r} not in enum {schema['enum']}")

        if isinstance(instance, dict):
            for req in schema.get("required", []):
                if req not in instance:
                    errs.append(f"{path}: missing required key '{req}'")
            props = schema.get("properties", {})
            for k, v in instance.items():
                if k in props and isinstance(props[k], dict):
                    errs.extend(self._validate_json_against_schema_basic(v, props[k], f"{path}.{k}"))
        elif isinstance(instance, list) and "items" in schema and isinstance(schema["items"], dict):
            for idx, item in enumerate(instance):
                errs.extend(self._validate_json_against_schema_basic(item, schema["items"], f"{path}[{idx}]"))
        return errs

    def run_schema_validation_checks(self) -> None:
        # 4a. JSON syntax check across Q1, Q2, shared/api_contract.json, backend/app/data/brands.json
        json_targets: list[Path] = []
        for rel in ["docs/q1-mock-sites-evidence", "benchmark"]:
            d = self.repo_root / rel
            if d.exists():
                json_targets.extend(sorted(d.rglob("*.json")))
        for extra in ["shared/api_contract.json", "backend/app/data/brands.json"]:
            p = self.repo_root / extra
            if p.exists():
                json_targets.append(p)

        invalid_json_count = 0
        for jp in json_targets:
            rel = jp.relative_to(self.repo_root).as_posix()
            try:
                json.loads(jp.read_text(encoding="utf-8"))
            except Exception as exc:
                invalid_json_count += 1
                self.add(
                    "SCHEMA",
                    self._infer_task_id(rel),
                    "SCHEMA_VALIDATION",
                    rel,
                    "Valid UTF-8 JSON syntax",
                    f"JSON parse error: {exc}",
                    "P0",
                    "FAIL",
                    str(exc),
                    f"Fix JSON syntax error in {rel}.",
                )
        if invalid_json_count == 0:
            self.add(
                "SCHEMA",
                "GLOBAL",
                "SCHEMA_VALIDATION",
                "(all Q1/Q2/shared JSON files)",
                "All JSON files parse cleanly",
                f"All {len(json_targets)} JSON files valid",
                "INFO",
                "PASS",
                f"Validated JSON syntax across {len(json_targets)} files.",
                "None",
            )

        # 4b. CSV schema checks (required columns, primary keys, enums)
        csv_schemas = self.config.get("csv_schemas", {})
        for rel_csv, spec in csv_schemas.items():
            task_id = spec.get("task_id", self._infer_task_id(rel_csv))
            csv_path = self.repo_root / rel_csv
            if not csv_path.is_file():
                self.add(
                    "SCHEMA",
                    task_id,
                    "SCHEMA_VALIDATION",
                    rel_csv,
                    "CSV file exists for schema validation",
                    "MISSING",
                    "P0",
                    "FAIL",
                    f"CSV file not found: {rel_csv}",
                    f"Create or restore {rel_csv}.",
                )
                continue

            try:
                with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
                    reader = csv.DictReader(f)
                    cols = reader.fieldnames or []
                    rows = list(reader)
            except Exception as exc:
                self.add(
                    "SCHEMA",
                    task_id,
                    "SCHEMA_VALIDATION",
                    rel_csv,
                    "Readable UTF-8 CSV",
                    f"Parse error: {exc}",
                    "P0",
                    "FAIL",
                    str(exc),
                    f"Fix CSV formatting/encoding in {rel_csv}.",
                )
                continue

            issues: list[str] = []
            req_cols = spec.get("required_columns", [])
            missing_cols = [c for c in req_cols if c not in cols]
            if missing_cols:
                issues.append(f"missing_columns={missing_cols}")

            pk = spec.get("primary_key")
            if pk and pk in cols:
                seen_pk: set[str] = set()
                dup_pk: list[str] = []
                empty_pk = 0
                for r in rows:
                    val = (r.get(pk) or "").strip()
                    if not val:
                        empty_pk += 1
                    elif val in seen_pk:
                        dup_pk.append(val)
                    else:
                        seen_pk.add(val)
                if empty_pk:
                    issues.append(f"empty_{pk}={empty_pk}")
                if dup_pk:
                    issues.append(f"duplicate_{pk}={dup_pk[:5]}")

            for col_name, allowed_vals in spec.get("enums", {}).items():
                if col_name not in cols:
                    continue
                allowed_set = set(allowed_vals)
                bad_vals = sorted({(r.get(col_name) or "").strip() for r in rows if (r.get(col_name) or "").strip() not in allowed_set})
                if bad_vals:
                    issues.append(f"invalid_{col_name}={bad_vals[:5]}")

            if issues:
                self.add(
                    "SCHEMA",
                    task_id,
                    "SCHEMA_VALIDATION",
                    rel_csv,
                    "Required columns, unique PK, and valid enum values",
                    "; ".join(issues),
                    "P0",
                    "FAIL",
                    f"{rel_csv} ({len(rows)} rows) failed schema checks: {'; '.join(issues)}",
                    f"Repair schema/enum/PK violations in {rel_csv}.",
                )
            else:
                self.add(
                    "SCHEMA",
                    task_id,
                    "SCHEMA_VALIDATION",
                    rel_csv,
                    "Required columns, unique PK, and valid enum values",
                    f"PASS ({len(rows)} rows, {len(cols)} cols)",
                    "INFO",
                    "PASS",
                    f"Validated {rel_csv}: {len(rows)} rows, {len(cols)} cols, PK '{pk}' unique.",
                    "None",
                )

        # 4c. validate_dataset.py integration
        val_script = self.repo_root / "benchmark/validate_dataset.py"
        gt_csv = self.repo_root / "benchmark/ground_truth.csv"
        sec_csv = self.repo_root / "benchmark/secondary_phreshphish_manifest.csv"
        if not val_script.is_file() or not gt_csv.is_file():
            self.add(
                "SCHEMA",
                "Q2",
                "SCHEMA_VALIDATION",
                "benchmark/validate_dataset.py",
                "validate_dataset.py and ground_truth.csv present",
                "Missing script or manifest",
                "P0",
                "BLOCKED",
                f"validate_dataset.py exists={val_script.is_file()}, ground_truth.csv exists={gt_csv.is_file()}",
                "Ensure benchmark/validate_dataset.py and benchmark/ground_truth.csv exist.",
            )
        else:
            cmd = [sys.executable, str(val_script), "--manifest-csv", str(gt_csv)]
            if sec_csv.is_file():
                cmd.extend(["--secondary-manifest-csv", str(sec_csv)])
            env = os.environ.copy()
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            try:
                proc = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=60,
                    env=env,
                )
                if proc.returncode == 0:
                    rep = json.loads(proc.stdout)
                    psl_ok = rep.get("psl_unit_tests_passed", False)
                    psl_n = rep.get("psl_unit_test_count", 0)
                    prim_rows = rep.get("manifests", {}).get("primary", {}).get("total_rows", 0)
                    sec_rows = rep.get("manifests", {}).get("secondary", {}).get("total_rows", 0)
                    self.add(
                        "SCHEMA",
                        "Q2",
                        "SCHEMA_VALIDATION",
                        "benchmark/validate_dataset.py",
                        "PSL unit tests + primary & secondary manifests PASS",
                        f"PASS (PSL {psl_n}/{psl_n}, primary={prim_rows} rows, secondary={sec_rows} rows)",
                        "INFO",
                        "PASS",
                        f"validate_dataset.py exited 0; psl_unit_tests_passed={psl_ok}.",
                        "None",
                    )
                else:
                    # Distinguish dependency/crash (BLOCKED) vs dataset validation failure (FAIL)
                    try:
                        rep = json.loads(proc.stdout)
                        prim_errs = rep.get("manifests", {}).get("primary", {}).get("error_count", 0)
                        sec_errs = rep.get("manifests", {}).get("secondary", {}).get("error_count", 0)
                        self.add(
                            "SCHEMA",
                            "Q2",
                            "SCHEMA_VALIDATION",
                            "benchmark/validate_dataset.py",
                            "PSL unit tests + primary & secondary manifests PASS",
                            f"FAIL (primary_errors={prim_errs}, secondary_errors={sec_errs})",
                            "P0",
                            "FAIL",
                            (proc.stdout or proc.stderr)[:500],
                            "Fix manifest errors reported by benchmark/validate_dataset.py.",
                        )
                    except Exception:
                        self.add(
                            "SCHEMA",
                            "Q2",
                            "SCHEMA_VALIDATION",
                            "benchmark/validate_dataset.py",
                            "validate_dataset.py executes cleanly",
                            f"Execution error (rc={proc.returncode})",
                            "P0",
                            "BLOCKED",
                            (proc.stderr or proc.stdout)[:500],
                            "Install required dependencies (e.g. tldextract) and re-run.",
                        )
            except Exception as exc:
                self.add(
                    "SCHEMA",
                    "Q2",
                    "SCHEMA_VALIDATION",
                    "benchmark/validate_dataset.py",
                    "validate_dataset.py executes within timeout",
                    f"Exception: {exc}",
                    "P0",
                    "BLOCKED",
                    str(exc),
                    "Check Python environment and benchmark/validate_dataset.py.",
                )

        # 4d. evidence_pack.schema.json + schemas/examples/*.json
        schema_path = self.repo_root / "docs/q1-mock-sites-evidence/schemas/evidence_pack.schema.json"
        examples_dir = self.repo_root / "docs/q1-mock-sites-evidence/schemas/examples"
        if not schema_path.is_file():
            self.add(
                "SCHEMA",
                "Q1",
                "SCHEMA_VALIDATION",
                "docs/q1-mock-sites-evidence/schemas/evidence_pack.schema.json",
                "evidence_pack.schema.json exists and is valid JSON Schema",
                "MISSING",
                "P0",
                "FAIL",
                "Schema file not found.",
                "Create docs/q1-mock-sites-evidence/schemas/evidence_pack.schema.json.",
            )
            return

        try:
            schema_obj = json.loads(schema_path.read_text(encoding="utf-8"))
            if HAS_JSONSCHEMA:
                jsonschema.Draft202012Validator.check_schema(schema_obj)
            self.add(
                "SCHEMA",
                "Q1",
                "SCHEMA_VALIDATION",
                "docs/q1-mock-sites-evidence/schemas/evidence_pack.schema.json",
                "Valid JSON Schema Draft 2020-12",
                "PASS" + (" (jsonschema verified)" if HAS_JSONSCHEMA else " (structural verified)"),
                "INFO",
                "PASS",
                f"title={schema_obj.get('title', 'N/A')}, required_sections={len(schema_obj.get('required', []))}",
                "None",
            )
        except Exception as exc:
            self.add(
                "SCHEMA",
                "Q1",
                "SCHEMA_VALIDATION",
                "docs/q1-mock-sites-evidence/schemas/evidence_pack.schema.json",
                "Valid JSON Schema Draft 2020-12",
                f"Invalid schema: {exc}",
                "P0",
                "FAIL",
                str(exc),
                "Fix JSON Schema syntax in evidence_pack.schema.json.",
            )
            return

        if examples_dir.is_dir():
            example_files = sorted(examples_dir.glob("*.json"))
            if not example_files:
                self.add(
                    "SCHEMA",
                    "Q1",
                    "SCHEMA_VALIDATION",
                    "docs/q1-mock-sites-evidence/schemas/examples",
                    "At least 1 JSON example file",
                    "0 example files",
                    "P1",
                    "FAIL",
                    "schemas/examples directory contains no .json files.",
                    "Add schema-valid example JSON files under schemas/examples/.",
                )
            for ex_file in example_files:
                rel_ex = ex_file.relative_to(self.repo_root).as_posix()
                try:
                    ex_obj = json.loads(ex_file.read_text(encoding="utf-8"))
                    if HAS_JSONSCHEMA:
                        validator = jsonschema.Draft202012Validator(schema_obj)
                        errs = [f"{'.'.join(str(p) for p in e.absolute_path) or '$'}: {e.message}" for e in validator.iter_errors(ex_obj)]
                    else:
                        errs = self._validate_json_against_schema_basic(ex_obj, schema_obj)

                    if errs:
                        self.add(
                            "SCHEMA",
                            "Q1",
                            "SCHEMA_VALIDATION",
                            rel_ex,
                            "Example JSON conforms to evidence_pack.schema.json",
                            f"{len(errs)} schema error(s)",
                            "P1",
                            "FAIL",
                            "; ".join(errs[:5]),
                            f"Update {rel_ex} or evidence_pack.schema.json so the example validates cleanly.",
                        )
                    else:
                        self.add(
                            "SCHEMA",
                            "Q1",
                            "SCHEMA_VALIDATION",
                            rel_ex,
                            "Example JSON conforms to evidence_pack.schema.json",
                            "PASS",
                            "INFO",
                            "PASS",
                            f"{rel_ex} validated cleanly against evidence_pack.schema.json.",
                            "None",
                        )
                except Exception as exc:
                    self.add(
                        "SCHEMA",
                        "Q1",
                        "SCHEMA_VALIDATION",
                        rel_ex,
                        "Valid JSON conforming to evidence_pack.schema.json",
                        f"Error: {exc}",
                        "P0",
                        "FAIL",
                        str(exc),
                        f"Fix JSON error in {rel_ex}.",
                    )

    # ------------------------------------------------------------------
    # Category 5: Cross-File Consistency
    # ------------------------------------------------------------------
    def _load_csv_rows(self, rel_path: str) -> list[dict[str, str]] | None:
        p = self.repo_root / rel_path
        if not p.is_file():
            return None
        with open(p, "r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def _load_json(self, rel_path: str) -> Any | None:
        p = self.repo_root / rel_path
        if not p.is_file():
            return None
        return json.loads(p.read_text(encoding="utf-8"))

    def run_cross_file_consistency_checks(self) -> None:
        gt_rows = self._load_csv_rows("benchmark/ground_truth.csv")
        eval_rows = self._load_csv_rows("benchmark/evaluation_manifest.csv")
        summary = self._load_json("benchmark/dataset_summary.json")
        ss_rows = self._load_csv_rows("benchmark/screenshot_manifest.csv")
        sq_rows = self._load_csv_rows("benchmark/screenshot_quality_report.csv")
        prep_rows = self._load_csv_rows("benchmark/image_preprocessing_manifest.csv")
        art_rows = self._load_csv_rows("benchmark/artifact_manifest.csv")
        sec_rows = self._load_csv_rows("benchmark/secondary_phreshphish_manifest.csv")

        # 5a. ground_truth.csv vs evaluation_manifest.csv
        if gt_rows is not None and eval_rows is not None:
            gt_by_id = {r["sample_id"]: r for r in gt_rows}
            ev_by_id = {r["sample_id"]: r for r in eval_rows}
            shared_cols = [
                "phishing_label",
                "brand_impersonation_label",
                "ground_truth_label",
                "brand_id",
                "brand_mapping_status",
                "registered_domain",
                "domain_group",
            ]
            mismatches: list[str] = []
            if set(gt_by_id) != set(ev_by_id):
                only_gt = sorted(set(gt_by_id) - set(ev_by_id))
                only_ev = sorted(set(ev_by_id) - set(gt_by_id))
                mismatches.append(f"sample_id_diff(only_gt={only_gt[:5]}, only_ev={only_ev[:5]})")
            else:
                for sid, gr in gt_by_id.items():
                    er = ev_by_id[sid]
                    for col in shared_cols:
                        if gr.get(col) != er.get(col):
                            mismatches.append(f"{sid}.{col}: gt={gr.get(col)!r} != ev={er.get(col)!r}")
                            if len(mismatches) >= 10:
                                break
                    if len(mismatches) >= 10:
                        break
            if mismatches:
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/ground_truth.csv <-> benchmark/evaluation_manifest.csv",
                    "Identical sample_id set and shared column values",
                    f"{len(mismatches)} mismatch(es)",
                    "P0",
                    "FAIL",
                    "; ".join(mismatches[:5]),
                    "Regenerate evaluation_manifest.csv from ground_truth.csv so both files stay synchronized.",
                )
            else:
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/ground_truth.csv <-> benchmark/evaluation_manifest.csv",
                    "Identical sample_id set and shared column values",
                    f"PASS ({len(gt_rows)} rows matched across {len(shared_cols)} shared columns)",
                    "INFO",
                    "PASS",
                    "All sample_ids and shared label/domain/brand columns match exactly.",
                    "None",
                )

        # 5b. ground_truth.csv vs dataset_summary.json
        if gt_rows is not None and isinstance(summary, dict):
            diffs: list[str] = []
            if summary.get("total_samples") != len(gt_rows):
                diffs.append(f"total_samples: summary={summary.get('total_samples')} != csv={len(gt_rows)}")

            dist_checks = [
                ("phishing_label_distribution", "phishing_label"),
                ("brand_impersonation_label_distribution", "brand_impersonation_label"),
                ("ground_truth_distribution", "ground_truth_label"),
                ("label_status_distribution", "label_status"),
                ("brand_mapping_status_distribution", "brand_mapping_status"),
                ("hard_negative_type_distribution", "hard_negative_type"),
            ]
            for sum_key, csv_col in dist_checks:
                if sum_key in summary:
                    actual_dist = dict(Counter(r.get(csv_col, "") for r in gt_rows))
                    if summary[sum_key] != actual_dist:
                        diffs.append(f"{sum_key}: summary={summary[sum_key]} != csv={actual_dist}")

            tier_elig = summary.get("tier_eligibility", {})
            for field, exp_val in tier_elig.items():
                actual_val = sum(1 for r in gt_rows if r.get(field) == "true")
                if exp_val != actual_val:
                    diffs.append(f"tier_eligibility.{field}: summary={exp_val} != csv={actual_val}")

            if sec_rows is not None and isinstance(summary.get("secondary_dataset_summary"), dict):
                sec_exp = summary["secondary_dataset_summary"].get("total_samples")
                if sec_exp != len(sec_rows):
                    diffs.append(f"secondary_dataset_summary.total_samples: summary={sec_exp} != csv={len(sec_rows)}")

            if diffs:
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/ground_truth.csv <-> benchmark/dataset_summary.json",
                    "Summary counts and distributions match ground_truth.csv",
                    f"{len(diffs)} mismatch(es)",
                    "P0",
                    "FAIL",
                    "; ".join(diffs[:5]),
                    "Regenerate benchmark/dataset_summary.json from ground_truth.csv.",
                )
            else:
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/ground_truth.csv <-> benchmark/dataset_summary.json",
                    "Summary counts and distributions match ground_truth.csv",
                    f"PASS (total={len(gt_rows)}, all distributions & tier_eligibility match)",
                    "INFO",
                    "PASS",
                    "All distributions, tier_eligibility counts, and secondary total match exactly.",
                    "None",
                )

        # 5c. ground_truth.csv vs artifact_manifest.csv
        if gt_rows is not None and art_rows is not None:
            gt_ids = {r["sample_id"] for r in gt_rows}
            art_ids = {r["sample_id"] for r in art_rows}
            gt_ss_map = {r["sample_id"]: r.get("screenshot_available") for r in gt_rows}
            art_ss_map = {r["sample_id"]: r.get("screenshot_available") for r in art_rows}
            if gt_ids != art_ids or gt_ss_map != art_ss_map:
                only_gt = sorted(gt_ids - art_ids)
                only_art = sorted(art_ids - gt_ids)
                ss_diffs = [sid for sid in gt_ids & art_ids if gt_ss_map[sid] != art_ss_map[sid]]
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/ground_truth.csv <-> benchmark/artifact_manifest.csv",
                    "Exact sample_id and screenshot_available parity",
                    f"Mismatch (only_gt={len(only_gt)}, only_art={len(only_art)}, ss_diffs={len(ss_diffs)})",
                    "P0",
                    "FAIL",
                    f"only_gt={only_gt[:5]}, only_art={only_art[:5]}, ss_diffs={ss_diffs[:5]}",
                    "Sync benchmark/artifact_manifest.csv with benchmark/ground_truth.csv.",
                )
            else:
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/ground_truth.csv <-> benchmark/artifact_manifest.csv",
                    "Exact sample_id and screenshot_available parity",
                    f"PASS ({len(art_rows)} rows matched)",
                    "INFO",
                    "PASS",
                    "All 132 sample_ids and screenshot_available flags match between ground_truth and artifact_manifest.",
                    "None",
                )

        # 5d. screenshot_manifest.csv vs ground_truth.csv (screenshot_available=true)
        if gt_rows is not None and ss_rows is not None:
            gt_ss_ids = {r["sample_id"] for r in gt_rows if r.get("screenshot_available") == "true"}
            ss_ids = {r["sample_id"] for r in ss_rows}
            if gt_ss_ids != ss_ids:
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/screenshot_manifest.csv <-> benchmark/ground_truth.csv",
                    f"screenshot_manifest IDs match ground_truth screenshot_available=true ({len(gt_ss_ids)})",
                    f"Mismatch (gt_ss={len(gt_ss_ids)}, ss_manifest={len(ss_ids)})",
                    "P0",
                    "FAIL",
                    f"missing_in_ss={sorted(gt_ss_ids - ss_ids)[:5]}, extra_in_ss={sorted(ss_ids - gt_ss_ids)[:5]}",
                    "Reconcile screenshot_manifest.csv with ground_truth.csv screenshot_available rows.",
                )
            else:
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/screenshot_manifest.csv <-> benchmark/ground_truth.csv",
                    f"screenshot_manifest IDs match ground_truth screenshot_available=true ({len(gt_ss_ids)})",
                    f"PASS ({len(ss_ids)} IDs matched)",
                    "INFO",
                    "PASS",
                    f"Exact parity of {len(ss_ids)} screenshot-available sample_ids.",
                    "None",
                )

        # 5e. screenshot_manifest.csv vs screenshot_quality_report.csv
        if ss_rows is not None and sq_rows is not None:
            ss_ids = {r["sample_id"] for r in ss_rows}
            sq_ids = {r["sample_id"] for r in sq_rows}
            if ss_ids != sq_ids:
                missing_in_sq = sorted(ss_ids - sq_ids)
                extra_in_sq = sorted(sq_ids - ss_ids)
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/screenshot_manifest.csv <-> benchmark/screenshot_quality_report.csv",
                    f"Exact sample_id parity ({len(ss_ids)} rows)",
                    f"MISMATCH (screenshot_manifest={len(ss_ids)} vs screenshot_quality_report={len(sq_ids)})",
                    "P0",
                    "FAIL",
                    f"missing_in_quality_report={missing_in_sq[:10]}, extra_in_quality_report={extra_in_sq[:10]}",
                    "Regenerate or update benchmark/screenshot_quality_report.csv to cover all rows in screenshot_manifest.csv.",
                )
            else:
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/screenshot_manifest.csv <-> benchmark/screenshot_quality_report.csv",
                    f"Exact sample_id parity ({len(ss_ids)} rows)",
                    f"PASS ({len(sq_ids)} rows matched)",
                    "INFO",
                    "PASS",
                    f"All {len(ss_ids)} screenshot_manifest rows are present in screenshot_quality_report.csv.",
                    "None",
                )

        # 5f. screenshot_manifest.csv vs image_preprocessing_manifest.csv
        if ss_rows is not None and prep_rows is not None:
            ss_ids = {r["sample_id"] for r in ss_rows}
            prep_ids = {r["sample_id"] for r in prep_rows}
            if ss_ids != prep_ids:
                missing_in_prep = sorted(ss_ids - prep_ids)
                extra_in_prep = sorted(prep_ids - ss_ids)
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/screenshot_manifest.csv <-> benchmark/image_preprocessing_manifest.csv",
                    f"Exact sample_id parity ({len(ss_ids)} rows)",
                    f"MISMATCH (screenshot_manifest={len(ss_ids)} vs image_preprocessing_manifest={len(prep_ids)})",
                    "P0",
                    "FAIL",
                    f"missing_in_preprocessing={missing_in_prep[:10]}, extra_in_preprocessing={extra_in_prep[:10]}",
                    "Regenerate or update benchmark/image_preprocessing_manifest.csv to cover all rows in screenshot_manifest.csv.",
                )
            else:
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/screenshot_manifest.csv <-> benchmark/image_preprocessing_manifest.csv",
                    f"Exact sample_id parity ({len(ss_ids)} rows)",
                    f"PASS ({len(prep_ids)} rows matched)",
                    "INFO",
                    "PASS",
                    f"All {len(ss_ids)} screenshot_manifest rows are present in image_preprocessing_manifest.csv.",
                    "None",
                )

        # 5g. brands.verified.json vs backend/app/data/brands.json (+ official_domains.csv & logo_manifest.csv)
        ver_brands = self._load_json("benchmark/reference_brands/brands.verified.json")
        be_brands = self._load_json("backend/app/data/brands.json")
        if isinstance(ver_brands, dict) and isinstance(be_brands, dict):
            issues: list[str] = []
            for req_top in ("brands", "brand_keywords", "keyword_categories"):
                if req_top not in ver_brands:
                    issues.append(f"missing_top_key:{req_top}")
            ver_map = {b["id"]: b for b in ver_brands.get("brands", [])}
            be_map = {b["id"]: b for b in be_brands.get("brands", [])}
            if set(ver_map) != set(be_map):
                issues.append(f"brand_id_mismatch(only_ver={sorted(set(ver_map)-set(be_map))}, only_be={sorted(set(be_map)-set(ver_map))})")
            else:
                for bid, b_be in be_map.items():
                    b_ver = ver_map[bid]
                    missing_doms = set(b_be.get("official_domains", [])) - set(b_ver.get("official_domains", []))
                    if missing_doms:
                        issues.append(f"{bid}: dropped backend official_domains {sorted(missing_doms)}")

            exp_brand_n = self.config.get("expected_counts", {}).get("official_brands", 12)
            if len(ver_map) != exp_brand_n:
                issues.append(f"brand_count={len(ver_map)} != expected {exp_brand_n}")

            if issues:
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/reference_brands/brands.verified.json <-> backend/app/data/brands.json",
                    f"Schema-compatible with backend/app/data/brands.json ({exp_brand_n} brands, domain superset)",
                    "; ".join(issues),
                    "P0",
                    "FAIL",
                    "; ".join(issues),
                    "Align brands.verified.json schema, brand IDs, and official_domains with backend/app/data/brands.json.",
                )
            else:
                self.add(
                    "XFILE",
                    "Q2",
                    "CROSS_FILE_CONSISTENCY",
                    "benchmark/reference_brands/brands.verified.json <-> backend/app/data/brands.json",
                    f"Schema-compatible with backend/app/data/brands.json ({exp_brand_n} brands, domain superset)",
                    f"PASS ({len(ver_map)} brands matched, all backend domains preserved)",
                    "INFO",
                    "PASS",
                    "100% schema-compatible with backend/app/data/brands.json; all 12 brand IDs and starter domains preserved.",
                    "None",
                )

        # 5h. Q1 mock_ground_truth.csv vs shared/api_contract.json
        mock_gt = self._load_csv_rows("docs/q1-mock-sites-evidence/data/mock_ground_truth.csv")
        api_contract = self._load_json("shared/api_contract.json")
        if mock_gt is not None and isinstance(api_contract, dict):
            pills = api_contract.get("mock_data", {}).get("quick_sample_pills", [])
            pill_map = {p["id"]: p for p in pills}
            gt_map = {r["sample_id"]: r for r in mock_gt}
            m_issues: list[str] = []

            if set(gt_map) != set(pill_map):
                m_issues.append(f"id_mismatch(only_gt={sorted(set(gt_map)-set(pill_map))}, only_contract={sorted(set(pill_map)-set(gt_map))})")
            else:
                verdict_compat = {
                    "IMPOSTOR": {"IMPOSTOR_SUSPECTED"},
                    "BENIGN": {"BENIGN"},
                    "AMBIGUOUS": {"ABSTAIN_NEEDS_REVIEW"},
                    "NEEDS_LABEL_CONFIRMATION": {"ABSTAIN_NEEDS_REVIEW"},
                }
                for sid, gr in gt_map.items():
                    pr = pill_map[sid]
                    if gr.get("synthetic_url") != pr.get("url"):
                        m_issues.append(f"{sid}: url mismatch ({gr.get('synthetic_url')} != {pr.get('url')})")
                    gt_lbl = gr.get("ground_truth_label", "")
                    exp_v = pr.get("expected_verdict", "")
                    if exp_v not in verdict_compat.get(gt_lbl, set()):
                        m_issues.append(f"{sid}: label/verdict mismatch (gt={gt_lbl}, contract={exp_v})")
                    fix_ref = gr.get("fixture_reference", "")
                    if fix_ref and not (self.repo_root / fix_ref).is_file():
                        m_issues.append(f"{sid}: missing fixture_reference '{fix_ref}'")

            if m_issues:
                self.add(
                    "XFILE",
                    "Q1",
                    "CROSS_FILE_CONSISTENCY",
                    "docs/q1-mock-sites-evidence/data/mock_ground_truth.csv <-> shared/api_contract.json",
                    "8 mock sites match api_contract.json IDs, URLs, verdicts, and live fixtures",
                    f"{len(m_issues)} mismatch(es)",
                    "P0",
                    "FAIL",
                    "; ".join(m_issues[:5]),
                    "Synchronize mock_ground_truth.csv with shared/api_contract.json quick_sample_pills.",
                )
            else:
                self.add(
                    "XFILE",
                    "Q1",
                    "CROSS_FILE_CONSISTENCY",
                    "docs/q1-mock-sites-evidence/data/mock_ground_truth.csv <-> shared/api_contract.json",
                    "8 mock sites match api_contract.json IDs, URLs, verdicts, and live fixtures",
                    f"PASS ({len(gt_map)} mock sites verified)",
                    "INFO",
                    "PASS",
                    "All 8 mock_1..mock_8 IDs, URLs, expected verdicts, and fixture HTML files match.",
                    "None",
                )

        # 5i. evidence_fields.csv row count check
        ef_rows = self._load_csv_rows("docs/q1-mock-sites-evidence/data/evidence_fields.csv")
        exp_ef = self.config.get("expected_counts", {}).get("evidence_fields_rows", 37)
        if ef_rows is not None:
            if len(ef_rows) != exp_ef:
                self.add(
                    "XFILE",
                    "Q1",
                    "CROSS_FILE_CONSISTENCY",
                    "docs/q1-mock-sites-evidence/data/evidence_fields.csv",
                    f"Row count == {exp_ef}",
                    f"Actual row count == {len(ef_rows)}",
                    "P1",
                    "FAIL",
                    f"evidence_fields.csv has {len(ef_rows)} rows, expected {exp_ef}.",
                    "Verify evidence_fields.csv matches documented count in D02/README.",
                )
            else:
                self.add(
                    "XFILE",
                    "Q1",
                    "CROSS_FILE_CONSISTENCY",
                    "docs/q1-mock-sites-evidence/data/evidence_fields.csv",
                    f"Row count == {exp_ef}",
                    f"PASS ({len(ef_rows)} fields)",
                    "INFO",
                    "PASS",
                    f"evidence_fields.csv contains exactly {len(ef_rows)} unique fields.",
                    "None",
                )

    # ------------------------------------------------------------------
    # Category 6: Artifact Integrity (Local read-only SHA-256 spot check)
    # ------------------------------------------------------------------
    @staticmethod
    def _sha256_file(path: Path) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()

    def run_artifact_integrity_checks(self) -> None:
        if self.local_artifacts_root is None:
            self.add(
                "ARTIF",
                "Q2",
                "ARTIFACT_INTEGRITY",
                "(local-artifacts-root not provided)",
                "Optional local artifact SHA-256 verification",
                "NOT_RUN",
                "INFO",
                "NOT_RUN",
                "Skipped because --local-artifacts-root was not provided (no remote downloads or HTML execution performed).",
                "Pass --local-artifacts-root <path> to verify local non-committed screenshots and SHA-256 checksums.",
            )
            return

        if not self.local_artifacts_root.is_dir():
            self.add(
                "ARTIF",
                "Q2",
                "ARTIFACT_INTEGRITY",
                str(self.local_artifacts_root),
                "Local artifacts directory exists",
                "Directory not found",
                "P0",
                "BLOCKED",
                f"--local-artifacts-root does not exist: {self.local_artifacts_root}",
                "Provide a valid local directory containing Q2 screenshots/artifacts.",
            )
            return

        cfg = self.config.get("artifact_integrity", {})
        limit = int(cfg.get("spot_check_limit", 50))
        manifests = cfg.get("manifests", [])

        for m in manifests:
            m_rel = m["manifest_path"]
            rows = self._load_csv_rows(m_rel)
            if rows is None:
                self.add(
                    "ARTIF",
                    "Q2",
                    "ARTIFACT_INTEGRITY",
                    m_rel,
                    "Manifest exists for artifact verification",
                    "MISSING",
                    "P0",
                    "FAIL",
                    f"Manifest not found: {m_rel}",
                    f"Restore {m_rel}.",
                )
                continue

            path_col = m["path_column"]
            sha_col = m["sha256_column"]
            id_col = m["id_column"]
            avail_col = m.get("availability_column")

            checked = 0
            missing_files: list[str] = []
            sha_mismatches: list[str] = []

            for r in rows:
                if avail_col and r.get(avail_col) != "true":
                    continue
                rel_art = (r.get(path_col) or "").strip()
                exp_sha = (r.get(sha_col) or "").strip().lower()
                sid = (r.get(id_col) or "unknown").strip()
                if not rel_art:
                    continue
                if checked >= limit:
                    break
                checked += 1

                # Prevent path traversal outside local_artifacts_root
                art_path = (self.local_artifacts_root / rel_art).resolve()
                try:
                    art_path.relative_to(self.local_artifacts_root)
                except ValueError:
                    missing_files.append(f"{sid}:path_traversal({rel_art})")
                    continue

                if not art_path.is_file() or art_path.stat().st_size == 0:
                    missing_files.append(f"{sid}:{rel_art}")
                    continue

                if exp_sha:
                    actual_sha = self._sha256_file(art_path).lower()
                    if actual_sha != exp_sha:
                        sha_mismatches.append(f"{sid}:exp={exp_sha[:12]}!=act={actual_sha[:12]}")

            if missing_files or sha_mismatches:
                self.add(
                    "ARTIF",
                    "Q2",
                    "ARTIFACT_INTEGRITY",
                    m_rel,
                    f"Spot-checked artifacts exist and SHA-256 matches (limit={limit})",
                    f"FAIL (checked={checked}, missing={len(missing_files)}, sha_mismatch={len(sha_mismatches)})",
                    "P0",
                    "FAIL",
                    f"missing={missing_files[:5]}; sha_mismatches={sha_mismatches[:5]}",
                    "Re-verify local artifacts or regenerate manifest SHA-256 checksums.",
                )
            else:
                self.add(
                    "ARTIF",
                    "Q2",
                    "ARTIFACT_INTEGRITY",
                    m_rel,
                    f"Spot-checked artifacts exist and SHA-256 matches (limit={limit})",
                    f"PASS ({checked} local artifacts verified via SHA-256)",
                    "INFO",
                    "PASS",
                    f"All {checked} spot-checked files under {self.local_artifacts_root} exist and match SHA-256.",
                    "None",
                )

    # ------------------------------------------------------------------
    # Category 7: Git Scope & Safety Validation
    # ------------------------------------------------------------------
    def _run_git(self, args: list[str]) -> tuple[int, str, str]:
        proc = subprocess.run(
            ["git", "-C", str(self.repo_root), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        return proc.returncode, proc.stdout, proc.stderr

    def run_git_scope_and_safety_checks(self) -> None:
        git_cfg = self.config.get("git_scope", {})
        base_ref = git_cfg.get("base_ref", "origin/main")
        protected = git_cfg.get("protected_paths", [])
        prohibited_exts = {e.lower() for e in git_cfg.get("prohibited_extensions", [])}

        # 7a. Git diff + status (read-only!)
        try:
            rc_status, out_status, err_status = self._run_git(["status", "--porcelain", "-uall"])
            if rc_status != 0:
                self.add(
                    "GIT",
                    "GLOBAL",
                    "GIT_SCOPE_SAFETY",
                    str(self.repo_root),
                    "Read-only git status succeeds",
                    f"git status failed (rc={rc_status})",
                    "P0",
                    "BLOCKED",
                    err_status.strip()[:300],
                    "Ensure --repo-root is a valid Git repository with git installed.",
                )
                return

            rc_diff, out_diff, err_diff = self._run_git(["diff", "--name-only", f"{base_ref}...HEAD"])
            if rc_diff != 0:
                # Fallback: try main if origin/main not fetched in local test repos
                rc_diff2, out_diff2, err_diff2 = self._run_git(["diff", "--name-only", "main...HEAD"])
                if rc_diff2 == 0:
                    out_diff = out_diff2
                else:
                    self.add(
                        "GIT",
                        "GLOBAL",
                        "GIT_SCOPE_SAFETY",
                        str(self.repo_root),
                        f"git diff --name-only {base_ref}...HEAD succeeds",
                        f"git diff failed (rc={rc_diff})",
                        "P0",
                        "BLOCKED",
                        (err_diff or err_diff2).strip()[:300],
                        f"Ensure '{base_ref}' ref exists in repository.",
                    )
                    return
        except Exception as exc:
            self.add(
                "GIT",
                "GLOBAL",
                "GIT_SCOPE_SAFETY",
                str(self.repo_root),
                "Git CLI available",
                f"Exception: {exc}",
                "P0",
                "BLOCKED",
                str(exc),
                "Install git and ensure it is on PATH.",
            )
            return

        diff_files = [ln.strip().replace("\\", "/") for ln in out_diff.splitlines() if ln.strip()]
        status_files: list[str] = []
        for ln in out_status.splitlines():
            if len(ln) >= 4:
                path_part = ln[3:].strip()
                if " -> " in path_part:
                    path_part = path_part.split(" -> ", 1)[1].strip()
                status_files.append(path_part.strip('"').replace("\\", "/"))

        all_changed = sorted(set(diff_files) | set(status_files))

        # Check protected paths
        protected_hits: list[str] = []
        for fpath in all_changed:
            for p_prefix in protected:
                if p_prefix.endswith("/"):
                    if fpath.startswith(p_prefix):
                        protected_hits.append(fpath)
                        break
                else:
                    if fpath == p_prefix:
                        protected_hits.append(fpath)
                        break

        if protected_hits:
            self.add(
                "GIT",
                "GLOBAL",
                "GIT_SCOPE_SAFETY",
                "(git diff + status)",
                "0 protected paths modified",
                f"{len(protected_hits)} protected path(s) modified",
                "P0",
                "FAIL",
                f"Modified protected paths: {protected_hits[:10]}",
                "Revert all modifications outside docs/q1-mock-sites-evidence/ and benchmark/.",
            )
        else:
            self.add(
                "GIT",
                "GLOBAL",
                "GIT_SCOPE_SAFETY",
                "(git diff + status)",
                "0 protected paths modified",
                f"PASS ({len(all_changed)} changed file(s), 0 protected)",
                "INFO",
                "PASS",
                f"git diff ({len(diff_files)} files) + git status ({len(status_files)} files): 0 protected paths touched.",
                "None",
            )

        # 7b. Prohibited binary / HTML files in changed files
        prohibited_hits = [f for f in all_changed if Path(f).suffix.lower() in prohibited_exts]
        if prohibited_hits:
            self.add(
                "GIT",
                "GLOBAL",
                "GIT_SCOPE_SAFETY",
                "(git diff + status)",
                "0 prohibited binary/HTML/archive artifacts in Git scope",
                f"{len(prohibited_hits)} prohibited file(s) detected",
                "P0",
                "FAIL",
                f"Prohibited files: {prohibited_hits[:10]}",
                "Remove raw HTML, images, PDFs, archives, or compiled binaries from Git tracking.",
            )
        else:
            self.add(
                "GIT",
                "GLOBAL",
                "GIT_SCOPE_SAFETY",
                "(git diff + status)",
                "0 prohibited binary/HTML/archive artifacts in Git scope",
                "PASS (0 prohibited files)",
                "INFO",
                "PASS",
                "No binary images, raw phishing HTML, PDFs, or archives found in changed/untracked files.",
                "None",
            )

        # 7c. Raw active phishing URL check in Q2 CSVs
        phish_url_hits: list[str] = []
        for csv_rel in [
            "benchmark/ground_truth.csv",
            "benchmark/evaluation_manifest.csv",
            "benchmark/secondary_phreshphish_manifest.csv",
        ]:
            rows = self._load_csv_rows(csv_rel)
            if not rows:
                continue
            for r in rows:
                ph_lbl = (r.get("phishing_label") or "").strip().upper()
                is_synth = (r.get("is_synthetic") or "").strip().lower() == "true"
                url_ref = (r.get("url_reference") or "").strip().lower()
                if ph_lbl == "PHISHING" and not is_synth and (url_ref.startswith("http://") or url_ref.startswith("https://")):
                    phish_url_hits.append(f"{csv_rel}:{r.get('sample_id', '?')}")

        if phish_url_hits:
            self.add(
                "GIT",
                "Q2",
                "GIT_SCOPE_SAFETY",
                "benchmark/*.csv",
                "0 raw active phishing URLs committed in non-synthetic rows",
                f"{len(phish_url_hits)} raw phishing URL(s) exposed",
                "P0",
                "FAIL",
                f"Violations: {phish_url_hits[:10]}",
                "Redact or hash raw phishing URLs in public-safe benchmark manifests.",
            )
        else:
            self.add(
                "GIT",
                "Q2",
                "GIT_SCOPE_SAFETY",
                "benchmark/*.csv",
                "0 raw active phishing URLs committed in non-synthetic rows",
                "PASS (0 raw phishing URLs exposed)",
                "INFO",
                "PASS",
                "Verified ground_truth.csv, evaluation_manifest.csv, and secondary_phreshphish_manifest.csv.",
                "None",
            )

        # 7d. Secrets scan across Q1/Q2 text files
        secret_patterns = [
            (p["name"], re.compile(p["regex"]))
            for p in self.config.get("secret_patterns", [])
        ]
        scan_files: list[Path] = []
        for root_rel in self.config.get("markdown_scan_roots", ["docs/q1-mock-sites-evidence", "benchmark"]):
            d = self.repo_root / root_rel
            if d.exists():
                for p in d.rglob("*"):
                    if p.is_file() and "__pycache__" not in p.parts and p.suffix.lower() in {".md", ".csv", ".json", ".py", ".txt", ".yml", ".yaml", ".env"}:
                        scan_files.append(p)

        secret_hits: list[str] = []
        for sf in sorted(set(scan_files)):
            try:
                content = sf.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            rel_sf = sf.relative_to(self.repo_root).as_posix()
            for pname, pregex in secret_patterns:
                if pregex.search(content):
                    secret_hits.append(f"{rel_sf} ({pname})")

        if secret_hits:
            self.add(
                "GIT",
                "GLOBAL",
                "GIT_SCOPE_SAFETY",
                "(Q1/Q2 files)",
                "0 secrets/credentials detected",
                f"{len(secret_hits)} potential secret(s) detected",
                "P0",
                "FAIL",
                f"Matches: {secret_hits[:10]}",
                "Remove credentials/secrets immediately and rotate any exposed keys.",
            )
        else:
            self.add(
                "GIT",
                "GLOBAL",
                "GIT_SCOPE_SAFETY",
                "(Q1/Q2 files)",
                "0 secrets/credentials detected",
                f"PASS ({len(scan_files)} files scanned, 0 secrets)",
                "INFO",
                "PASS",
                f"Scanned {len(scan_files)} Q1/Q2 files against {len(secret_patterns)} secret patterns.",
                "None",
            )

    # ------------------------------------------------------------------
    # Orchestration & Reporting
    # ------------------------------------------------------------------
    def run_all(self) -> int:
        if not self.repo_root.is_dir():
            self.add(
                "INIT",
                "GLOBAL",
                "FILE_EXISTENCE",
                str(self.repo_root),
                "Valid repository root directory",
                "Directory not found",
                "P0",
                "BLOCKED",
                f"--repo-root does not exist: {self.repo_root}",
                "Pass a valid path to the repository root.",
            )
            return 2

        self.run_file_existence_checks()
        self.run_markdown_link_checks()
        self.run_semantic_reference_checks()
        self.run_schema_validation_checks()
        self.run_cross_file_consistency_checks()
        self.run_artifact_integrity_checks()
        self.run_git_scope_and_safety_checks()

        return self.compute_exit_code()

    def compute_exit_code(self) -> int:
        has_blocked = any(r.status == "BLOCKED" for r in self.records)
        if has_blocked:
            return 2
        has_fail = any(r.status == "FAIL" for r in self.records)
        if has_fail:
            return 1
        return 0

    def summary_stats(self) -> dict[str, Any]:
        status_counts = Counter(r.status for r in self.records)
        sev_fail_counts = Counter(r.severity for r in self.records if r.status in {"FAIL", "BLOCKED"})
        cat_status: dict[str, dict[str, int]] = {}
        for r in self.records:
            cat_status.setdefault(r.check_category, {})
            cat_status[r.check_category][r.status] = cat_status[r.check_category].get(r.status, 0) + 1

        return {
            "total_checks": len(self.records),
            "status_counts": {
                "PASS": status_counts.get("PASS", 0),
                "FAIL": status_counts.get("FAIL", 0),
                "BLOCKED": status_counts.get("BLOCKED", 0),
                "NEEDS_REVIEW": status_counts.get("NEEDS_REVIEW", 0),
                "NOT_RUN": status_counts.get("NOT_RUN", 0),
            },
            "severity_failure_counts": {
                "P0": sev_fail_counts.get("P0", 0),
                "P1": sev_fail_counts.get("P1", 0),
                "P2": sev_fail_counts.get("P2", 0),
            },
            "by_category": cat_status,
            "exit_code": self.compute_exit_code(),
        }

    def write_reports(self, output_dir: Path) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        stats = self.summary_stats()
        generated_at = datetime.now(timezone.utc).isoformat()

        # 1. Q1_Q2_AUDIT_RESULTS.json
        json_payload = {
            "tool": "BrandShield Q1/Q2 Automated Audit Tool",
            "tool_version": "1.0.0",
            "generated_at_utc": generated_at,
            "repo_root": str(self.repo_root),
            "rtm_csv": str(self.rtm_csv) if self.rtm_csv else None,
            "local_artifacts_root": str(self.local_artifacts_root) if self.local_artifacts_root else None,
            "summary": stats,
            "results": [asdict(r) for r in self.records],
        }
        (output_dir / "Q1_Q2_AUDIT_RESULTS.json").write_text(
            json.dumps(json_payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        # 2. Q1_Q2_AUDIT_RESULTS.csv
        with open(output_dir / "Q1_Q2_AUDIT_RESULTS.csv", "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=RESULT_COLUMNS)
            writer.writeheader()
            for r in self.records:
                writer.writerow(asdict(r))

        # 3. Q1_Q2_AUDIT_SUMMARY.md
        sc = stats["status_counts"]
        sf = stats["severity_failure_counts"]
        verdict = "PASS" if stats["exit_code"] == 0 else ("BLOCKED" if stats["exit_code"] == 2 else "FAIL")

        lines = [
            "# BrandShield Q1/Q2 Automated Audit Summary",
            "",
            f"- **Generated (UTC):** `{generated_at}`",
            f"- **Target Repo (Read-Only):** `{self.repo_root}`",
            f"- **Overall Verdict:** **{verdict}** (Exit Code `{stats['exit_code']}`)",
            "",
            "## Executive Counts",
            "",
            "| Metric | Count |",
            "| :--- | ---: |",
            f"| Total Checks | {stats['total_checks']} |",
            f"| PASS | {sc['PASS']} |",
            f"| FAIL | {sc['FAIL']} |",
            f"| BLOCKED | {sc['BLOCKED']} |",
            f"| NEEDS_REVIEW | {sc['NEEDS_REVIEW']} |",
            f"| NOT_RUN | {sc['NOT_RUN']} |",
            f"| P0 Failures / Blockers | {sf['P0']} |",
            f"| P1 Failures / Blockers | {sf['P1']} |",
            "",
            "## Breakdown by Category",
            "",
            "| Category | PASS | FAIL | BLOCKED | NEEDS_REVIEW | NOT_RUN |",
            "| :--- | ---: | ---: | ---: | ---: | ---: |",
        ]
        for cat, counts in stats["by_category"].items():
            lines.append(
                f"| `{cat}` | {counts.get('PASS', 0)} | {counts.get('FAIL', 0)} | "
                f"{counts.get('BLOCKED', 0)} | {counts.get('NEEDS_REVIEW', 0)} | {counts.get('NOT_RUN', 0)} |"
            )

        non_pass = [r for r in self.records if r.status in {"FAIL", "BLOCKED", "NEEDS_REVIEW"}]
        lines.extend(["", "## Findings Requiring Action (FAIL / BLOCKED / NEEDS_REVIEW)", ""])
        if not non_pass:
            lines.append("No failures, blockers, or review items detected.")
        else:
            lines.extend([
                "| Check ID | Task | Category | Severity | Status | File Path | Actual Result | Suggested Action |",
                "| :--- | :---: | :--- | :---: | :---: | :--- | :--- | :--- |",
            ])
            for r in non_pass:
                fp = r.file_path.replace("|", "\\|")
                act = r.actual_result.replace("|", "\\|")
                sug = r.suggested_action.replace("|", "\\|")
                lines.append(
                    f"| `{r.check_id}` | `{r.task_id}` | `{r.check_category}` | **{r.severity}** | **{r.status}** | `{fp}` | {act} | {sug} |"
                )

        (output_dir / "Q1_Q2_AUDIT_SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def load_config(config_path: Path | None) -> dict[str, Any]:
    default_path = Path(__file__).resolve().parent / "audit_config.json"
    chosen = config_path if config_path else default_path
    if not chosen.is_file():
        raise FileNotFoundError(f"Audit config not found: {chosen}")
    return json.loads(chosen.read_text(encoding="utf-8"))


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="BrandShield Intelligence — Reusable Automated Q1/Q2 Audit Tool (read-only)."
    )
    parser.add_argument("--repo-root", type=Path, required=True, help="Path to target Git repository root (read-only).")
    parser.add_argument("--rtm-csv", type=Path, default=None, help="Path to REQUIREMENTS_TRACEABILITY_MATRIX.csv.")
    parser.add_argument("--config", type=Path, default=None, help="Path to audit_config.json (default: alongside script).")
    parser.add_argument("--output-dir", type=Path, required=True, help="Directory to write JSON, CSV, and Markdown reports.")
    parser.add_argument("--local-artifacts-root", type=Path, default=None, help="Optional local artifacts root for SHA-256 spot checks.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        config = load_config(args.config)
    except Exception as exc:
        print(f"[ERROR] Failed to load config: {exc}", file=sys.stderr)
        return 2

    runner = AuditRunner(
        repo_root=args.repo_root,
        config=config,
        rtm_csv=args.rtm_csv,
        local_artifacts_root=args.local_artifacts_root,
    )
    exit_code = runner.run_all()
    runner.write_reports(args.output_dir)

    stats = runner.summary_stats()
    sc = stats["status_counts"]
    print(
        f"[BrandShield QA Audit] exit_code={exit_code} | total={stats['total_checks']} | "
        f"PASS={sc['PASS']} FAIL={sc['FAIL']} BLOCKED={sc['BLOCKED']} "
        f"NEEDS_REVIEW={sc['NEEDS_REVIEW']} NOT_RUN={sc['NOT_RUN']}"
    )
    return exit_code


if __name__ == "__main__":
    sys.exit(main())

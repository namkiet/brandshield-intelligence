#!/usr/bin/env python3
"""
Unit Test Suite for BrandShield Q1/Q2 Automated Audit Tool (audit_q1_q2.py).
Uses temporary isolated directories/repos so it never touches the real repository.
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from audit_q1_q2 import AuditRunner, RESULT_COLUMNS, load_config


def _init_temp_git_repo(repo: Path) -> None:
    """Create a minimal git repo with a 'main' branch and initial commit."""
    subprocess.run(["git", "init", "-b", "main", str(repo)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "qa@brandshield.local"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "QA Bot"], check=True, capture_output=True)
    (repo / "README.md").write_text("# Temp Repo\n", encoding="utf-8")
    (repo / "backend").mkdir(parents=True, exist_ok=True)
    (repo / "backend" / "main.py").write_text("print('ok')\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)
    # Create origin/main ref pointing to initial commit
    subprocess.run(["git", "-C", str(repo), "update-ref", "refs/remotes/origin/main", "HEAD"], check=True, capture_output=True)


class TestAuditQ1Q2(unittest.TestCase):
    def setUp(self) -> None:
        self.base_config = load_config(None)

    def test_markdown_link_checker_valid_broken_and_absolute(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            q1 = repo / "docs/q1-mock-sites-evidence"
            q1.mkdir(parents=True)
            (q1 / "TARGET.md").write_text("# Target\n", encoding="utf-8")
            (q1 / "README.md").write_text(
                "# Index\n"
                "- Valid: [Target](TARGET.md)\n"
                "- External: [Example](https://example.com/should-not-crawl)\n"
                "- Anchor: [Section](#sec)\n"
                "- Broken: [Missing](NO_SUCH_FILE.md)\n"
                "- AbsWin: [Win](C:\\Users\\quang\\secret.md)\n"
                "- AbsFile: [FileURI](file:///Users/quang/doc.md)\n"
                "```markdown\n"
                "[IgnoredInFence](DOES_NOT_EXIST.md)\n"
                "```\n",
                encoding="utf-8",
            )
            cfg = dict(self.base_config)
            cfg["markdown_scan_roots"] = ["docs/q1-mock-sites-evidence"]
            runner = AuditRunner(repo, cfg)
            runner.run_markdown_link_checks()

            fails = [r for r in runner.records if r.status == "FAIL"]
            self.assertEqual(len(fails), 3, f"Expected 3 link failures, got: {fails}")
            evidence_blob = "\n".join(r.evidence for r in fails)
            self.assertIn("NO_SUCH_FILE.md", evidence_blob)
            self.assertIn("C:\\Users\\quang\\secret.md", evidence_blob)
            self.assertIn("file:///Users/quang/doc.md", evidence_blob)
            self.assertNotIn("DOES_NOT_EXIST.md", evidence_blob)

    def test_semantic_reference_checker_mandatory_vs_optional(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            q1 = repo / "docs/q1-mock-sites-evidence"
            q1.mkdir(parents=True)
            (q1 / "EXISTING.md").write_text("# Exists\n", encoding="utf-8")
            (q1 / "DOC.md").write_text(
                "# Doc\n"
                "See `EXISTING.md` for details.\n"
                "| Doc | `EVIDENCE_FIELD_DATA_DICTIONARY.md` |\n"
                "Also check `some_unverified_helper.py`.\n",
                encoding="utf-8",
            )
            cfg = dict(self.base_config)
            cfg["markdown_scan_roots"] = ["docs/q1-mock-sites-evidence"]
            runner = AuditRunner(repo, cfg)
            runner.run_semantic_reference_checks()

            mandatory_fails = [r for r in runner.records if r.status == "FAIL"]
            needs_review = [r for r in runner.records if r.status == "NEEDS_REVIEW"]
            self.assertEqual(len(mandatory_fails), 1)
            self.assertIn("EVIDENCE_FIELD_DATA_DICTIONARY.md", mandatory_fails[0].actual_result)
            self.assertEqual(len(needs_review), 1)
            self.assertIn("some_unverified_helper.py", needs_review[0].actual_result)

    def test_csv_and_json_schema_validator(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            data_dir = repo / "docs/q1-mock-sites-evidence/data"
            data_dir.mkdir(parents=True)
            # Invalid JSON file
            (data_dir / "broken.json").write_text("{invalid json", encoding="utf-8")
            # CSV with duplicate PK and invalid enum
            with open(data_dir / "evidence_fields.csv", "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow([
                    "field_name", "business_meaning", "data_type", "source_component",
                    "availability", "required_optional", "missing_data_behavior", "implementation_status",
                ])
                w.writerow(["case_id", "id", "string", "svc", "AVAILABLE", "Required", "none", "IMPLEMENTED_ON_MAIN"])
                w.writerow(["case_id", "dup", "string", "svc", "BAD_ENUM", "Required", "none", "IMPLEMENTED_ON_MAIN"])

            cfg = dict(self.base_config)
            cfg["csv_schemas"] = {
                "docs/q1-mock-sites-evidence/data/evidence_fields.csv": self.base_config["csv_schemas"][
                    "docs/q1-mock-sites-evidence/data/evidence_fields.csv"
                ]
            }
            runner = AuditRunner(repo, cfg)
            runner.run_schema_validation_checks()

            json_fails = [r for r in runner.records if "broken.json" in r.file_path and r.status == "FAIL"]
            csv_fails = [r for r in runner.records if "evidence_fields.csv" in r.file_path and r.status == "FAIL"]
            self.assertEqual(len(json_fails), 1)
            self.assertEqual(len(csv_fails), 1)
            self.assertIn("duplicate_field_name", csv_fails[0].actual_result)
            self.assertIn("invalid_availability", csv_fails[0].actual_result)

    def test_cross_file_screenshot_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            bm = repo / "benchmark"
            bm.mkdir(parents=True)
            (bm / "screenshot_manifest.csv").write_text(
                "sample_id,source_id,relative_path\nMM-001,src,a.png\nMM-002,src,b.png\n",
                encoding="utf-8",
            )
            (bm / "screenshot_quality_report.csv").write_text(
                "sample_id,source_id,relative_path\nMM-001,src,a.png\n",
                encoding="utf-8",
            )
            runner = AuditRunner(repo, self.base_config)
            runner.run_cross_file_consistency_checks()
            fails = [r for r in runner.records if "screenshot_quality_report.csv" in r.file_path and r.status == "FAIL"]
            self.assertEqual(len(fails), 1)
            self.assertIn("MM-002", fails[0].evidence)

    def test_artifact_integrity_sha256_pass_and_fail(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            arts = Path(td) / "arts"
            (repo / "benchmark").mkdir(parents=True)
            (arts / "imgs").mkdir(parents=True)

            good_bytes = b"fake-png-content-123"
            good_sha = hashlib.sha256(good_bytes).hexdigest()
            (arts / "imgs/a.png").write_bytes(good_bytes)

            (repo / "benchmark/screenshot_manifest.csv").write_text(
                f"sample_id,relative_path,sha256\nMM-001,imgs/a.png,{good_sha}\n",
                encoding="utf-8",
            )
            cfg = dict(self.base_config)
            cfg["artifact_integrity"] = {
                "spot_check_limit": 10,
                "manifests": [
                    {
                        "manifest_path": "benchmark/screenshot_manifest.csv",
                        "path_column": "relative_path",
                        "sha256_column": "sha256",
                        "id_column": "sample_id",
                    }
                ],
            }

            # 1. Valid SHA-256 -> PASS
            r_ok = AuditRunner(repo, cfg, local_artifacts_root=arts)
            r_ok.run_artifact_integrity_checks()
            self.assertTrue(all(rec.status == "PASS" for rec in r_ok.records))

            # 2. Tampered file -> FAIL
            (arts / "imgs/a.png").write_bytes(b"tampered")
            r_bad = AuditRunner(repo, cfg, local_artifacts_root=arts)
            r_bad.run_artifact_integrity_checks()
            self.assertTrue(any(rec.status == "FAIL" for rec in r_bad.records))

            # 3. Missing local_artifacts_root -> BLOCKED
            r_blk = AuditRunner(repo, cfg, local_artifacts_root=Path(td) / "does_not_exist")
            r_blk.run_artifact_integrity_checks()
            self.assertTrue(any(rec.status == "BLOCKED" for rec in r_blk.records))

    def test_git_scope_protected_paths_prohibited_files_and_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _init_temp_git_repo(repo)

            # Create allowed doc change + protected path change + prohibited png + secret
            q1 = repo / "docs/q1-mock-sites-evidence"
            q1.mkdir(parents=True)
            fake_key = "AKIA" + "1234567890ABCDEF"
            (q1 / "NOTE.md").write_text(f"Leaked key: {fake_key}\n", encoding="utf-8")
            (q1 / "screenshot.png").write_bytes(b"\x89PNG")
            (repo / "backend/main.py").write_text("print('modified protected')\n", encoding="utf-8")

            runner = AuditRunner(repo, self.base_config)
            runner.run_git_scope_and_safety_checks()

            fails = [r for r in runner.records if r.status == "FAIL"]
            ev = "\n".join(r.evidence for r in fails)
            self.assertIn("backend/main.py", ev)
            self.assertIn("screenshot.png", ev)
            self.assertIn("AWS Access Key ID", ev)

    def test_exit_codes_and_report_schema(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            out = Path(td) / "out"
            repo.mkdir()

            # Exit code 0: only PASS & NOT_RUN
            r0 = AuditRunner(repo, self.base_config)
            r0.add("T", "Q1", "FILE_EXISTENCE", "a.md", "exists", "exists", "INFO", "PASS", "ok", "None")
            r0.add("T", "Q2", "ARTIFACT_INTEGRITY", "(none)", "opt", "NOT_RUN", "INFO", "NOT_RUN", "skip", "None")
            self.assertEqual(r0.compute_exit_code(), 0)

            # Exit code 1: FAIL present, 0 BLOCKED
            r1 = AuditRunner(repo, self.base_config)
            r1.add("T", "Q1", "FILE_EXISTENCE", "b.md", "exists", "MISSING", "P0", "FAIL", "missing", "create")
            self.assertEqual(r1.compute_exit_code(), 1)
            r1.write_reports(out)

            # Verify exact 10 CSV columns and JSON/MD existence
            self.assertTrue((out / "Q1_Q2_AUDIT_RESULTS.json").is_file())
            self.assertTrue((out / "Q1_Q2_AUDIT_RESULTS.csv").is_file())
            self.assertTrue((out / "Q1_Q2_AUDIT_SUMMARY.md").is_file())
            with open(out / "Q1_Q2_AUDIT_RESULTS.csv", encoding="utf-8", newline="") as f:
                reader = csv.reader(f)
                header = next(reader)
            self.assertEqual(header, RESULT_COLUMNS)

            # Exit code 2: BLOCKED overrides FAIL
            r2 = AuditRunner(repo, self.base_config)
            r2.add("T", "Q1", "FILE_EXISTENCE", "b.md", "exists", "MISSING", "P0", "FAIL", "missing", "create")
            r2.add("T", "GLOBAL", "GIT_SCOPE_SAFETY", "repo", "git", "blocked", "P0", "BLOCKED", "no git", "install git")
            self.assertEqual(r2.compute_exit_code(), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)

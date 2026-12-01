# BrandShield Q1/Q2 Automated Audit Tool

Independent QA & Reproducibility CLI tool for verifying **Task Q1** (`docs/q1-mock-sites-evidence/`) and **Task Q2** (`benchmark/`) deliverables in **strictly read-only mode** against the target repository.

Designed for **Quang** (Q1/Q2 owner), **Nam** (Backend/AI), and **Kiệt** (Frontend/Mock Sites) to run before opening or merging any Q1/Q2 PR.

---

## Features (7 Audit Categories)

1. **File Existence (`FILE_EXISTENCE`)**: Verifies every deliverable in `REQUIREMENTS_TRACEABILITY_MATRIX.csv` exists, is non-empty, and uses a valid relative path.
2. **Markdown Hyperlinks (`MARKDOWN_LINKS`)**: Scans all `.md` files in `docs/q1-mock-sites-evidence/` and `benchmark/` for broken relative links and machine-specific absolute paths (`C:\...`, `/Users/...`, `file://`). Ignores external `http(s)://` URLs without crawling.
3. **Semantic References (`SEMANTIC_REFERENCES`)**: Detects backtick, table, and plain-text filename references (`*.md`, `*.csv`, `*.json`, `*.py`, etc.). Unresolved mandatory files fail (`FAIL`, `P0`); other unverified references are flagged `NEEDS_REVIEW` (`P1`).
4. **Schema & JSON/CSV Validation (`SCHEMA_VALIDATION`)**:
   - Validates JSON syntax across all Q1/Q2/shared JSON files.
   - Validates CSV required columns, unique primary keys, and allowed enum values.
   - Integrates `benchmark/validate_dataset.py` (PSL unit tests + primary & secondary manifests) with `PYTHONDONTWRITEBYTECODE=1`.
   - Validates `evidence_pack.schema.json` (Draft 2020-12) and all `schemas/examples/*.json`.
5. **Cross-File Consistency (`CROSS_FILE_CONSISTENCY`)**:
   - `ground_truth.csv` ↔ `evaluation_manifest.csv` ↔ `dataset_summary.json` ↔ `artifact_manifest.csv`
   - `screenshot_manifest.csv` ↔ `ground_truth.csv` ↔ `screenshot_quality_report.csv` ↔ `image_preprocessing_manifest.csv`
   - `benchmark/reference_brands/brands.verified.json` ↔ `backend/app/data/brands.json`
   - `docs/q1-mock-sites-evidence/data/mock_ground_truth.csv` ↔ `shared/api_contract.json`
   - `docs/q1-mock-sites-evidence/data/evidence_fields.csv` row count (37 fields)
6. **Artifact Integrity (`ARTIFACT_INTEGRITY`)**: When `--local-artifacts-root` is provided, spot-checks local non-committed artifacts & SHA-256 checksums without downloading or executing any phishing HTML.
7. **Git Scope & Safety (`GIT_SCOPE_SAFETY`)**:
   - Runs read-only `git diff --name-only origin/main...HEAD` and `git status --porcelain`.
   - Enforces **0 protected paths modified** (`backend/`, `frontend/`, `mock-sites/`, `shared/`, `.github/`, `README.md`, `.gitignore`).
   - Enforces **0 prohibited binary/HTML/archive files** in Git diff/status.
   - Enforces **0 raw active phishing URLs** in non-synthetic Q2 CSV rows.
   - Scans Q1/Q2 files for leaked secrets/API keys.

---

## Quick Start

### 1. Run the Audit Tool (Read-Only)

```powershell
python audit_q1_q2.py `
  --repo-root "path/to/BrandShield" `
  --rtm-csv "path/to/REQUIREMENTS_TRACEABILITY_MATRIX.csv" `
  --config "audit_config.json" `
  --output-dir "path/to/audit_output"
```

Optional local artifact SHA-256 spot check (for Quang / Nam with local Q2 screenshots):

```powershell
python audit_q1_q2.py `
  --repo-root "path/to/BrandShield" `
  --rtm-csv "path/to/REQUIREMENTS_TRACEABILITY_MATRIX.csv" `
  --output-dir "path/to/audit_output" `
  --local-artifacts-root "path/to/local_q2_artifacts"
```

### 2. Run the Unit Test Suite

```powershell
python -m unittest discover -s . -p "test_*.py" -v
```

---

## Outputs

All outputs are written **only** to `--output-dir`:

| File | Purpose |
| :--- | :--- |
| `Q1_Q2_AUDIT_RESULTS.json` | Full structured audit report with summary counts and per-check records |
| `Q1_Q2_AUDIT_RESULTS.csv` | Flat 10-column table (`check_id, task_id, check_category, file_path, expected_result, actual_result, severity, status, evidence, suggested_action`) |
| `Q1_Q2_AUDIT_SUMMARY.md` | Executive Markdown summary for PR reviews and handoff |

---

## Exit Codes

| Exit Code | Meaning |
| :---: | :--- |
| `0` | All mandatory checks pass, `0` validation failures, `0` critical blockers |
| `1` | One or more validation failures (`FAIL`) detected |
| `2` | One or more critical checks blocked (`BLOCKED`) — e.g., missing repo, git unavailable, or missing runtime dependency |

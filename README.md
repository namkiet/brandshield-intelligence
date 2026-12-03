<div align="center">

# BrandShield AI

**Multimodal Brand Impersonation & Fintech Phishing Triage Platform**

[![MoMo TechDay 2026](https://img.shields.io/badge/MoMo_TechDay-2026-A50064?style=for-the-badge)](docs/BRANDSHIELD_POSITIONING.md)
[![Next.js 15](https://img.shields.io/badge/Next.js-15-000000?style=for-the-badge&logo=next.js)](frontend/package.json)
[![FastAPI](https://img.shields.io/badge/FastAPI-Python_3.10+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](backend/requirements.txt)
[![SigLIP 2](https://img.shields.io/badge/Vision-SigLIP_2-4285F4?style=for-the-badge)](backend/app/data/reference_brands/README.md)
[![LightGBM](https://img.shields.io/badge/Tabular-LightGBM-2E7D32?style=for-the-badge)](backend/app/data/tier3_lgbm.joblib)

**[Live Web App](https://brandshield-intelligence.vercel.app)** · **[Live API Docs](https://namkiett-brandshield-backend.hf.space/api/docs)** · **[8 Safe Mock Sites](https://namkiet.github.io/brandshield-intelligence/)** · **[Positioning](docs/BRANDSHIELD_POSITIONING.md)**

</div>

---

**BrandShield AI** protects Vietnamese fintech, e-wallet, and banking brands from **zero-day brand impersonation**, **lookalike domains**, and **credential/QR phishing pages**. Instead of relying on static blacklists, an isolated Playwright browser renders the target page, verifies identity across **4 evidence tiers** (DNS/TLS & Lexical → SigLIP 2 Visual Logo Matching → Calibrated LightGBM DOM Intent → Grounded LLM Analyst Summary), and routes every verdict through a **conformal 3-way decision gate** (`IMPOSTOR_SUSPECTED`, `ABSTAIN_NEEDS_REVIEW`, `BENIGN`) so low-confidence edge cases never trigger false takedowns.

> **Safety & Privacy Guardrails:** Only public HTTP/HTTPS URLs or opt-in safe simulation sites are scanned, with strict SSRF IP-literal/private-network blocking (`allow_private=false` by default) and IP pinning against DNS rebinding. Zero PII or form credentials are collected; scan cache TTL is `15 minutes` (`expires_at`), stored cases/artifacts expire after `BRANDSHIELD_RETENTION_DAYS=7`, and optional `BRANDSHIELD_API_KEY` protects `/api/v1/cases`, `/review`, and `/artifacts/*`.

---

## Key Highlights

### 3 Operational Views
| View | Purpose | Key Output |
| :--- | :--- | :--- |
| **1. Quick Check** | Single-URL live inspection | 4-Tier forensic evidence, bounding-box screenshot overlay, QR decode, grounded VN analyst summary, and **PDF Evidence Pack** |
| **2. SecOps Queue** | Triage queue & human-in-the-loop review | Filterable verdicts, brand heatmap, **Confirm Impostor / Mark Benign / Follow Up** actions, and CSV export |
| **3. Benchmark Lab** | Transparent offline evaluation | Live 2-slice evaluation comparing `BrandShield Multimodal` vs `Lexical Baseline` across Threat Coverage, Auto-Impostor Precision/Recall, False Takedown Risk, Abstain Rate, and Latency |

### Benchmark Performance (`131` Samples — Live Replay, `is_mock_preview: false`)
Evaluated on [`benchmark/benchmark_results.json`](benchmark/benchmark_results.json) using 5-fold domain-grouped cross-validation (`130` domain groups, `dup:DUP-001` leakage guard):

**1. Model Comparison (`131` Samples Overall)**
| Model | Samples | Threat Coverage | False Takedown Risk | Abstain Rate | Median Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **BrandShield Multimodal (4-Tier + Conformal Gate)** | `131` | **`94.6%`** | **`0.0%`** | `34.4%` | `609.1 ms` |
| *Lexical Baseline (Tier 1 only)* | `131` | `0.0%` | `0.0%` | `0.0%` | `1.9 ms` |

**2. 2-Slice Breakdown (`BrandShield Multimodal`)**
| Evaluation Slice | Samples | Threat Coverage | False Takedown Risk | Abstain Rate | Median Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Cross-Domain Public Split** (`LNU-Phish` + public benign) | `99` | **`93.8%`** | **`0.0%`** | `40.4%` | `594.4 ms` |
| **VN Fintech Hard-Negative Stress Test** | `32` | **`100.0%`** | **`0.0%`** | `15.6%` | `807.4 ms` |

> **Metric Definitions & Transparency Note (Why strict `Recall = 0.0%` and `Precision = N/A` offline):**
> - **`Threat Coverage` (`threat_coverage_recall`):** Counts threats caught by **`IMPOSTOR_SUSPECTED + ABSTAIN_NEEDS_REVIEW`** (`35/37 = 94.6%` overall: `30/32 = 93.8%` public + `5/5 = 100.0%` VN) — ensuring threats are not silently passed as `BENIGN`.
> - **Not ranked Top-K Precision@K:** The JSON field `precision_at_k` in `benchmark_results.json` is kept for API contract compatibility, but **`benchmark/evaluate.py` computes standard overall Precision `TP / (TP + FP)` across all auto-flagged `IMPOSTOR_SUSPECTED` predictions** (not top-K ranking).
> - **Why `Precision = N/A` (`null`) and strict `Recall = 0.0%` on offline replay:** In the `131`-sample offline replay, `0/37` threats are auto-convicted (`TP = 0, FP = 0` → `0 / 0 = N/A`, strict `Recall = 0 / 37 = 0.0%`) because: (1) all `32` `LNU-Phish` threats target international brands *outside* the 12 VN fintech brands, so open-set safety policy routes `30/32` to `ABSTAIN_NEEDS_REVIEW` rather than auto-convicting an unknown brand; and (2) the `5` VN mock impostors are hosted on `namkiet.github.io` (valid domain) and offline HTML replay does not extract live browser DOM `<img>` crops (in live Playwright scans, `Case 1` matches the MoMo logo at `0.715` and outputs `IMPOSTOR_SUSPECTED`).
> - **Why `Lexical Baseline` is `0.0%` / `N/A`:** Tier 1 alone only flags Vietnamese fintech domain typosquatting/keywords (`score >= 60`), which neither international `LNU-Phish` domains nor `namkiet.github.io` trigger.

---

## Architecture & Technology Stack

```mermaid
flowchart LR
    U["SecOps Analyst<br/>(Next.js 15)"] -->|"POST /api/scan"| API["FastAPI + SSRF Guard<br/>(HF Spaces)"]
    API --> SB["Playwright Chromium<br/>1280x720 + DOM + QR"]
    SB --> T1["Tier 1: Lexical<br/>DNS/TLS Allowlist"]
    SB --> T2["Tier 2: SigLIP 2<br/>Visual Logo Match"]
    SB --> T3["Tier 3: LightGBM<br/>Calibrated DOM Intent"]
    T1 & T2 & T3 --> GATE["Conformal 3-Way Gate<br/>(Impostor / Abstain / Benign)"]
    GATE -->|"FACTS only"| LLM["Tier 4: Gemini / Groq<br/>Grounded VN Summary"]
    GATE & LLM --> DB["Supabase<br/>PostgreSQL + Storage"]
    DB -->|"PDF Pack & Triage"| U
```

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | `Next.js 15` (App Router), `React 19`, `TypeScript 5.7`, `Tailwind CSS`, `shadcn/ui` (`Radix UI`), `Recharts`, `pdfmake` (with Vietnamese `TTF` fonts) |
| **Backend & Sandbox** | `FastAPI`, `Uvicorn`, `Gradio` (HF Spaces wrapper), `Playwright` (headless Chromium `1280x720`), `zxing-cpp` (QR decoder), `cryptography` (X.509/TLS), `slowapi` |
| **AI & Calibration** | `Google SigLIP 2` (`google/siglip2-base-patch16-224` on CPU), `LightGBM` + `Scikit-learn` `CalibratedClassifierCV`, `Google Gemini` (`gemini-flash-latest`), `Groq` (`llama-3.3-70b-versatile`) |
| **Storage & Hosting** | `Vercel` (Frontend), `Hugging Face Spaces` (`2 vCPU`, `16GB RAM` Docker/Gradio), `Supabase` (PostgreSQL + `scan-screenshots` Private bucket with signed URLs) |

---

## Quick Start (How to Run & Test)

**Prerequisites:** Python `>= 3.10`, Node.js `>= 20` (`npm >= 10`), and Playwright Chromium (`playwright install chromium`).

```powershell
# 1. Start Backend (http://127.0.0.1:7860/api/docs)
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt && playwright install chromium
$env:PYTHONPATH="."; uvicorn app.main:app --host 0.0.0.0 --port 7860

# 2. Start Frontend (http://localhost:3000)
cd frontend
npm install && npm run dev

# 3. Verify Test Suites
cd frontend; npm test && npm run typecheck
cd backend; $env:PYTHONPATH="."; pytest tests -q
```

<details>
<summary><strong>Full Runbook: Mock vs Live Mode, 8 Safe Mock Sites, Docker & Benchmark Commands</strong></summary>

### 1. Backend Setup (`backend/`)
- Install & run:
  ```powershell
  cd backend
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1   # Linux/macOS: source .venv/bin/activate
  pip install -r requirements-dev.txt
  playwright install chromium
  ```
- Copy `backend/.env.example` to `backend/.env` if needed (`GEMINI_API_KEY`, `GROQ_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_BUCKET`). Without cloud keys, the API runs in local memory mode with deterministic Vietnamese template summaries.
- Entrypoints:
  - Local API dev: `uvicorn app.main:app --host 0.0.0.0 --port 7860` (`http://127.0.0.1:7860/api/docs`)
  - HF Spaces / Gradio entrypoint: `python app.py`
  - Docker (from repository root):
    ```bash
    docker build -f backend/Dockerfile -t brandshield-backend .
    docker run --rm -p 7860:7860 -e BRANDSHIELD_TRUST_PROXY=true brandshield-backend
    ```

### 2. Frontend Setup (`frontend/`)
- Configure `frontend/.env.local` (see `frontend/.env.example`):
  - **Mock-First Mode (no Backend required):**
    ```env
    NEXT_PUBLIC_USE_MOCK=true
    ```
  - **Live API Mode (connected to local Backend or HF Space):**
    ```env
    NEXT_PUBLIC_USE_MOCK=false
    NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:7860
    ```
- Build & run:
  ```bash
  cd frontend
  npm install
  npm run dev     # http://localhost:3000
  npm run build && npm run start
  ```

### 3. Local 8 Safe Simulation Sites (`mock-sites/`)
```bash
python -m http.server 8080 --directory mock-sites
```
> Only enable `BRANDSHIELD_ALLOW_PRIVATE=true` when scanning `127.0.0.1` / `localhost` in local tests; keep `false` in production.

### 4. Tests & Benchmark Verification
```powershell
# Frontend contract, URL safety & helper tests (38 tests) + TypeScript check
cd frontend
npm test
npm run typecheck

# Backend unit, SSRF, Tier 1-3 & API contract tests (115 tests)
cd backend
$env:PYTHONPATH="."; pytest tests -q
python scripts/selfcheck_ssrf.py

# Validate mock-sites & benchmark dataset integrity (from repo root)
python -m unittest mock-sites/test_mock_sites.py
python benchmark/validate_dataset.py --manifest-csv benchmark/ground_truth.csv --secondary-manifest-csv benchmark/secondary_phreshphish_manifest.csv
python benchmark/evaluate.py --help

# Optional: Seed 8 mock cases into a running local Backend
node frontend/scripts/seed-demo-queue.mjs --api-url http://127.0.0.1:7860
```

</details>

---

## Contest Compliance (MoMo Tech Contest 2026 — Điều 12 & Điều 28)

This repository includes full declarations required by the competition rules and submission checklist (`cách chạy`, `công nghệ`, `tài sản có sẵn`, `thư viện mã nguồn mở`, `công cụ AI đã dùng`):

> **Data Compliance Declaration ([`benchmark/DATA_COMPLIANCE.md`](benchmark/DATA_COMPLIANCE.md)):** This repository and benchmark contain **`0`** real customer records, **`0`** internal MoMo transaction data, **`0`** PII, **`0`** secrets/tokens, and **`0`** live phishing URLs in public Git history.

<details>
<summary><strong>1. Pre-existing Assets (Điều 28.1) — Models, Reference Logos, Datasets & Mock Fixtures</strong></summary>

| Asset Group | Location / Identifier | Source & License | Usage Scope & Compliance Notes |
| :--- | :--- | :--- | :--- |
| **Pretrained Vision Model** | `google/siglip2-base-patch16-224` (via Hugging Face Hub) | Google (`SigLIP 2`) | Pretrained vision-language model used on CPU for Tier 2 visual logo matching. |
| **Trained Tier 3 Classifier** | [`backend/app/data/tier3_lgbm.joblib`](backend/app/data/tier3_lgbm.joblib) | Trained via `backend/scripts/train_tier3_lgbm.py` | Calibrated LightGBM classifier on DOM intention features, trained on `LNU-Phish` combined with 180 synthetic Vietnamese fintech/phishing scenarios. |
| **12 Runtime Reference Logos (12 VN Brands) + 15 Optional Variants** | `backend/app/data/reference_brands/*.png` (`12` base wordmarks/icons `512–960px`, loaded by default + `11` App Store icons, `4` MoMo product variants, opt-in) | Apple App Store (VN) & Wikimedia Commons ([source list](backend/app/data/reference_brands/README.md)) | Tier 2 (`SigLIP 2`) reference logos; runtime default is the 12 base logos. Corporate trademarks remain property of their respective holders (`RIGHTS_UNVERIFIED`); `BRANDSHIELD_REFERENCE_INCLUDE_VARIANTS=true` enables the optional variants. |
| **Verified Brand Metadata & Kit** | `backend/app/data/brands.json`, `benchmark/reference_brands/` (`brands.verified.json`, `official_domains.csv`, `brand_mapping.csv`, `brand_sources.csv`, `logo_manifest.csv`) | Official corporate websites & Wikimedia Commons ([`benchmark/reference_brands/README.md`](benchmark/reference_brands/README.md)) | 26 DNS/TLS-verified official domains & 42 alias mappings; high-resolution `>= 512px` logos are `redistribution_allowed = false`. Deploy them from a private runtime directory and do not redistribute them in public bundles. |
| **LNU-Phish Full-Snippet** | Referenced by `benchmark/ground_truth.csv` (`99` samples: `59` benign, `40` phishing) | Public academic dataset (`CC-BY-NC-ND-4.0`) | Stored **locally only**; raw phishing HTML, live URLs, and derived images are excluded from public Git to comply with NonCommercial-NoDerivatives terms. |
| **DS-02-PHRESHPHISH** | Referenced by `benchmark/secondary_phreshphish_manifest.csv` (`90` secondary samples) | Public dataset (`CC-BY-4.0`) | Only `sha256` record IDs are stored in Git; no live phishing HTML/URLs committed. |
| **VN Legitimate Captures** | Referenced by `benchmark/ground_truth.csv` (`24` Vietnamese domains) | Passive captures of public Vietnamese pages | Only manifests and metadata are committed to Git; raw captures stay local. |
| **Benchmark Fixtures & Results** | `benchmark/mock_fixtures/MOCK-001_*.png` .. `MOCK-008_*.png`, `benchmark/benchmark_results.json` | Generated from the 8 safe simulation sites & Offline Replay evaluation | Powers Benchmark Lab metrics & validation ([`benchmark/DATA_COMPLIANCE.md`](benchmark/DATA_COMPLIANCE.md)). |
| **Frontend Mock Assets & Fonts** | `frontend/public/mock-assets/` (`brands/momo_official.png`, `screenshots/case_*.png`), `frontend/public/fonts/` (`bs-regular.ttf`, `bs-bold.ttf`), `IBM Plex Sans` / `IBM Plex Mono` | Internal UI mockups + Google Fonts / embedded TTF fonts for `pdfmake` | Supports Mock-First mode and Vietnamese diacritics in exported PDF Evidence Packs. |
| **8 Safe Simulation Sites** | `mock-sites/case-1-*` .. `case-8-*` | Built for the contest | Displays simulation banner, `<meta name="robots" content="noindex, nofollow" />`, and locks all forms with `event.preventDefault()`. |

</details>

<details>
<summary><strong>2. Open-Source Libraries & Licenses (Điều 28.2) — Frontend, Backend & Benchmark</strong></summary>

### Frontend ([`frontend/package.json`](frontend/package.json))
| Library | Declared Version | License | Purpose |
| :--- | :--- | :--- | :--- |
| `next` | `^15.2.0` | `MIT` | React App Router framework & SSR/CSR |
| `react`, `react-dom` | `^19.0.0` | `MIT` | UI rendering library |
| `typescript` | `^5.7.3` | `Apache-2.0` | Static type checking |
| `tailwindcss`, `postcss`, `autoprefixer` | `^3.4.17` / `^8.5.0` / `^10.4.20` | `MIT` | Utility-first CSS styling |
| `@radix-ui/react-slot`, `@radix-ui/react-tabs` | `^1.5.0` / `^1.2.1` | `MIT` | Accessible UI primitives (backing `shadcn/ui`) |
| `class-variance-authority`, `clsx`, `tailwind-merge` | `^0.7.1` / `^2.1.1` / `^3.7.1` | `Apache-2.0` / `MIT` | Component variant and class name utilities |
| `lucide-react` | `^1.82.0` | `ISC` | Vector icon set |
| `recharts` | `^3.11.1` | `MIT` | Charts for SecOps Queue & Benchmark Lab |
| `pdfmake` (+ `@types/pdfmake`) | `^0.3.15` (`^0.3.5`) | `MIT` | Client-side PDF Evidence Pack generator |

### Backend & AI ([`backend/requirements.txt`](backend/requirements.txt), [`backend/requirements-dev.txt`](backend/requirements-dev.txt), [`backend/packages.txt`](backend/packages.txt))
| Library | Declared Version | License | Purpose |
| :--- | :--- | :--- | :--- |
| `fastapi`, `uvicorn[standard]` | `>=0.115,<1.0` / `>=0.30,<1.0` | `MIT` / `BSD-3-Clause` | Async REST API server |
| `gradio` | `>=4.44,<6.0` | `Apache-2.0` | FastAPI mount wrapper for Hugging Face Spaces Gradio SDK |
| `playwright` | `>=1.48,<2.0` | `Apache-2.0` | Isolated Chromium browser sandbox for screenshots & DOM extraction |
| `torch`, `transformers` | `>=2.4,<3.0` / `>=4.49,<6.0` | `BSD/Apache-2.0` / `Apache-2.0` | CPU inference runtime for Google SigLIP 2 |
| `numpy`, `pillow` | `>=1.26,<3.0` / `>=10.0,<14.0` | `BSD-3-Clause` / `MIT-CMU` | Embedding vector math & image preprocessing/cropping |
| `lightgbm`, `scikit-learn`, `joblib` | `>=4.5,<5.0` / `==1.9.0` / `>=1.3,<2.0` | `MIT` / `BSD-3-Clause` | Tier 3 DOM intention classification & probability calibration |
| `rapidfuzz`, `idna` | `>=3.9,<4.0` / `>=3.7,<4.0` | `MIT` / `BSD-3-Clause` | Levenshtein domain similarity & IDN punycode normalization |
| `cryptography` | `>=43,<47` | `Apache-2.0 OR BSD-3-Clause` | X.509 / TLS certificate verification (`tls_probe.py`) |
| `zxing-cpp` | `>=2.2,<3.0` | `Apache-2.0` | QR code decoding from captured screenshots (`qr_decoder.py`) |
| `httpx`, `python-dotenv`, `slowapi` | `>=0.27,<1.0` / `>=1.0,<2.0` / `>=0.1.9,<1.0` | `BSD-3-Clause` / `MIT` | Async HTTP client (Supabase/LLM), `.env` loading, and rate limiting |
| `pytest`, `pytest-asyncio` | `>=8.0` / `>=0.24` | `MIT` / `Apache-2.0` | Backend unit & API contract testing |
| Linux system packages (`backend/packages.txt`) | `libnss3`, `libgbm1`, `libpango-1.0-0`, `fonts-liberation`, ... | Debian / Open-Source | Headless Chromium shared libraries on Debian / HF Spaces |

### Benchmark Dataset Scripts (`benchmark/`)
- `pandas`, `tldextract` *(used offline in [`benchmark/prepare_dataset.py`](benchmark/prepare_dataset.py) and [`benchmark/validate_dataset.py`](benchmark/validate_dataset.py) for Public Suffix List extraction)*.

</details>

### 3. AI Tools Used (Điều 28.4)
- **Runtime Models & APIs:**
  - **Google SigLIP 2 (`google/siglip2-base-patch16-224`):** Local CPU vision-language encoder for Tier 2 brand logo matching.
  - **LightGBM + `CalibratedClassifierCV` (`lightgbm-calibrated-v1`):** Tabular DOM intention classifier & probability calibration.
  - **Google Gemini API (`gemini-flash-latest`):** Generates 2–3 sentence Vietnamese analyst summaries strictly grounded in verified `FACTS`.
  - **Groq API (`llama-3.3-70b-versatile` default, configurable via `GROQ_MODEL`):** Fast fallback LLM when Gemini errors or times out.
- **Development & Data Preparation:**
  - **Offline Provisional Brand Annotation (`AI_ASSISTED_PROVISIONAL`):** Assisted initial offline review of 40 `LNU-Phish` samples ([`benchmark/DATA_COMPLIANCE.md`](benchmark/DATA_COMPLIANCE.md)); all ambiguous items in `annotation_review_queue.csv` (`8/8`) were manually verified by team members before finalizing `ground_truth.csv`.
  - **AI Coding & Documentation Assistants:** **GitHub Copilot**, **OpenAI Codex** (`codex/*` branches), and **Google Antigravity (Gemini)**.

---

## Monorepo & Cloud Deployment (0 USD)

```text
Momo-Tech-Contest/
├── frontend/     # Next.js 15 App Router UI (Quick Check, SecOps Queue, Benchmark Lab)
├── backend/      # FastAPI + Playwright Sandbox + 4-Tier AI Pipeline + HF Spaces app.py
├── shared/       # Shared API contract (api_contract.json, API_CONTRACT.md)
├── benchmark/    # Offline dataset tooling, manifests, mock fixtures & live benchmark_results.json
├── mock-sites/   # 8 safe simulation sites (case-1..case-8) with forms locked
└── docs/         # Positioning & compliance rules
```

<details>
<summary><strong>Cloud Deployment Checklist (Vercel, HF Spaces, Supabase) & SQL Setup</strong></summary>

| Service | Purpose | Setup Summary |
| :--- | :--- | :--- |
| **1. Vercel (Hobby Free)** | Host Next.js Frontend | `https://brandshield-intelligence.vercel.app` — Root Directory = `frontend`, env vars from `frontend/.env.example`. *(Disable Auto-Deploy before final submission on `03/12/2026`).* |
| **2. Hugging Face Spaces** | Host Backend (`2 vCPU`, `16GB RAM`) | `https://namkiett-brandshield-backend.hf.space` — **Gradio** SDK mounting FastAPI via `gr.mount_gradio_app` in `backend/app.py`, port `7860`, synced via [`.github/workflows/sync-hf-space.yml`](.github/workflows/sync-hf-space.yml). |
| **3. Supabase (Free Tier)** | PostgreSQL + Storage (`1GB`) | `https://ltnjtmlfrdyaalutrvyn.supabase.co` — Enable **RLS**, run the SQL below, and create a **Private** Storage Bucket named `scan-screenshots` (accessed via signed URLs). |
| **4. Google AI Studio & Groq** | Grounded Summary LLM (`P6`) | Store `GEMINI_API_KEY` (and optional `GROQ_API_KEY`) in HF Space Secrets only. |

```sql
CREATE TABLE IF NOT EXISTS public.scan_cases (
    case_id TEXT PRIMARY KEY,
    input_url TEXT NOT NULL,
    final_url TEXT,
    source TEXT NOT NULL DEFAULT 'QUICK_CHECK',
    verdict TEXT NOT NULL CHECK (verdict IN ('IMPOSTOR_SUSPECTED', 'ABSTAIN_NEEDS_REVIEW', 'BENIGN')),
    risk_score DOUBLE PRECISION NOT NULL,
    calibrated_prob DOUBLE PRECISION NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'PENDING' CHECK (review_status IN ('PENDING', 'CONFIRMED_IMPOSTOR', 'MARKED_BENIGN', 'FOLLOW_UP')),
    analyst_note TEXT DEFAULT '',
    reviewed_by TEXT,
    reviewed_at TIMESTAMPTZ,
    sha256_hash TEXT NOT NULL,
    payload JSONB NOT NULL,
    scanned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '15 minutes')
);

CREATE INDEX IF NOT EXISTS idx_scan_cases_input_url ON public.scan_cases (input_url);
CREATE INDEX IF NOT EXISTS idx_scan_cases_verdict_scanned_at ON public.scan_cases (verdict, scanned_at DESC);
```

Then navigate to **Storage -> New Bucket** and create a **Private** bucket named **`scan-screenshots`** (`Public bucket = OFF`). The backend generates signed URLs (`/storage/v1/object/sign/...`, TTL matched to `BRANDSHIELD_RETENTION_DAYS`, default `7` days) and falls back to HMAC-signed `/api/v1/artifacts/{case_id}/screenshot?sig=...` when running locally with `BRANDSHIELD_API_KEY`.

</details>

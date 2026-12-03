# 🛡️ BrandShield Intelligence — MoMo Tech Contest 2026

**AI Brand Protection & SecOps Workspace** protecting digital brand fronts across the **MoMo ecosystem** (MoMo, PayLater / *Ví Trả Sau*, and directly integrated payment partner banks) at the **Upstream Pre-Transaction** layer. The system implements a **Multimodal / Multi-Evidence AI Pipeline + Human-in-the-Loop SecOps Workflow**, aligned with the contest theme **"Imagine the Future Workspace (Human Centered. AI Powered)"** under the **Cybersecurity** and **Anti-Fraud** tracks.

- **Detailed Positioning & Scope:** See [`docs/BRANDSHIELD_POSITIONING.md`](docs/BRANDSHIELD_POSITIONING.md) *(In-Scope / Out-of-Scope boundaries, 4 post-detection response actions, and 12 Q&A defense points)*.
- **3 Operational Views:**
  1. **SecOps Triage Workspace (`/cases`, `/cases/[id]`) — Primary:** Ingests suspicious URLs from `CT_LOGS`, `CSKH_REPORT`, `QR_GATEWAY`, `THREAT_INTEL`, and `QUICK_CHECK`; provides side-by-side visual forensics with normalized Bounding Boxes (`logo_bbox`, `form_bbox`, `biometric_bbox`); supports *Human-in-the-Loop* review (`MARKED_BENIGN` / `CONFIRMED_IMPOSTOR` / `FOLLOW_UP`); and exports integrity-hashed **Evidence Packs (`PDF`/`JSON` + `SHA-256`)** for MoMo ecosystem blocking, Anti-Fraud IOC enrichment, Takedown / Safe Browsing reporting, and early community warnings.
  2. **On-Demand Scan / Report (`/`) — Secondary:** Single-URL lookup tool for SecOps/Customer Support analysts and 8 one-click *Quick Sample Pills* for judges to test live *(not positioned as a B2C consumer app requiring end-users to copy-paste links)*.
  3. **Benchmark Lab (`/benchmark`) — Validation:** Side-by-side evaluation of Tier 1 Lexical Baseline vs. BrandShield 3-Tier AI across 2 slices (*Cross-Domain Public Split `GroupKFold`* and *VN Fintech Hard-Negative Stress-Test*) with documented *Failure Cases*.
- **Safety & Privacy Guardrails:** Never reads SMS, Zalo, or external browser traffic; enforces **SSRF Guard**, **URL Query Sanitization** (Vietnam Decree 13/2023/ND-CP) before database storage or LLM calls, and **Prompt Injection Defense** (LLM cannot override `verdict`). `BENIGN` results always display *"Chưa phát hiện dấu hiệu giả mạo thương hiệu"* (*No Brand Impersonation Signal detected*) rather than claiming absolute safety.

---

## 1. Architecture & Technology Stack

### Multi-Evidence AI + Human-in-the-Loop Pipeline
1. **Safe Ingestion & Isolated Sandbox (`backend/app/services/url_guard.py`, `sandbox.py`):** Incoming URLs pass `UrlGuard` (SSRF protection blocking private/loopback/link-local IPs and unsafe `3xx` redirects, plus query/fragment PII redaction/HMAC hashing) before loading in a stateless **Playwright Chromium** sandbox (no cookies, downloads blocked) to capture a `1280x720` screenshot, extract DOM metadata, inspect TLS certificates (`cryptography`), and decode embedded QR codes (`zxing-cpp`).
2. **3-Tier Independent Evidence Analysis:**
   - **Tier 1 — Lexical & Domain Baseline (`backend/app/services/baseline.py`):** Evaluates domain structure, punycode/homographs (`idna`), Levenshtein edit distance (`rapidfuzz`), brand keywords, and the official allowlist of 12 MoMo/banking brands (`backend/app/data/brands.json`).
   - **Tier 2 — Visual Brand Matching (`backend/app/services/visual_matcher.py`):** Uses **Google SigLIP 2** (`google/siglip2-base-patch16-224`) running on **CPU via PyTorch + Hugging Face Transformers** to compare cropped logo/header candidates against reference brand logos and output normalized `[0..1]` `logo_bbox` coordinates. *(Note: the current implementation runs SigLIP 2 via PyTorch/Transformers CPU rather than ONNX Runtime).*
   - **Tier 3 — DOM Credential Intention (`backend/app/services/intention.py`):** Uses a **LightGBM + `CalibratedClassifierCV`** model (`lightgbm-calibrated-v1`, stored at `backend/app/data/tier3_lgbm.joblib`) combined with Vietnamese financial context heuristics to separate `high_risk_financial_form` (6-digit OTP/PIN, national ID/CCCD, payment card, biometric camera lures) from `generic_login_form`, outputting `form_bbox` and `biometric_bbox`.
3. **Deterministic Decision & Abstain Gate (`backend/app/services/decision.py`):** Combines weighted evidence (`0.25 * T1 + 0.30 * T2 + 0.45 * T3` plus allowlist and merchant-login safety guards) into `IMPOSTOR_SUSPECTED`, `ABSTAIN_NEEDS_REVIEW` (mitigating *False Takedown Risk*), or `BENIGN`.
4. **Grounded Summary LLM (`backend/app/services/summary.py`):** Calls **Google Gemini API** (`gemini-flash-latest` / Gemini Flash Free via Google AI Studio, supporting multi-key rotation) with automatic fallback to **Groq API** (`llama-3.3-70b-versatile` default in `config.py`, configurable via `GROQ_MODEL` such as `openai/gpt-oss-120b`) and a deterministic Vietnamese template fallback. The LLM only summarizes verified `FACTS` into 2–3 Vietnamese sentences and treats page text strictly as `<untrusted_page_text>`.

### Technology Stack
- **Frontend:** Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS, shadcn/ui (Radix UI), Recharts, pdfmake (client-side PDF Evidence Pack generation with embedded Vietnamese fonts & bounding boxes), hosted on **Vercel (Hobby Free)**.
- **Backend & AI Serving:** Python 3.12, FastAPI, Uvicorn, Gradio (`gr.mount_gradio_app` on port `7860` for **Hugging Face Spaces**), Playwright Chromium, PyTorch + Transformers (`SigLIP 2`), LightGBM + Scikit-learn, `slowapi` rate limiting.
- **Database & Storage:** **Supabase** (PostgreSQL + `scan-screenshots` Storage bucket) with automatic local SQLite fallback (`backend/app/storage.py`) when running offline/locally without Supabase credentials.
- **Mock Demo & CI/CD:** GitHub Pages for `mock-sites/`, GitHub Actions ([`.github/workflows/sync-hf-space.yml`](.github/workflows/sync-hf-space.yml)) to sync backend files to Hugging Face Spaces.

---

## 2. Monorepo Structure

```text
Momo-Tech-Contest/
├── shared/
│   ├── api_contract.json            # Single Source of Truth JSON schema & mock payloads
│   └── API_CONTRACT.md              # REST endpoints & normalized BoundingBox specification
├── frontend/                        # Next.js 15 + Tailwind + shadcn/ui + pdfmake (Vercel) — Kiet
├── backend/                         # FastAPI + Gradio + Playwright + SigLIP 2 + LightGBM (HF Spaces) — Nam
├── mock-sites/                      # 8 static safe phishing & benign simulation pages (GitHub Pages) — Kiet & Quang
├── benchmark/                       # ground_truth.csv (131 samples), reference_brands/, evaluate.py — Quang & Nam
├── docs/                            # Project proposal, product positioning, official contest rules
└── .github/workflows/               # sync-hf-space.yml backend sync workflow
```

---

## 3. How to Run & Test

### Prerequisites
- **Node.js 22+** and **npm** (Frontend & demo seeding script)
- **Python 3.12** (Backend, Playwright Sandbox & Benchmark)
- *(Optional)* **Docker** for containerized Backend execution

### 3.1. Run Backend Locally (Port `7860`)
> **Note:** Run Backend commands from inside `backend/` so Python resolves the `app` package properly.

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux / macOS:      source .venv/bin/activate

pip install -r requirements-dev.txt
playwright install chromium

# Copy environment template (API keys are optional for local runs)
cp .env.example .env
```

- **Zero-key local mode:** Leaving `GEMINI_API_KEY`, `GROQ_API_KEY`, `SUPABASE_URL`, and `SUPABASE_SERVICE_ROLE_KEY` unset works out of the box using local SQLite storage and the deterministic summary template.
- Start FastAPI directly:
  ```bash
  uvicorn app.main:app --host 0.0.0.0 --port 7860
  ```
- Or start the Gradio + FastAPI entrypoint (matching Hugging Face Spaces, from `backend/`):
  ```bash
  python app.py
  ```
- Or build & run via Docker from the **repository root**:
  ```bash
  docker build -f backend/Dockerfile -t brandshield-backend .
  docker run --rm -p 7860:7860 brandshield-backend
  ```
  *(Behind a reverse proxy such as Nginx or HF Spaces, pass `-e BRANDSHIELD_TRUST_PROXY=true -e BRANDSHIELD_TRUSTED_PROXY_HOPS=1`; keep `false` for direct local exposure).*

### 3.2. Run Frontend Locally (Port `3000`)

```bash
cd frontend
npm install
cp .env.example .env.local
```

Choose one mode in `frontend/.env.local`:
- **Mock-First mode (no Backend required):**
  ```env
  NEXT_PUBLIC_USE_MOCK=true
  ```
- **Live API mode (connected to local Backend on port `7860` or HF Spaces):**
  ```env
  NEXT_PUBLIC_USE_MOCK=false
  NEXT_PUBLIC_API_BASE_URL=http://localhost:7860
  ```

Start the development server (`predev` automatically runs `sync-contract` from `shared/api_contract.json`):
```bash
npm run dev
```
Build & run in production mode:
```bash
npm run build
npm run start
```

### 3.3. Serve the 8 Safe Mock Sites Locally
```bash
python -m http.server 8080 --directory mock-sites
```
Open `http://localhost:8080/index.html`. *(Note: `UrlGuard` blocks private/loopback IPs by default; set `BRANDSHIELD_ALLOW_PRIVATE=true` only in local development if you want the Backend to scan `localhost:8080`, and never enable it in production).*

### 3.4. Run Tests, Validation & Benchmark Scripts
```bash
# 1. Frontend unit tests & TypeScript typecheck (from frontend/)
cd frontend && npm test && npm run typecheck

# 2. Backend unit & API contract tests (from backend/)
cd backend && pytest
python scripts/selfcheck_ssrf.py

# 3. Mock-sites safety & contract tests (from repo root)
python -m unittest mock-sites/test_mock_sites.py

# 4. Benchmark dataset manifest validation (requires extra packages: pip install pandas tldextract)
python benchmark/validate_dataset.py --manifest-csv benchmark/ground_truth.csv --secondary-manifest-csv benchmark/secondary_phreshphish_manifest.csv

# 5. Offline Replay 2-slice benchmark evaluation (requires local dataset captures; committed output at benchmark/benchmark_results.json)
python benchmark/evaluate.py --help

# 6. (Optional) Seed 8 demo scenarios into a running Backend /cases queue
node frontend/scripts/seed-demo-queue.mjs --api-url http://localhost:7860
```

---

## 4. Pre-existing Assets

In accordance with Article 28.1 of the MoMo Tech Contest Rules, the team declares all pre-existing assets used as foundation or evaluation data:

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

> **Data Compliance Declaration ([`benchmark/DATA_COMPLIANCE.md`](benchmark/DATA_COMPLIANCE.md)):** The repository and benchmark contain `0` real customer records, `0` internal MoMo transaction data, `0` PII, `0` secrets/tokens, and `0` live phishing URLs in public Git history.

---

## 5. Open-Source Libraries

### 5.1. Frontend ([`frontend/package.json`](frontend/package.json))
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

### 5.2. Backend & AI ([`backend/requirements.txt`](backend/requirements.txt), [`backend/requirements-dev.txt`](backend/requirements-dev.txt), [`backend/packages.txt`](backend/packages.txt))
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

### 5.3. Benchmark Dataset Scripts (`benchmark/`)
- `pandas`, `tldextract` *(used offline in [`benchmark/prepare_dataset.py`](benchmark/prepare_dataset.py) and [`benchmark/validate_dataset.py`](benchmark/validate_dataset.py) for Public Suffix List extraction)*.

---

## 6. AI Tools Used

In accordance with Article 28.4 of the MoMo Tech Contest Rules:

1. **AI Models & APIs Integrated in the Product (Runtime):**
   - **Google SigLIP 2 (`google/siglip2-base-patch16-224`):** Multimodal vision-language encoder running locally on CPU to match captured page logos against reference brand logos.
   - **LightGBM + Scikit-learn `CalibratedClassifierCV` (`lightgbm-calibrated-v1`):** Tabular ML classifier trained on DOM features to detect high-risk credential harvesting intent.
   - **Google Gemini API (`gemini-flash-latest` / Gemini Flash Free via Google AI Studio):** Generates concise 2–3 sentence Vietnamese analyst summaries strictly grounded in verified `FACTS`.
   - **Groq API (`llama-3.3-70b-versatile` default in `config.py`, configurable via `GROQ_MODEL` such as `openai/gpt-oss-120b`):** Fast fallback LLM when Gemini errors or times out.
2. **AI Tools Used During Development & Data Preparation:**
   - **Offline Provisional Brand Annotation (`AI_ASSISTED_PROVISIONAL`):** Assisted initial offline review of archived HTML text and local screenshots for 40 phishing samples in `LNU-Phish` (documented in [`benchmark/DATA_COMPLIANCE.md`](benchmark/DATA_COMPLIANCE.md)); all ambiguous items in `annotation_review_queue.csv` (`8/8`) were manually reviewed by team members before finalizing `ground_truth.csv`.
   - **AI Coding & Documentation Assistants:** **GitHub Copilot**, **OpenAI Codex** (recorded on `codex/*` branches in Git history), and **Google Antigravity (Gemini)** (used to review code and update project documentation).

---

## 7. Team Workflow & Cloud Deployment (0 USD)

### 7.1. Parallel Mock-First Workflow & Git Conventions
- **Shared Contract:** Both Frontend (`Kiet`) and Backend (`Nam`) adhere strictly to [`shared/api_contract.json`](shared/api_contract.json) and [`shared/API_CONTRACT.md`](shared/API_CONTRACT.md).
- **Branch Conventions:** `main` (stable), `feat/fe-*` (Frontend & Mock Sites), `feat/be-*` (Sandbox, AI & FastAPI), `docs/*` (Documentation, benchmark & compliance), `fix/*` / `chore/*`.

### 7.2. Free-Tier Cloud Deployment Checklist (0 USD)
| Service | Purpose | Setup Summary |
| :--- | :--- | :--- |
| **1. Vercel (Hobby Free)** | Host Next.js Frontend | `https://brandshield-intelligence.vercel.app` — Connect GitHub repo `namkiet/brandshield-intelligence`, set `Root Directory = frontend`, add env vars from `frontend/.env.example`. *(Disable Auto-Deploy before final submission on `03/12/2026`).* |
| **2. Hugging Face Spaces** | Host Backend (2 vCPU, 16GB RAM) | Space `namkiett/brandshield-backend` (`https://namkiett-brandshield-backend.hf.space`) — **Gradio** SDK mounting FastAPI via `gr.mount_gradio_app` in `backend/app.py`, Chromium Linux libs in `backend/packages.txt`, port `7860`, synced via [`.github/workflows/sync-hf-space.yml`](.github/workflows/sync-hf-space.yml). |
| **3. Supabase (Free Tier)** | PostgreSQL + Storage (`1GB`) | Project URL: `https://ltnjtmlfrdyaalutrvyn.supabase.co` — Enable **RLS**, run the SQL schema below for `scan_cases`, and create a **Public** Storage Bucket named `scan-screenshots`. |
| **4. Google AI Studio & Groq** | Grounded Summary LLM (`P6`) | Obtain `GEMINI_API_KEY` from `aistudio.google.com` (and optionally `GROQ_API_KEY` fallback) -> store in HF Space Secrets (never expose on Frontend). |

### 7.3. Supabase SQL Initialization Script
Run the following SQL in **Supabase Dashboard -> SQL Editor** to create the scan and SecOps review table:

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

Then navigate to **Storage -> New Bucket** and create a bucket named **`scan-screenshots`** with **Public bucket = ON** so the Frontend can render `1280x720` screenshots with Bounding Box overlays.

# Agent 02 — BrandShield Reference Brand Kit (Q2 Staging)

## 1. Scope & Runtime Contract Compatibility
- **Exact 12 Runtime Brand IDs:** `momo`, `vietcombank`, `techcombank`, `bidv`, `agribank`, `vpbank`, `tpbank`, `sacombank`, `mbbank`, `acb`, `vib`, `shinhan`.
- **No new runtime Brand IDs invented:** `VCBNeo` (`vcbneo.com.vn`) is mapped under `vietcombank` (`SUBSIDIARY_ALIAS`) and `PayLater` / `Ví Trả Sau` is mapped under `momo` (`PRODUCT_ALIAS`) in [`brand_mapping.csv`](./brand_mapping.csv). Generic placeholder `partner_bank` is flagged `NEEDS_MAPPING`.
- **Tier 1 (`backend/app/data/brands.json`):** [`brands.verified.json`](./brands.verified.json) preserves **all 8 top-level keys** (`version`, `note`, `brands`, `brand_keywords`, `keyword_categories`, `suspicious_tlds`, `scoring`, `weights`) for drop-in compatibility with `baseline.py`.
- **Tier 2 (`visual_matcher.py`):** All 12 PNGs in `local_logos/<brand_id>.png` are verified via Python PIL for `RGBA -> RGB` white-background compositing + `square_pad` compatibility.

## 2. Logo Acquisition Summary (12/12 Verified, >= 512px)
- **5 low-resolution starter favicons replaced:**
  - `agribank`: `32x32` -> `960x576` RGBA (Wikimedia Commons `File:Flag_of_Agribank.png`)
  - `vpbank`: `32x32` -> `960x218` RGBA (Wikimedia Commons `File:VPBank_logo.svg`)
  - `vietcombank`: `48x48` -> `960x327` RGBA (Wikimedia Commons `File:Vietcombank_logo_fixed.svg`)
  - `techcombank`: `48x48` -> `590x225` RGBA (Wikimedia Commons `File:Techcombank_logo.png`)
  - `sacombank`: `48x48` -> `960x155` RGBA (Wikimedia Commons `File:Logo-Sacombank-new.png`)
- **7 remaining brands upgraded & verified:** `momo` (`512x512` official App Store icon from M_Service JSC), `bidv` (`960x315` modern 2022+ identity), `tpbank` (`960x293`), `mbbank` (`960x431`), `acb` (`960x378`), `vib` (`800x387`), `shinhan` (`960x162`).
- **Frontend asset note:** `origin/feat/fe-k2-case-detail:frontend/public/mock-assets/brands/momo_official.png` (`1280x720`, RGBA, `sha256` prefix `ddbfbae29fc5b8f9`) is a frontend UI mockup screenshot, not a Tier 2 reference logo.
- Unmodified downloads are preserved in `local_logos/originals/`. No AI regeneration or logo alteration was performed; no SVG scripts were executed locally.

## 3. Domain Verification Highlights (26 DNS-Verified Domains)
- Removed/corrected 3 non-resolving domains from the earlier draft:
  - Removed `paylater.momo.vn` (`DNS_FAIL`; MoMo PayLater / Ví Trả Sau is served under `momo.vn/vi-tra-sau`).
  - Corrected `ebank.tpbank.vn` (`DNS_FAIL`) -> `ebank.tpb.vn` (`DNS_OK`).
  - Corrected `myvib.vib.com.vn` (`DNS_FAIL`) -> `ib.vib.com.vn` (`DNS_OK`).
- Added DNS-verified `vcbneo.com.vn` (`vietcombank`), `techcombank.com` (`techcombank`), and `developers.momo.vn` (`momo`).

## 4. Rights & Redistribution Policy
- Public availability does **not** grant redistribution rights.
- All 12 brand logos are corporate trademarks: `permission_status = LOCAL_INTERNAL_RESEARCH_ONLY`, `redistribution_allowed = false`.
- **For Nam (Backend Integration):** Load `local_logos/<brand_id>.png` locally or in private runtime storage (e.g., HF Space secrets/volume); **do NOT commit corporate trademark logo binaries to public Git repositories** without written permission from the respective rights holders.
- **Runtime switch:** `BRANDSHIELD_REFERENCE_DIR` points Tier 2 at a private directory. The loader accepts flat `<brand_id>.png` files or a `local_logos/` staging subdirectory, and deduplicates byte-identical variants.
- **Verified staging:** `prepare_reference_assets.py --validation-only` checks source SHA-256 against `logo_manifest.csv`; without `--validation-only` it copies verified files to `<output-dir>/local_logos/` for the private runtime. The source manifest hash applies to the unmodified download, not to runtime re-encodes.
- **Benchmark note:** the 12 high-res base logos scored better than the old favicons and better than the 27-image (and earlier 49-image) variant kits (threat coverage `0.946` vs `0.892` / `0.919` on the 131-sample replay). The runtime loader therefore uses the base 12 by default; `<brand_id>__<variant>.png` files are opt-in via `BRANDSHIELD_REFERENCE_INCLUDE_VARIANTS=true`. See `backend/app/data/reference_brands/README.md` for the A/B table.

## 5. Deliverables Index
- `brands.verified.json` — Verified brand dictionary & allowlist (100% `brands.json` schema parity).
- `official_domains.csv` — 26 DNS-verified official domains.
- `brand_sources.csv` — Rights holders, official sites, and non-partnership-claiming provenance.
- `logo_manifest.csv` — Exact 15-column asset manifest with full SHA-256 hashes and rights status.
- `brand_mapping.csv` — 42 alias/subsidiary/product mappings (`VCBNeo`, `PayLater`, `partner_bank`, etc.).
- `local_logos/` — 12 loader-ready `<brand_id>.png` files + `originals/`.
- `AGENT02_HANDOFF.json` — Machine-readable summary & verification counts.

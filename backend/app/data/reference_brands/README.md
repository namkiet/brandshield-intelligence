# Reference Brand Kit — Runtime Notes

Tier 2 (`VisualMatcher`, SigLIP 2) loads these images at startup and compares
logo/header crops against them. They are **corporate trademarks**, not
open-licensed assets.

## 1. Current worktree kit

- 12 runtime brand IDs: `momo`, `vietcombank`, `techcombank`, `bidv`,
  `agribank`, `vpbank`, `tpbank`, `sacombank`, `mbbank`, `acb`, `vib`,
  `shinhan`.
- **Runtime default: the 12 base logos only** (`<brand_id>.png`, `512–960px`).
  This is the set that measured best in the A/B below.
- The branch also tracks 15 optional variants, disabled by default:
  - `11` real 512×512 official App Store app icons (`*__appicon.png`).
  - `4` real MoMo product icons (`business`, `house`, `mobile_money`,
    `square`).
- Filename convention: `<brand_id>.png` or `<brand_id>__<variant>.png`.
  Only base files are loaded unless variants are explicitly enabled.
- Source/provenance/checksums: `benchmark/reference_brands/logo_manifest.csv`.

## 2. Loading contract

- Default directory: `backend/app/data/reference_brands/`.
- Override with `BRANDSHIELD_REFERENCE_DIR`. The loader also accepts a
  `local_logos/` subdirectory, so `prepare_reference_assets.py --output-dir`
  can stage a private runtime kit directly.
- `BRANDSHIELD_REFERENCE_INCLUDE_VARIANTS=false` (default) skips
  `<brand_id>__<variant>.png`. Set it to `true` only for a benchmark-checked
  variant experiment; the 27-image (and earlier 49-image) variant kits measured worse than the base 12.
- Unknown brand prefixes are ignored.
- Byte-identical files are embedded once (deduplicated by SHA-256) to avoid
  wasting inference and to keep margins stable.
- If `logo_manifest.csv` is next to the directory (or one level up), the
  loader logs how many loaded brands are `redistribution_allowed=false`.

## 3. Benchmark evidence (131-sample offline replay)

Same model, threshold, decision policy, and samples; only the reference set
changes. `threat_coverage_recall` counts `IMPOSTOR_SUSPECTED + ABSTAIN`.
Note: the `Precision` column (JSON key `precision_at_k`) is overall Precision
`TP / (TP + FP)` on auto-flagged `IMPOSTOR_SUSPECTED` (not ranked top-K
Precision@K), so it is `N/A` whenever `TP + FP = 0` (`Recall = 0.0`).

| Reference set | Precision (`precision_at_k`) | Recall | Threat coverage | False takedown | Abstain |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Old favicon starter (12) | 1.0 | 0.027 | 0.892 | 0.0 | 0.321 |
| **High-res base (12) — runtime default** | N/A | 0.0 | **0.946** | 0.0 | 0.344 |
| Base + card/tight variants (36, historical; removed in `6b252f0`) | N/A | 0.0 | 0.946 | 0.0 | 0.344 |
| Base + real MoMo product icons (16) | N/A | 0.0 | 0.946 | 0.0 | 0.344 |
| Base + official App Store app icons (23) | N/A | 0.0 | 0.919 | 0.0 | 0.336 |
| 27-image combo (base + app icons + MoMo products) | N/A | 0.0 | 0.919 | 0.0 | 0.336 |
| Earlier 49-image kit (historical; removed in `6b252f0`) | N/A | 0.0 | 0.919 | 0.0 | 0.336 |

Reading the table:

- High-res base logos are better than the old favicons for brand correctness
  and open-set coverage. The favicon run's single `IMPOSTOR_SUSPECTED` was a
  cross-domain page that the high-res kit correctly moved to `ABSTAIN`.
- Derived card/tight crops added no measurable value.
- Real MoMo product icons were neutral on this benchmark (one-sample noise).
- Official square App Store app icons **reduced** coverage by one public-slice sample.
  A square app icon is visually close to many generic favicons/logos, so it
  can steal the top-1 brand match.
- This is a 131-sample demo benchmark. One sample changes coverage by ~0.03;
  treat the differences as directional, not statistically significant.

Decision: run the **12 high-res base logos** by default. The variant files stay
in the branch for future experiments but are not loaded unless
`BRANDSHIELD_REFERENCE_INCLUDE_VARIANTS=true`. Add a real product/app icon to
the default only when it is a distinct official asset and improves the
benchmark.

## 4. Licensing and public deployment

`redistribution_allowed=false` for all 12 brands (`SOURCE_VERIFIED`,
`RIGHTS_UNVERIFIED`). Public availability of a logo is not a redistribution
license.

- Do not commit high-resolution trademark logos to a public Git repository.
  The current branch/history already contains high-res files; if the
  repository will be public for submission, remove them from the public tree
  (and, if required, from history) or keep the repository private.
- For Hugging Face Spaces / Docker, mount a private volume or fetch a private
  build artifact, then point `BRANDSHIELD_REFERENCE_DIR` at it. Do not scrape
  or bypass access controls at build time.
- Verify source downloads before staging:
  ```bash
  python benchmark/prepare_reference_assets.py \
    --input-dir <private-downloads> \
    --output-dir <private-runtime> \
    --source-config benchmark/reference_brands
  ```
  The script checks SHA-256 against `logo_manifest.csv` and copies verified
  files to `<private-runtime>/local_logos/<brand>.png`.
  `BRANDSHIELD_REFERENCE_DIR=<private-runtime>` then loads that kit.
- Runtime files may be re-encoded from the source originals, so do not compare
  their SHA-256 directly to the source-manifest SHA. Verify the originals at
  staging time and keep the private runtime manifest alongside them.

## 5. Tiny crops (42×42)

The 8 mock sites expose a ~42×42 header icon. With the current
`_square_pad` + SigLIP processor, the icon is effectively upscaled to 224×224.
Measured on the mock crops:

- Old favicons: raw top-1 was the **wrong brand** (`agribank`) on cases 3/5,
  with similarity `0.765/0.798` and raw score `37.6/40.4`.
- High-res base 12: top-1 became MoMo for cases 1/5, but raw scores were only
  `26.7/13.7`; case 3 still picked a different bank (`techcombank`, `7.9`).
- `pad224_no_upscale` reduced similarity and did not fix case 3/5. `fit224`
  was not consistently better than the existing square-pad + processor resize.

The tiny-crop guard caps the wrong-brand / low-margin small icons at
`visual_min_score - 5` (`30 < 35`). The correct-brand case-1/5 scores are
already below 35 (`26.7/13.7`). The pipeline therefore does not convict on a
42×42 generic icon. Keep the guard. The correct outcome for these crops is a
weak signal or `ABSTAIN`; do not force an upsample/preprocess trick to produce
a confident brand match.

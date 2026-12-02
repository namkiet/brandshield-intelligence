# Q2 QA VALIDATION & DEVELOPER HANDOFF (`v2.1.0-final`)

**Ngày cập nhật:** 02/12/2026 | **Branch:** `feat/issue-26-real-benchmark` | **Trạng thái:** `QUANG_SCOPE_COMPLETE` | `DATA_READY` (T1/T2/T3) | `RUNTIME_READY = VERIFIED_OFFLINE_REPLAY_2_SLICE` (Nam)

## 1. Bàn giao cho Nam (AI & Backend — `N2.1` & `N3.1`)
- **Dataset & Manifests:**
  - Primary multimodal (`131` mẫu): `benchmark/ground_truth.csv`, `benchmark/evaluation_manifest.csv`, `benchmark/dataset_summary.json` (`T1=131`, `T2=131`, `T3=131`, `Multimodal=131`, `Runtime=8`, `OfflineAdapter=123`).
  - Secondary T1/T3 (`123` mẫu): `benchmark/secondary_phreshphish_manifest.csv`.
  - Annotations & Quality: `benchmark/brand_annotation.csv` (`32` provisional + `8` review), `benchmark/annotation_review_queue.csv`, `benchmark/screenshot_manifest.csv` (`131`), `benchmark/artifact_manifest.csv` (`131`), `benchmark/screenshot_quality_report.csv`, `benchmark/duplicate_image_groups.csv` (`DUP-001`: `MM-064` + `MM-067`), `benchmark/image_preprocessing_manifest.csv`.
- **Scripts tái lập di động (0 đường dẫn cứng):**
  - `python benchmark/prepare_dataset.py --help`
  - `python benchmark/validate_dataset.py --manifest-csv benchmark/ground_truth.csv --secondary-manifest-csv benchmark/secondary_phreshphish_manifest.csv`
  - `python benchmark/capture_benign_screenshots.py --help` (chụp đồng bộ `screenshot.png` + `dom.html` cùng phiên)
  - `python benchmark/prepare_reference_assets.py --validation-only` (xác minh SHA-256 12 logo cục bộ & in hướng dẫn tải hợp lệ)
- **Reference Brand Kit (`benchmark/reference_brands/`):**
  - `brands.verified.json` (khớp 100% 8 top-level keys của `backend/app/data/brands.json`), `official_domains.csv` (`23` `OFFICIAL_OWNERSHIP_VERIFIED`, `1` `OFFICIAL_REFERENCE_VERIFIED`, `2` `DNS_ONLY`), `brand_mapping.csv` (`42` entries), `logo_manifest.csv` (`12/12` PNG `>= 512px`, `SOURCE_VERIFIED` + `RIGHTS_UNVERIFIED`, `redistribution_allowed = false`).
- **Gói bàn giao cục bộ di động:** `BRANDSHIELD_Q2_DATA_HANDOFF/` (16+ file sạch, không kèm raw phishing hay logo chưa có quyền phân phối).
- **Ví dụ Input an toàn cho Offline Replay Adapter (khớp `schemas.py`):**
  ```json
  {
    "sample_id": "VNB-001",
    "url": "https://momo.vn/",
    "screenshot_path": "<LOCAL_DATA_DIR>/local_vn_captures/VNB-001/screenshot.png",
    "dom_html_path": "<LOCAL_DATA_DIR>/local_vn_captures/VNB-001/dom.html",
    "session_matched": true,
    "viewport": "1280x720",
    "expected": {"phishing_label": "BENIGN", "brand_impersonation_label": "BENIGN", "brand_id": "momo"}
  }
  ```
- **Dependencies thuộc Nam:** (1) Viết offline replay adapter nạp `(url_metadata, screenshot, dom_html)` của `99` LNU-Phish & `24` VN captures vào `evaluate.py`; (2) Đối chiếu tập train Tier 1 để mở khóa `INDEPENDENCE_UNVERIFIED`; (3) Chép cục bộ 12 logo `>= 512px` (không commit công khai).

## 2. Bàn giao cho Kiệt (Frontend — `K1.2` & `K2.1`)
- Tham chiếu `docs/q1-mock-sites-evidence/Q1_RECONCILIATION.md` & `data/evidence_fields.csv` (`BoundingBox` chuẩn hóa `{x, y, w, h, label, confidence}` trong `[0.0, 1.0]`).
- Chốt nhãn cuối cùng với Nam cho `mock_4` (`partner_bank` -> `NEEDS_MAPPING`) và `mock_8` (`AMBIGUOUS` / `NEEDS_LABEL_CONFIRMATION`).
- Không cần sửa frontend code trong phạm vi Q2; dùng đoạn khai báo trong `benchmark/DATA_COMPLIANCE.md` cho README nộp bài.

## 3. Hành động còn lại cho Quang (Human-Only Blockers)
1. ~~**Duyệt `8` mẫu trong `benchmark/annotation_review_queue.csv`**~~ → **Đã duyệt xong `8/8`** (`REVIEWED_CONFIRMED`) và đồng bộ vào `ground_truth.csv` + `brand_annotation.csv`.
2. **Xin quyền / ghi nhận giới hạn sử dụng 12 logo doanh nghiệp** (hiện `SOURCE_VERIFIED` + `RIGHTS_UNVERIFIED`, `redistribution_allowed = false`).
3. **Mở Pull Request** từ `docs/quang-q1-q2-alignment` -> `main` sau khi Nam & Kiệt hoàn tất review/merge nhánh feature.

## 4. Kết quả chạy Benchmark thật 2 lát cắt (`Issue #26`, `02/12/2026`)
- **Offline Replay Adapter (`benchmark/evaluate.py`):** Nạp `131` mẫu từ `benchmark/ground_truth.csv` (`99` LNU-Phish + `24` VN benign + `8` VN mock sites; **`131/131` mẫu có ảnh chụp thật cho Tier 2** — `VNB-002`/`VNB-012` đã chụp lại thành công same-session qua Chrome CDP, `VNB-007` bị loại khỏi manifest, xem ghi chú cuối mục), chạy 1 lượt duy nhất qua `Tier1Analyzer` + `VisualMatcher (SigLIP 2)` + `IntentionAnalyzer (lightgbm-calibrated-v1)`, chia `5-fold GroupKFold` theo `domain_group` (`131` nhóm) có ràng buộc `DUP-001` (`MM-064`, `MM-067`).
- **Duyệt `annotation_review_queue.csv`:** Đã chốt `8/8` mẫu (`4` `NOT_BRAND_IMPERSONATION`, `4` `AMBIGUOUS`, `human_review_required = false`) và đồng bộ sang `ground_truth.csv` + `brand_annotation.csv`.
- **Tổng hợp 131 mẫu (`metrics_comparison`):** `precision_at_k = 1.0` (chỉ `1` mẫu được auto-gắn `IMPOSTOR_SUSPECTED` và mẫu đó đúng là impostor → `1/1`; baseline không auto-gắn mẫu nào nên `precision_at_k = null` → UI hiển thị `N/A`), `recall = 0.027` (`1/37`), `threat_coverage_recall = 0.892`, `false_takedown_risk = 0.0`, `abstain_rate = 0.321`.
- **Lát cắt 1 — Cross-Domain Public Split (`99` mẫu LNU-Phish, Open-Set):**
  - `false_takedown_risk = 0.0`, `threat_coverage_recall (IMPOSTOR + ABSTAIN) = 0.875`, `precision_at_k = 1.0`, `abstain_rate = 0.374`, `median_latency_ms ≈ 792ms` (đo cục bộ, dao động giữa các lần chạy).
- **Lát cắt 2 — VN Fintech Hard-Negative Stress-Test (`32` mẫu: `24` VN benign + `8` VN mock sites, `24/24` VN + `8/8` mock có ảnh):**
  - `false_takedown_risk = 0.0` (`0/26` trang hợp pháp VN bị gắn nhầm), `threat_coverage_recall (IMPOSTOR + ABSTAIN) = 1.0` (`5/5` mock impostor VN được chặn/chuyển SecOps), `precision_at_k = null` (N/A vì không có auto-impostor), `abstain_rate = 0.156`, `median_latency_ms ≈ 816ms` (đo cục bộ, dao động giữa các lần chạy).`
- **Loại trừ `VNB-007` (`tpbank.vn`):** origin `112.213.89.38` timeout cả `tpbank.vn` và `www.tpbank.vn` từ mạng capture (`curl --max-time 20` → `http_code=000`), nên mẫu này bị loại khỏi `ground_truth.csv`, `evaluation_manifest.csv` và `artifact_manifest.csv` (`screenshot_manifest.csv` vốn đã không có mẫu này). Tập còn `131` mẫu = `99` LNU-Phish + `24` VN benign + `8` mock sites, `131/131` có screenshot + DOM thật.
- **Artifact đầu ra & Frontend:** `benchmark/benchmark_results.json` (`"is_mock_preview": false`) kèm `benchmark/mock_fixtures/` (`8` PNG) và đã cập nhật `frontend/src/app/benchmark/page.tsx` + `types.ts` để hiển thị trực tiếp `slices` và `N/A` khi `precision_at_k` là `null`.

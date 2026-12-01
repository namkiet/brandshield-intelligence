# D02 — TÀI LIỆU ĐẶC TẢ EVIDENCE FIELDS & EVIDENCE PACK (ĐÃ ĐỐI CHIẾU VỚI `schemas.py`)

**Phiên bản:** `2.0.0-aligned` | **Cập nhật:** 29/11/2026 | **Nguồn tham chiếu code:** `backend/app/schemas.py`, `shared/api_contract.json`, `feat/be-ai-tiers`, `feat/fe-k2-case-detail`

---

## 1. Phạm vi Thực tế của Evidence Pack trong MVP
- **Đã có trong Backend API (`origin/main` & `origin/feat/be-ai-tiers`):** `ScanResult` (`schemas.py`) trả về đầy đủ `case_id`, `source`, `scanned_at`, `input_url`, `capture` (screenshot `1280x720`, redirect, HTTP status, TLS), `signals` (`layer1_lexical`, `layer2_visual` kèm `logo_bbox`, `layer3_intention` kèm `form_bbox`), `decision` (`verdict`, `risk_score`, `calibrated_prob`, `confidence`, `abstain_reason`, `triggered_rules`), `evidence_summary` (`summary_vi`, `evidence_bullets`, `recommended_action`, `sha256_hash`, `prompt_injection_detected`), và `review` (`status`, `analyst_note`, `reviewed_by`, `reviewed_at`).
- **Đã có trên UI (`origin/feat/fe-k2-case-detail`):** Side-by-side Visual Evidence Viewer (`visual-evidence-viewer.tsx`), Bounding Box overlay, AI Tier Breakdown (`ai-tier-breakdown.tsx`), và Human Review (`CONFIRMED_IMPOSTOR` / `MARKED_BENIGN` / `FOLLOW_UP`).
- **Mới ở mức Specification (`PLANNED` / `NOT_SUPPORTED`):** Export PDF/Email Takedown Pack (`M4B` — `pdf_takedown_export`), RDAP/ASN lookup (`rdap_lookup`), SimHash Kit Clustering (`M3` Legacy — `kit_cluster_id`), Conformal Bounds (`M2` Legacy — `conformal_output`). **Không** yêu cầu triển khai các trường roadmap/legacy này trong phạm vi MVP Q1.

---

## 2. Mapping Evidence Fields theo Kiến trúc Thực tế (Chi tiết xem [data/evidence_fields.csv](data/evidence_fields.csv))

| Nhóm | Trường thực tế (`schemas.py` / `api_contract.json`) | Thành phần nguồn | Trạng thái triển khai |
| :--- | :--- | :--- | :---: |
| **Case Info** | `case_id`, `source`, `scanned_at`, `input_url`, `display_url` *(FE)*, `evidence_summary.sha256_hash` | `scan_service.py`, `url_guard.py`, `storage.py` | `IMPLEMENTED_ON_MAIN` |
| **Capture / Technical** | `capture.status`, `capture.final_url`, `capture.redirect_chain`, `capture.http_status`, `capture.tls_valid`, `capture.tls_issuer`, `capture.screenshot_url`, `capture.capture_ms` | `BrowserManager` (`sandbox.py`), `probe_tls()` (`tls_probe.py`) | `IMPLEMENTED_ON_MAIN` |
| **Tier 1 (Lexical)** | `signals.layer1_lexical.{registered_domain, is_allowlisted, matched_brand_lexical, typosquat_similarity, homograph_detected, suspicious_keywords, suspicious_tld, baseline_score, baseline_verdict}` | `Tier1Analyzer` (`baseline.py`) | `IMPLEMENTED_ON_MAIN` |
| **Tier 2 (Visual)** | `signals.layer2_visual.{detected_brand, visual_similarity, brand_domain_mismatch, matched_reference, logo_bbox, visual_latency_ms}` | `VisualMatcher` (`visual_matcher.py`) | `IMPLEMENTED_ON_FEATURE_BRANCH` (`feat/be-ai-tiers`) |
| **Tier 3 (Intention)** | `signals.layer3_intention.{has_credential_form, sensitive_fields, external_form_action, urgency_cues, intention_score, form_bbox}` | `IntentionAnalyzer` (`intention.py`), `dom_extract.js` | `IMPLEMENTED_ON_FEATURE_BRANCH` (`feat/be-ai-tiers`) |
| **Decision** | `decision.{verdict, risk_score, calibrated_prob, confidence, abstain_reason, triggered_rules}` | `decision.py` (`final_verdict`, `build_contract_decision`) | `IMPLEMENTED_ON_FEATURE_BRANCH` (`feat/be-ai-tiers`) |
| **Review & Summary** | `evidence_summary.{summary_vi, evidence_bullets, recommended_action, prompt_injection_detected}`, `review.{status, analyst_note, reviewed_by, reviewed_at}` | `summary.py`, `storage.py`, `main.py`, `K2.1` UI | `IMPLEMENTED_ON_MAIN` (Review API) / `IMPLEMENTED_ON_FEATURE_BRANCH` (Summary & UI) |
| **Takedown & Roadmap** | `rdap_lookup`, `pdf_takedown_export`, `kit_cluster_id` *(Legacy)*, `conformal_output` *(Legacy)* | Spec D02 (`M4B` / Legacy Sentinel v1.4) | `PLANNED` / `NOT_SUPPORTED` |

---

## 3. Quy tắc An toàn & Tính Toàn vẹn Bằng chứng (Safety & Provenance Rules)

1. **Phân tách `OBSERVED` vs. `DERIVED` vs. `ANALYST_VERIFIED`:** Kết luận AI (`decision.verdict`, `risk_score`) là dữ liệu `DERIVED`, không bao giờ thay thế bằng chứng `OBSERVED` (`input_url`, `screenshot_url`, `sensitive_fields`, TLS/HTTP) và không bao giờ tự động phê duyệt hoặc gửi yêu cầu gỡ trang.
2. **Bắt buộc Human-in-the-Loop:** Mọi case mới luôn mang `review.status = "PENDING"`. Chỉ chuyên viên SecOps mới có quyền cập nhật sang `CONFIRMED_IMPOSTOR`, `MARKED_BENIGN`, hoặc `FOLLOW_UP` qua `PATCH /api/v1/cases/{case_id}/review`.
3. **Không tự động gửi báo cáo gỡ bỏ & Không bịa dữ liệu:** Tính năng xuất PDF/Email (`M4B`) đang ở trạng thái `PLANNED`; mọi dữ liệu thiếu (`rdap_lookup`, capture thất bại) phải khai báo rõ `NOT_COLLECTED` / `null`.

---

## 4. Danh mục Tài liệu Con trong D02

### 4.1 Bộ 6 Tài liệu Đặc tả Chi tiết (`evidence-pack-detail/` — Đã chuẩn hóa theo MVP)
1. [EVIDENCE_FIELD_DATA_DICTIONARY.md](evidence-pack-detail/EVIDENCE_FIELD_DATA_DICTIONARY.md) — Từ điển dữ liệu đầy đủ 37 trường bằng chứng khớp 100% `data/evidence_fields.csv` và `backend/app/schemas.py` (ý nghĩa nghiệp vụ, kiểu dữ liệu, API mapping, availability, missing-data behavior, privacy).
2. [EVIDENCE_SOURCE_MAPPING.md](evidence-pack-detail/EVIDENCE_SOURCE_MAPPING.md) — Ánh xạ 37 trường tới chính xác tệp nguồn, class/hàm trên `origin/main`, `origin/feat/be-ai-tiers`, `origin/feat/fe-k2-case-detail` vs. `PLANNED` / `NOT_SUPPORTED`, phân biệt `OBSERVED` vs. `DERIVED`.
3. [RECIPIENT_REQUIREMENTS.md](evidence-pack-detail/RECIPIENT_REQUIREMENTS.md) — Yêu cầu báo cáo phòng vệ thực tế cho các nhóm tiếp nhận (VNNIC, ICANN Registrars, Hosting Abuse Desk, MoMo SecOps), nguyên tắc human verification bắt buộc, giới hạn pháp lý và cấm gửi live takedown.
4. [PDF_REPORT_TEMPLATE.md](evidence-pack-detail/PDF_REPORT_TEMPLATE.md) — Mẫu bố cục biên bản PDF (`SPECIFICATION / TEMPLATE — PDF EXPORT PLANNED, NOT YET IMPLEMENTED IN MVP`) ánh xạ trực tiếp từ `ScanResult` + analyst review + uncertainty disclosure.
5. [EMAIL_DRAFT_TEMPLATE.md](evidence-pack-detail/EMAIL_DRAFT_TEMPLATE.md) — Mẫu thư nháp báo cáo phòng vệ (`SIMULATION_ONLY / HUMAN_APPROVAL_REQUIRED — NEVER AUTO-SEND`) kèm defanged URL và công khai dữ liệu còn thiếu.
6. [APPROVAL_GATE_SPEC.md](evidence-pack-detail/APPROVAL_GATE_SPEC.md) — Đặc tả Cổng Phê duyệt Human-in-the-Loop đồng bộ 100% với `ReviewStatusEnum` (`PENDING`, `CONFIRMED_IMPOSTOR`, `MARKED_BENIGN`, `FOLLOW_UP`), phân tách `K2.1` UI đã implement vs. `M4B` export đang `PLANNED`.

### 4.2 Bảng Dữ liệu & Schema Tham chiếu (`data/` & `schemas/`)
- [data/evidence_fields.csv](data/evidence_fields.csv) — Bảng máy đọc được gồm 37 trường bằng chứng chuẩn hóa MVP & roadmap.
- [schemas/README.md](schemas/README.md) — Hướng dẫn đối chiếu giữa MVP `ScanResult` (`backend/app/schemas.py`) và bộ schema tham chiếu `LEGACY / SENTINEL v1.4`.
- [schemas/evidence_pack.schema.json](schemas/evidence_pack.schema.json) — Draft JSON Schema (`LEGACY / SENTINEL v1.4` — giữ nguyên để đối chiếu lịch sử thiết kế `M4B`).
- Các tệp ví dụ hợp lệ theo `evidence_pack.schema.json` (tất cả đều `is_synthetic: true`, không sinh hash giả):
  - [schemas/examples/single_case.json](schemas/examples/single_case.json) — Kịch bản hồ sơ đơn lẻ (`SIMULATION_ONLY`).
  - [schemas/examples/incomplete_evidence.json](schemas/examples/incomplete_evidence.json) — Kịch bản thiếu bằng chứng thương hiệu (`ADDITIONAL_EVIDENCE_REQUIRED`).
  - [schemas/examples/rejected_case.json](schemas/examples/rejected_case.json) — Kịch bản bác bỏ False Positive (`REJECTED_FP`).
  - [schemas/examples/human_review_required.json](schemas/examples/human_review_required.json) — Kịch bản vùng bất định yêu cầu chuyên viên kiểm tra thủ công (`PENDING_HUMAN_REVIEW`, `NOT_SENT`).
  - [schemas/examples/kit_cluster.json](schemas/examples/kit_cluster.json) — **`LEGACY / NON-MVP`** (minh họa cụm Multi-URL SimHash `M3` thuộc kiến trúc cũ Sentinel v1.4; không triển khai trong MVP).

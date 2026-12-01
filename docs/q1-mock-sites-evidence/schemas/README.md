# Schemas Directory — Đối chiếu MVP `ScanResult` vs. Legacy Sentinel v1.4 Evidence Pack Schema

**Cập nhật:** 29/11/2026 | **Phạm vi:** Hướng dẫn sử dụng `evidence_pack.schema.json` và thư mục `examples/`

> [!NOTE]
> Thư mục này lưu giữ bộ JSON Schema nháp (`evidence_pack.schema.json`, phiên bản `1.0.0-draft`) được xây dựng ở giai đoạn thiết kế đầu tiên (**Sentinel v1.4 / ARCH-C**) nhằm phục vụ tham chiếu cấu trúc gói bằng chứng `M4B` trong tương lai.  
> **Nguồn chuẩn runtime duy nhất của MVP hiện tại là `backend/app/schemas.py` (`ScanResult`) và `shared/api_contract.json`.** Không xóa các tệp Legacy nhằm bảo toàn lịch sử đối chiếu Q1.

---

## 1. Bảng Ánh xạ Cấu trúc: MVP (`backend/app/schemas.py`) ↔ Legacy (`evidence_pack.schema.json`)

| Khối trong `evidence_pack.schema.json` (`LEGACY v1.4`) | Tương đương trong MVP (`backend/app/schemas.py`) | Trạng thái trong MVP |
| :--- | :--- | :---: |
| `case_identity` (`case_id`, `source_type`, `first_seen_at`) | `case_id`, `source`, `scanned_at` | `IMPLEMENTED_ON_MAIN` |
| `url_and_network` (`raw_url`, `final_url`, `redirect_chain`, `http_status_code`, `fetch_status`, `tls_observations`) | `input_url`, `capture.{status, final_url, redirect_chain, http_status, tls_valid, tls_issuer, screenshot_url, capture_ms}` | `IMPLEMENTED_ON_MAIN` |
| `detection_m1` (`url_risk_score`, `routing_decision`) | `signals.layer1_lexical.{registered_domain, is_allowlisted, matched_brand_lexical, baseline_score, baseline_verdict, ...}` | `IMPLEMENTED_ON_MAIN` |
| `detection_m2` (`m2_verdict`, `m2_risk_score`, `conformal_output`) | `signals.layer2_visual.*` + `signals.layer3_intention.*` + `decision.{verdict, risk_score, calibrated_prob, confidence, abstain_reason}` *(không dùng `conformal_output`)* | `IMPLEMENTED_ON_FEATURE_BRANCH` (`feat/be-ai-tiers`) |
| `kit_clustering_m3` (`kit_cluster_id`, `simhash_64`, `cluster_members`) | *(Không có trong MVP)* | `NOT_SUPPORTED` (`LEGACY / NON-MVP`) |
| `brand_attribution_m4a` (`target_brand`, `brand_confidence_score`) | `signals.layer2_visual.{detected_brand, visual_similarity, brand_domain_mismatch, matched_reference}` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| `rdap_infrastructure` (`registrar_name`, `asn`, `abuse_contact_reference`) | *(Không có trong MVP)* | `PLANNED` (`M4B`) |
| `evidence_integrity` (`artifacts`, `screenshot_availability`) | `evidence_summary.sha256_hash`, `capture.screenshot_url` | `IMPLEMENTED_ON_MAIN` |
| `technical_summary` (`summary_text_vi`) | `evidence_summary.{summary_vi, evidence_bullets, recommended_action, prompt_injection_detected}` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| `human_review` (`review_status`, `analyst_decision`, `approval_status`) | `review.{status, analyst_note, reviewed_by, reviewed_at}` với enum `PENDING`, `CONFIRMED_IMPOSTOR`, `MARKED_BENIGN`, `FOLLOW_UP` | `IMPLEMENTED_ON_MAIN` (API) & `feat/fe-k2-case-detail` (UI) |
| `packet_metadata` (`packet_id`, `target_recipient_type`, `submission_status`) | *(Chưa có trong MVP — đặc tả ở `PDF_REPORT_TEMPLATE.md` & `EMAIL_DRAFT_TEMPLATE.md`)* | `PLANNED` (`M4B`) |

---

## 2. Danh mục Tệp Ví dụ trong `examples/` (Đã kiểm chứng hợp lệ `Draft 2020-12`)

Tất cả các tệp JSON dưới đây đều đã kiểm tra cú pháp JSON và xác thực `0` lỗi với `evidence_pack.schema.json`, sử dụng `is_synthetic: true`, không chứa hash runtime giả (`artifact_hash: null`), và khóa `submission_status` ở `NOT_SENT` / `SIMULATION_ONLY`:

| Tệp ví dụ | Kịch bản minh họa | Trạng thái Áp dụng |
| :--- | :--- | :---: |
| [single_case.json](examples/single_case.json) | Hồ sơ đơn lẻ mô phỏng chờ phê duyệt (`PENDING_HUMAN_REVIEW`, `SIMULATION_ONLY`) | `LEGACY SCHEMA EXAMPLE` |
| [incomplete_evidence.json](examples/incomplete_evidence.json) | Hồ sơ thiếu tín hiệu thương hiệu văn bản (`ADDITIONAL_EVIDENCE_REQUIRED`, `NOT_SENT`) | `LEGACY SCHEMA EXAMPLE` |
| [rejected_case.json](examples/rejected_case.json) | Hồ sơ False Positive (đối tác bán lẻ hợp pháp) bị bác bỏ (`REJECTED_FP`, `NOT_SENT`) | `LEGACY SCHEMA EXAMPLE` |
| [human_review_required.json](examples/human_review_required.json) | Hồ sơ vùng bất định (tương ứng `ABSTAIN_NEEDS_REVIEW` / `FOLLOW_UP` trong MVP) yêu cầu chuyên viên kiểm tra thủ công (`PENDING_HUMAN_REVIEW`, `NOT_SENT`) | `LEGACY SCHEMA EXAMPLE` |
| [kit_cluster.json](examples/kit_cluster.json) | Cụm Multi-URL Phishing Kit 64-bit SimHash (`M3`) | **`LEGACY / NON-MVP`** *(Không triển khai trong MVP)* |

# D02 — TÀI LIỆU ĐẶC TẢ EVIDENCE FIELDS & EVIDENCE PACK (ĐÃ ĐỐI CHIẾU VỚI `schemas.py`)

**Phiên bản:** `2.0.0-aligned` | **Cập nhật:** 29/11/2026 | **Nguồn tham chiếu code:** `backend/app/schemas.py`, `shared/api_contract.json`, `feat/be-ai-tiers`

---

## 1. Phạm vi Thực tế của Evidence Pack trong MVP
- **Đã có trong Backend API (`main` & `feat/be-ai-tiers`):** `ScanResponse` trả về đầy đủ `case_id`, `source`, `scanned_at`, `input_url`, `display_url`, `capture` (screenshot `1280x720`, redirect, TLS), `signals` (`layer1_lexical`, `layer2_visual` kèm `logo_bbox`, `layer3_intention` kèm `form_bbox`), `risk_score`, `verdict`, `summary`, `review_status`, `sha256_hash`.
- **Đã có trên UI (`feat/fe-k2-case-detail`):** Side-by-side Visual Evidence Viewer, Bounding Box overlay, AI Tier Breakdown, Human Review (`CONFIRMED_IMPOSTOR` / `MARKED_BENIGN` / `FOLLOW_UP`).
- **Mới ở mức Specification (`PLANNED` / `RESEARCH_ROADMAP`):** Export PDF/JSON/Email Takedown Pack (`M4B`), RDAP/ASN lookup, SimHash Kit Clustering (`M3` — `kit_cluster_id`, `simhash_64`), Conformal Bounds (`conformal_output`). **Không** yêu cầu Nam/Kiệt code thêm các trường roadmap này cho Q1.

## 2. Mapping Evidence Fields theo Kiến trúc Thực tế (Chi tiết xem `data/evidence_fields.csv`)

| Nhóm | Trường thực tế (`schemas.py` / `api_contract.json`) | Thành phần nguồn | Trạng thái triển khai |
| :--- | :--- | :--- | :---: |
| **Case Info** | `case_id`, `source`, `scanned_at`, `input_url`, `display_url`, `sha256_hash` | `scan_service.py`, `storage.py` | `IMPLEMENTED_ON_MAIN` |
| **Capture / Technical** | `capture.status`, `capture.final_url`, `capture.redirect_chain`, `capture.http_status`, `capture.tls_valid`, `capture.tls_issuer`, `capture.screenshot_url`, `capture.capture_ms` | `SafeSandboxScanner` (`sandbox.py`) | `IMPLEMENTED_ON_MAIN` |
| **Tier 1 (Lexical)** | `signals.layer1_lexical.{registered_domain, is_allowlisted, matched_brand_lexical, typosquat_similarity, homograph_detected, suspicious_keywords, suspicious_tld, baseline_score, baseline_verdict}` | `Tier1Analyzer` (`baseline.py`) | `IMPLEMENTED_ON_MAIN` |
| **Tier 2 (Visual)** | `signals.layer2_visual.{detected_brand, visual_similarity, brand_domain_mismatch, matched_reference, logo_bbox, visual_latency_ms}` | `VisualMatcher` (`visual_matcher.py`) | `IMPLEMENTED_ON_FEATURE_BRANCH` (`feat/be-ai-tiers`) |
| **Tier 3 (Intention)** | `signals.layer3_intention.{has_credential_form, sensitive_fields, external_form_action, urgency_cues, intention_score, form_bbox}` | `IntentionAnalyzer` (`intention.py`) | `IMPLEMENTED_ON_FEATURE_BRANCH` (`feat/be-ai-tiers`) |
| **Decision** | `risk_score`, `verdict` (`IMPOSTOR_SUSPECTED` / `ABSTAIN_NEEDS_REVIEW` / `BENIGN`), `decision_rationale` / `abstain_reason` | `decision.py` (`final_verdict`) | `IMPLEMENTED_ON_FEATURE_BRANCH` (`feat/be-ai-tiers`) |
| **Review & Summary** | `summary`, `review_status` (`PENDING` / `CONFIRMED_IMPOSTOR` / `MARKED_BENIGN` / `FOLLOW_UP`), `analyst_note`, `reviewed_by`, `reviewed_at` | `summary.py`, `storage.py`, `K2.1` UI | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| **Takedown & Roadmap** | `pdf_export`, `email_draft`, `rdap_lookup`, `kit_cluster_id`, `simhash_64`, `conformal_output` | Spec Q1 (`M3`/`M4B`) | `PLANNED` / `NOT_SUPPORTED` |

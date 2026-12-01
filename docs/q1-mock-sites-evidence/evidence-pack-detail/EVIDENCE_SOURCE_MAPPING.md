# Evidence Source Mapping — Ánh xạ 37 Trường Bằng chứng với Codebase Thực tế

**Phiên bản:** `2.0.0-aligned` | **Cập nhật:** 29/11/2026  
**Đối chiếu trực tiếp từ Git:** `origin/main`, `origin/feat/be-ai-tiers`, `origin/feat/fe-k2-case-detail`  
**Mục tiêu:** Xác định chính xác **tệp nguồn, class/hàm sinh dữ liệu, nhánh Git, phân loại tính chất bằng chứng (`OBSERVED` / `DERIVED` / `ANALYST_VERIFIED` / `NOT_COLLECTED`)**, và trạng thái triển khai cho toàn bộ 37 trường trong `data/evidence_fields.csv`.

---

## 1. Quy ước Phân loại Bằng chứng (Evidence Provenance)

| Phân loại | Định nghĩa | Quy tắc sử dụng trong Hồ sơ |
| :--- | :--- | :--- |
| **`OBSERVED`** | Dữ liệu quan sát trực tiếp từ URL, HTTP response, TLS handshake, ảnh chụp sandbox `1280x720`, hoặc cấu trúc DOM tĩnh. | Là bằng chứng nền tảng bắt buộc cho mọi kết luận và báo cáo phòng vệ. |
| **`DERIVED`** | Điểm số, nhãn dự đoán, độ tương đồng cosine, tọa độ AI, hoặc văn bản tóm tắt do mô hình/luật sinh ra từ dữ liệu `OBSERVED`. | Chỉ dùng hỗ trợ phân loại (triage) và giải thích; **không thay thế** bằng chứng `OBSERVED` và **không tự động** kích hoạt gỡ bỏ. |
| **`ANALYST_VERIFIED`** | Trạng thái phê duyệt, ghi chú và dấu vết xác minh do chuyên viên SecOps nhập qua giao diện Human-in-the-Loop. | Bắt buộc phải có trước khi chuyển sang bước xuất báo cáo phòng vệ (`M4B`). |
| **`NOT_COLLECTED`** | Trường chưa được triển khai (`PLANNED`) hoặc không thuộc kiến trúc MVP (`NOT_SUPPORTED`). | Bắt buộc hiển thị rõ trạng thái thiếu/không áp dụng; **cấm** bịa dữ liệu giả. |

---

## 2. Bảng Ánh xạ 37 Trường Bằng chứng (`data/evidence_fields.csv` ↔ Codebase)

| # | `field_name` (`evidence_fields.csv`) | `ScanResult` Path (`schemas.py`) | Provenance | Tệp nguồn & Class / Hàm thực tế | Nhánh triển khai | Implementation Status |
| :-: | :--- | :--- | :---: | :--- | :--- | :---: |
| 1 | `case_id` | `case_id` | `OBSERVED` | `backend/app/services/scan_service.py` (`ScanService`) & `backend/app/storage.py` (`CaseStore`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 2 | `source` | `source` | `OBSERVED` | `backend/app/schemas.py` (`ScanRequest`, `SourceEnum`) & `backend/app/main.py` (`scan()`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 3 | `scanned_at` | `scanned_at` | `OBSERVED` | `backend/app/services/scan_service.py` (`ScanService`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 4 | `input_url` | `input_url` | `OBSERVED` | `backend/app/services/url_guard.py` (`sanitize_url()`, `UrlGuard`) & `backend/app/main.py` (`scan()`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 5 | `display_url` | *(FE helper; fallback `input_url`)* | `DERIVED` | `frontend/src/lib/types.ts` & `frontend/src/app/cases/[id]/page.tsx` (`shared/api_contract.json`) | `origin/main` / `origin/feat/fe-k2-case-detail` | `IMPLEMENTED_ON_MAIN` |
| 6 | `sha256_hash` | `evidence_summary.sha256_hash` | `DERIVED` | `backend/app/services/scan_service.py` (`compute_canonical_sha256()`) & `backend/app/storage.py` (`CaseStore`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 7 | `capture.status` | `capture.status` | `OBSERVED` | `backend/app/services/sandbox.py` (`BrowserManager`, `SandboxCapture`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 8 | `capture.final_url` | `capture.final_url` | `OBSERVED` | `backend/app/services/sandbox.py` (`BrowserManager`, `SandboxCapture`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 9 | `capture.redirect_chain` | `capture.redirect_chain` | `OBSERVED` | `backend/app/services/sandbox.py` (`_dedupe_chain()`, `SandboxCapture`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 10 | `capture.http_status` | `capture.http_status` | `OBSERVED` | `backend/app/services/sandbox.py` (`BrowserManager`, `SandboxCapture`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 11 | `capture.tls_valid` | `capture.tls_valid` | `OBSERVED` | `backend/app/services/tls_probe.py` (`probe_tls()`) & `backend/app/services/sandbox.py` | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 12 | `capture.tls_issuer` | `capture.tls_issuer` | `OBSERVED` | `backend/app/services/tls_probe.py` (`probe_tls()`, `_first_name()`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 13 | `capture.screenshot_url` | `capture.screenshot_url` | `OBSERVED` | `backend/app/services/sandbox.py` (`BrowserManager`), `backend/app/storage.py` (`CaseStore`), `backend/app/main.py` (`get_screenshot()`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 14 | `signals.layer1_lexical.registered_domain` | `signals.layer1_lexical.registered_domain` | `OBSERVED` | `backend/app/services/baseline.py` (`registrable_domain()`, `Tier1Analyzer`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 15 | `signals.layer1_lexical.is_allowlisted` | `signals.layer1_lexical.is_allowlisted` | `DERIVED` | `backend/app/services/baseline.py` (`Tier1Analyzer`) đối chiếu `backend/app/data/brands.json` | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 16 | `signals.layer1_lexical.matched_brand_lexical` | `signals.layer1_lexical.matched_brand_lexical` | `DERIVED` | `backend/app/services/baseline.py` (`Tier1Analyzer`) & `scan_service.py` (`_map_layer1()`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 17 | `signals.layer1_lexical.baseline_score` | `signals.layer1_lexical.baseline_score` | `DERIVED` | `backend/app/services/baseline.py` (`Tier1Analyzer`) & `scan_service.py` (`_map_layer1()`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 18 | `signals.layer1_lexical.baseline_verdict` | `signals.layer1_lexical.baseline_verdict` | `DERIVED` | `backend/app/services/baseline.py` (`Tier1Analyzer`) & `scan_service.py` (`_map_layer1()`) | `origin/main` | `IMPLEMENTED_ON_MAIN` |
| 19 | `signals.layer2_visual.detected_brand` | `signals.layer2_visual.detected_brand` | `DERIVED` | `backend/app/services/visual_matcher.py` (`VisualMatcher`) & `scan_service.py` (`_map_layer2()`) | `origin/feat/be-ai-tiers` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| 20 | `signals.layer2_visual.visual_similarity` | `signals.layer2_visual.visual_similarity` | `DERIVED` | `backend/app/services/visual_matcher.py` (`VisualMatcher`, `_similarity_score()`) | `origin/feat/be-ai-tiers` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| 21 | `signals.layer2_visual.brand_domain_mismatch` | `signals.layer2_visual.brand_domain_mismatch` | `DERIVED` | `backend/app/services/visual_matcher.py` (`VisualMatcher`) & `scan_service.py` (`_map_layer2()`) | `origin/feat/be-ai-tiers` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| 22 | `signals.layer2_visual.matched_reference` | `signals.layer2_visual.matched_reference` | `DERIVED` | `backend/app/services/visual_matcher.py` (`VisualMatcher`) + `backend/app/data/reference_brands/*.png` | `origin/feat/be-ai-tiers` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| 23 | `signals.layer2_visual.logo_bbox` | `signals.layer2_visual.logo_bbox` | `DERIVED` | `backend/app/services/visual_matcher.py` (`VisualMatcher`) & `scan_service.py` (`_normalize_bbox()`); hiển thị tại `frontend/src/components/cases/visual-evidence-viewer.tsx` | `origin/feat/be-ai-tiers` & `origin/feat/fe-k2-case-detail` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| 24 | `signals.layer3_intention.has_credential_form` | `signals.layer3_intention.has_credential_form` | `OBSERVED` / `DERIVED` | `backend/app/services/dom_extract.js` + `backend/app/services/intention.py` (`IntentionAnalyzer`) | `origin/feat/be-ai-tiers` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| 25 | `signals.layer3_intention.sensitive_fields` | `signals.layer3_intention.sensitive_fields` | `OBSERVED` | `backend/app/services/dom_extract.js` + `backend/app/services/intention.py` (`IntentionAnalyzer`, `_field_blob()`) | `origin/feat/be-ai-tiers` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| 26 | `signals.layer3_intention.urgency_cues` | `signals.layer3_intention.urgency_cues` | `OBSERVED` | `backend/app/services/dom_extract.js` + `backend/app/services/intention.py` (`IntentionAnalyzer`) | `origin/feat/be-ai-tiers` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| 27 | `signals.layer3_intention.intention_score` | `signals.layer3_intention.intention_score` | `DERIVED` | `backend/app/services/intention.py` (`IntentionAnalyzer`) | `origin/feat/be-ai-tiers` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| 28 | `signals.layer3_intention.form_bbox` | `signals.layer3_intention.form_bbox` | `OBSERVED` / `DERIVED` | `backend/app/services/dom_extract.js` + `backend/app/services/intention.py` (`IntentionAnalyzer`) & `scan_service.py` (`_normalize_bbox()`); hiển thị tại `visual-evidence-viewer.tsx` | `origin/feat/be-ai-tiers` & `origin/feat/fe-k2-case-detail` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| 29 | `risk_score` | `decision.risk_score` | `DERIVED` | `backend/app/services/decision.py` (`final_verdict()`, `build_contract_decision()`) | `origin/feat/be-ai-tiers` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| 30 | `verdict` | `decision.verdict` | `DERIVED` | `backend/app/services/decision.py` (`map_verdict()`, `final_verdict()`, `build_contract_decision()`) | `origin/feat/be-ai-tiers` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| 31 | `summary` | `evidence_summary.summary_vi` | `DERIVED` | `backend/app/services/summary.py` (`SummaryGenerator`, `_facts_block()`) | `origin/feat/be-ai-tiers` | `IMPLEMENTED_ON_FEATURE_BRANCH` |
| 32 | `review_status` | `review.status` | `ANALYST_VERIFIED` | `backend/app/main.py` (`review_case()`), `backend/app/storage.py` (`CaseStore`), UI `frontend/src/app/cases/[id]/page.tsx` & `frontend/src/lib/api.ts` | `origin/main` (API) & `origin/feat/fe-k2-case-detail` (UI) | `IMPLEMENTED_ON_MAIN` |
| 33 | `analyst_note` | `review.analyst_note` | `ANALYST_VERIFIED` | `backend/app/schemas.py` (`ReviewRequest`), `backend/app/main.py` (`review_case()`), `frontend/src/app/cases/[id]/page.tsx` | `origin/main` (API) & `origin/feat/fe-k2-case-detail` (UI) | `IMPLEMENTED_ON_MAIN` |
| 34 | `rdap_lookup` | *(Không có trong MVP)* | `NOT_COLLECTED` | Chưa có code — Đặc tả cho `M4B` trong `D02_EVIDENCE_PACK_SPECIFICATION.md` | *(Roadmap)* | `PLANNED` |
| 35 | `pdf_takedown_export` | *(Không có trong MVP)* | `NOT_COLLECTED` | Chưa có code — Template đặc tả tại `PDF_REPORT_TEMPLATE.md` & `EMAIL_DRAFT_TEMPLATE.md` | *(Roadmap)* | `PLANNED` |
| 36 | `kit_cluster_id` | *(Không có trong MVP)* | `NOT_COLLECTED` | Kiến trúc cũ Sentinel v1.4 `M3` (SimHash 64-bit) — không tồn tại trong MVP | *(Legacy)* | `NOT_SUPPORTED` |
| 37 | `conformal_output` | *(Không có trong MVP)* | `NOT_COLLECTED` | Kiến trúc cũ Sentinel v1.4 `M2` (Online ACI) — thay bằng Abstain Gate tại `decision.py` | *(Legacy)* | `NOT_SUPPORTED` |

---

## 3. Tóm tắt Phân tách theo Nhánh Git (Branch Readiness Matrix)

| Nhánh / Trạng thái | Thành phần chính | Số trường trong `evidence_fields.csv` |
| :--- | :--- | :---: |
| **`origin/main`** (`IMPLEMENTED_ON_MAIN`) | `main.py`, `schemas.py`, `storage.py`, `url_guard.py`, `sandbox.py`, `tls_probe.py`, `baseline.py`, `scan_service.py` (Tier 1 + Sandbox + Review API) | **20** |
| **`origin/feat/be-ai-tiers` + `origin/feat/fe-k2-case-detail`** (`IMPLEMENTED_ON_FEATURE_BRANCH`) | `visual_matcher.py` (SigLIP 2), `intention.py` (DOM Intention), `decision.py` (3-Tier Fusion + Abstain), `summary.py` (Grounded VI Summary), `visual-evidence-viewer.tsx`, `ai-tier-breakdown.tsx`, `cases/[id]/page.tsx` | **13** |
| **Roadmap `M4B`** (`PLANNED`) | `rdap_lookup`, `pdf_takedown_export` (PDF/Email Export — chưa implement) | **2** |
| **Legacy Sentinel v1.4** (`NOT_SUPPORTED`) | `kit_cluster_id`, `conformal_output` | **2** |
| **Tổng cộng** | | **37** |

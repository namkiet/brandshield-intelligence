# Evidence Field Data Dictionary — Từ điển Dữ liệu 37 Trường Bằng chứng (MVP-Aligned)

**Phiên bản:** `2.0.0-aligned` | **Cập nhật:** 29/11/2026  
**Nguồn chuẩn đối chiếu:** `backend/app/schemas.py` (`ScanResult`), `shared/api_contract.json`, `docs/q1-mock-sites-evidence/data/evidence_fields.csv`  
**Trạng thái:** Tài liệu chuẩn hóa khớp 100% với 37 trường trong `data/evidence_fields.csv` và kiến trúc **BrandShield Intelligence Multi-Modal 3-Tier MVP**.

> [!IMPORTANT]
> - Tài liệu này **không tự bịa** các trường runtime không tồn tại trong codebase.
> - Mọi trường thuộc roadmap (`PLANNED`) hoặc kiến trúc cũ Sentinel v1.4 (`NOT_SUPPORTED`) đều được đánh dấu rõ ràng và giữ giá trị `null` / `NOT_COLLECTED` trong MVP.
> - Trên nhánh `origin/feat/be-ai-tiers`, `CaptureInfo` có thêm 3 trường mở rộng (`dialogs`, `opened_pages`, `qr_codes`) và `Layer3Intention` có thêm 4 trường mở rộng (`has_modal`, `modal_credential_form`, `qr_present`, `qr_urls`); các trường này thuộc phần mở rộng của nhánh AI Tiers (xem ghi chú cuối tài liệu).

---

## 1. Quy ước Trạng thái & Tính sẵn sàng

| Thuộc tính | Giá trị hợp lệ | Ý nghĩa |
| :--- | :--- | :--- |
| **Implementation Status** | `IMPLEMENTED_ON_MAIN` | Đã có trong `origin/main` (`schemas.py`, `main.py`, `storage.py`, `sandbox.py`, `baseline.py`). |
| | `IMPLEMENTED_ON_FEATURE_BRANCH` | Đã có trong `origin/feat/be-ai-tiers` (`visual_matcher.py`, `intention.py`, `decision.py`, `summary.py`) hoặc `origin/feat/fe-k2-case-detail`. |
| | `PLANNED` | Chỉ mới ở mức đặc tả tài liệu D02 cho giai đoạn sau (`M4B`); **chưa implement** trong MVP. |
| | `NOT_SUPPORTED` | Trường thuộc kiến trúc cũ Sentinel v1.4 (`M2` Conformal / `M3` SimHash Kit); **không triển khai** trong MVP. |
| **Availability** | `AVAILABLE` | Có thể thu thập/tính toán trong pipeline MVP khi nhánh tương ứng hoạt động. |
| | `NOT_COLLECTED` | Chưa thu thập hoặc không hỗ trợ trong MVP. |

---

## 2. Từ điển Chi tiết 37 Trường Bằng chứng (Khớp `data/evidence_fields.csv`)

### Nhóm 1 — Case Identity & Integrity (6 trường)

| # | `field_name` (`evidence_fields.csv`) | `ScanResult` API Path (`schemas.py`) | Ý nghĩa nghiệp vụ | Kiểu dữ liệu | Thành phần nguồn | Bắt buộc | Availability | Missing-Data Behavior | Implementation Status | Ví dụ an toàn (Synthetic/Demo) | Lưu ý Quyền riêng tư (Privacy) |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: | :-: | :--- | :---: | :--- | :--- |
| 1 | `case_id` | `case_id` | Mã định danh duy nhất của vụ việc quét URL | `string` | `scan_service.py` / Supabase | Required | `AVAILABLE` | Never null (sinh tự động khi tạo case) | `IMPLEMENTED_ON_MAIN` | `"case_20261127_001"` | Không chứa PII; dùng làm khóa đối chiếu hồ sơ. |
| 2 | `source` | `source` | Kênh tiếp nhận URL (`QUICK_CHECK`, `CT_LOGS`, `CSKH_REPORT`, `QR_GATEWAY`, `THREAT_INTEL`) | `string (enum)` | `ScanRequest` / `schemas.py` | Required | `AVAILABLE` | Default `"QUICK_CHECK"` | `IMPLEMENTED_ON_MAIN` | `"QUICK_CHECK"` | Chỉ ghi nhận tên kênh, không lưu thông tin định danh người báo cáo. |
| 3 | `scanned_at` | `scanned_at` | Thời điểm hoàn tất quét URL chuẩn ISO-8601 | `string (date-time)` | `scan_service.py` | Required | `AVAILABLE` | Never null | `IMPLEMENTED_ON_MAIN` | `"2026-11-27T11:30:00+07:00"` | Chỉ là dấu thời gian hệ thống; không nhầm với ngày đăng ký tên miền. |
| 4 | `input_url` | `input_url` | URL gốc đưa vào quét sau khi đã loại bỏ query chứa PII/token nhạy cảm | `string (uri)` | `sanitize_url()` / `url_guard.py` / `main.py` | Required | `AVAILABLE` | Never null | `IMPLEMENTED_ON_MAIN` | `"https://namkiet.github.io/brandshield-intelligence/case-1-momo-otp-impostor/"` | Bắt buộc chạy `sanitize_url()` trước khi lưu để tránh rò rỉ token/email/SĐT trong query string. |
| 5 | `display_url` | *(Frontend mapping; fallback `input_url`)* | URL hiển thị rút gọn/đã chuẩn hóa trên giao diện SecOps | `string` | Frontend / `api_contract.json` | Optional | `AVAILABLE` | Fallback to `input_url` | `IMPLEMENTED_ON_MAIN` | `"namkiet.github.io/.../case-1-momo-otp-impostor/"` | Không hiển thị raw credentials hoặc query PII; luôn defang khi xuất báo cáo ngoài. |
| 6 | `sha256_hash` | `evidence_summary.sha256_hash` | Mã băm SHA-256 toàn vẹn của gói kết quả phân tích canonical | `string (hex)` | `compute_canonical_sha256()` / `scan_service.py` / `storage.py` | Required | `AVAILABLE` | Never null (luôn tính trên payload thật) | `IMPLEMENTED_ON_MAIN` | `"<computed_sha256_at_runtime>"` *(không tự bịa hash giả cho fixture chưa chạy)* | Chỉ là hàm băm một chiều (integrity digest), không chứa dữ liệu thô. |

### Nhóm 2 — Capture & Technical Observations (7 trường)

| # | `field_name` (`evidence_fields.csv`) | `ScanResult` API Path (`schemas.py`) | Ý nghĩa nghiệp vụ | Kiểu dữ liệu | Thành phần nguồn | Bắt buộc | Availability | Missing-Data Behavior | Implementation Status | Ví dụ an toàn (Synthetic/Demo) | Lưu ý Quyền riêng tư (Privacy) |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: | :-: | :--- | :---: | :--- | :--- |
| 7 | `capture.status` | `capture.status` | Trạng thái chụp trang trong sandbox (`OK`, `BLOCKED_SSRF`, `TIMEOUT`, `UNREACHABLE`) | `string (enum)` | `SafeSandboxScanner` (`sandbox.py`) | Required | `AVAILABLE` | Never null | `IMPLEMENTED_ON_MAIN` | `"OK"` | Không lộ địa chỉ IP nội bộ khi trả `BLOCKED_SSRF`. |
| 8 | `capture.final_url` | `capture.final_url` | URL đích cuối cùng sau khi đi qua chuỗi chuyển hướng HTTP | `string` | `SafeSandboxScanner` (`sandbox.py`) | Optional | `AVAILABLE` | `null` if capture failed | `IMPLEMENTED_ON_MAIN` | `"https://namkiet.github.io/brandshield-intelligence/case-1-momo-otp-impostor/"` | Sanitize query params tương tự `input_url`. |
| 9 | `capture.redirect_chain` | `capture.redirect_chain` | Danh sách tuần tự các URL trong chuỗi chuyển hướng HTTP | `array[string]` | `SafeSandboxScanner` (`sandbox.py`) | Optional | `AVAILABLE` | `[]` (Empty array) | `IMPLEMENTED_ON_MAIN` | `["https://namkiet.github.io/brandshield-intelligence/case-1-momo-otp-impostor/"]` | Loại bỏ tracking token chứa PII nếu có trong hop trung gian. |
| 10 | `capture.http_status` | `capture.http_status` | Mã trạng thái HTTP phản hồi ở đích cuối | `integer` | `SafeSandboxScanner` (`sandbox.py`) | Optional | `AVAILABLE` | `null` if unreachable | `IMPLEMENTED_ON_MAIN` | `200` | Không có rủi ro PII. |
| 11 | `capture.tls_valid` | `capture.tls_valid` | Cho biết chứng chỉ TLS của đích cuối có hợp lệ hay không | `boolean` | `probe_tls()` (`tls_probe.py`) / `sandbox.py` | Required | `AVAILABLE` | `false` if HTTP/error | `IMPLEMENTED_ON_MAIN` | `true` | Chỉ lưu trạng thái boolean; không lưu private key/session secret. |
| 12 | `capture.tls_issuer` | `capture.tls_issuer` | Tên đơn vị cấp phát chứng chỉ TLS (CA Issuer) | `string` | `probe_tls()` (`tls_probe.py`) / `sandbox.py` | Optional | `AVAILABLE` | `null` if unavailable | `IMPLEMENTED_ON_MAIN` | `"DigiCert Global G2 TLS RSA SHA256 2020 CA1"` | Thông tin chứng chỉ công khai. |
| 13 | `capture.screenshot_url` | `capture.screenshot_url` | Đường dẫn ảnh chụp viewport `1280x720` lưu trên Supabase Storage / Backend | `string (uri)` | `SafeSandboxScanner` / `storage.py` | Optional | `AVAILABLE` | `null` if capture failed | `IMPLEMENTED_ON_MAIN` | `"/api/v1/cases/case_20261127_001/screenshot"` | Chụp bằng phiên trình duyệt sạch không đăng nhập (stateless, no cookies) để tránh chụp nhầm dữ liệu người dùng. |

### Nhóm 3 — Tier 1 Lexical Signals (5 trường)

| # | `field_name` (`evidence_fields.csv`) | `ScanResult` API Path (`schemas.py`) | Ý nghĩa nghiệp vụ | Kiểu dữ liệu | Thành phần nguồn | Bắt buộc | Availability | Missing-Data Behavior | Implementation Status | Ví dụ an toàn (Synthetic/Demo) | Lưu ý Quyền riêng tư (Privacy) |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: | :-: | :--- | :---: | :--- | :--- |
| 14 | `signals.layer1_lexical.registered_domain` | `signals.layer1_lexical.registered_domain` | Tên miền gốc (`eTLD+1`) tách theo chuẩn Public Suffix List | `string` | `Tier1Analyzer` (`baseline.py`) | Optional | `AVAILABLE` | `null` if invalid URL | `IMPLEMENTED_ON_MAIN` | `"namkiet.github.io"` | Chỉ chứa phần tên miền, không chứa path/query. |
| 15 | `signals.layer1_lexical.is_allowlisted` | `signals.layer1_lexical.is_allowlisted` | Tên miền có nằm trong `official_domains` của `brands.json` không | `boolean` | `Tier1Analyzer` (`baseline.py`) | Required | `AVAILABLE` | `false` | `IMPLEMENTED_ON_MAIN` | `false` | Dựa trên từ điển thương hiệu công khai. |
| 16 | `signals.layer1_lexical.matched_brand_lexical` | `signals.layer1_lexical.matched_brand_lexical` | Tên thương hiệu khớp từ khóa/typosquat ở Tầng 1 | `string` | `Tier1Analyzer` (`baseline.py`) | Optional | `AVAILABLE` | `null` if no match | `IMPLEMENTED_ON_MAIN` | `"MoMo"` hoặc `null` | Không có rủi ro PII. |
| 17 | `signals.layer1_lexical.baseline_score` | `signals.layer1_lexical.baseline_score` | Điểm rủi ro Tầng 1 (Baseline Lexical) | `number` | `Tier1Analyzer` (`baseline.py`) | Required | `AVAILABLE` | `0.0` | `IMPLEMENTED_ON_MAIN` | `0.22` *(chuẩn hóa 0..1 trong `api_contract.json`; thang 0..100 trong CSV spec)* | Chỉ số suy diễn (`DERIVED`), không dùng đơn lẻ làm bằng chứng pháp lý. |
| 18 | `signals.layer1_lexical.baseline_verdict` | `signals.layer1_lexical.baseline_verdict` | Nhãn dự đoán riêng của Baseline Tầng 1 (`IMPOSTOR_SUSPECTED`, `ABSTAIN_NEEDS_REVIEW`, `BENIGN`) | `string (enum)` | `Tier1Analyzer` (`baseline.py`) | Required | `AVAILABLE` | `"BENIGN"` | `IMPLEMENTED_ON_MAIN` | `"BENIGN"` | Nhãn suy diễn (`DERIVED`), dùng để đối sánh với quyết định 3 tầng. |

### Nhóm 4 — Tier 2 Visual Signals (5 trường)

| # | `field_name` (`evidence_fields.csv`) | `ScanResult` API Path (`schemas.py`) | Ý nghĩa nghiệp vụ | Kiểu dữ liệu | Thành phần nguồn | Bắt buộc | Availability | Missing-Data Behavior | Implementation Status | Ví dụ an toàn (Synthetic/Demo) | Lưu ý Quyền riêng tư (Privacy) |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: | :-: | :--- | :---: | :--- | :--- |
| 19 | `signals.layer2_visual.detected_brand` | `signals.layer2_visual.detected_brand` | Thương hiệu nhận diện được qua đối sánh logo SigLIP 2 ONNX | `string` | `VisualMatcher` (`visual_matcher.py`) | Optional | `AVAILABLE` | `null` if no match / disabled | `IMPLEMENTED_ON_FEATURE_BRANCH` | `"MoMo"` | Chỉ đối chiếu với tập logo chính thức trong `reference_brands/`. |
| 20 | `signals.layer2_visual.visual_similarity` | `signals.layer2_visual.visual_similarity` | Độ tương đồng cosine SigLIP 2 trong khoảng `[0.0, 1.0]` | `number` | `VisualMatcher` (`visual_matcher.py`) | Required | `AVAILABLE` | `0.0` | `IMPLEMENTED_ON_FEATURE_BRANCH` | `0.92` | Chỉ số suy diễn (`DERIVED`), không chứa dữ liệu cá nhân. |
| 21 | `signals.layer2_visual.brand_domain_mismatch` | `signals.layer2_visual.brand_domain_mismatch` | Cờ báo logo khớp thương hiệu nhưng tên miền không nằm trong Allowlist chính chủ | `boolean` | `VisualMatcher` (`visual_matcher.py`) | Required | `AVAILABLE` | `false` | `IMPLEMENTED_ON_FEATURE_BRANCH` | `true` | Cờ suy diễn (`DERIVED`); cần kiểm chứng bối cảnh (bài báo/đối tác) ở Tầng 3. |
| 22 | `signals.layer2_visual.matched_reference` | `signals.layer2_visual.matched_reference` | Đường dẫn/tên file logo chuẩn đã khớp trong kho tham chiếu | `string` | `VisualMatcher` (`visual_matcher.py`) | Optional | `AVAILABLE` | `null` if no match | `IMPLEMENTED_ON_FEATURE_BRANCH` | `"reference_brands/momo.png"` | Tài nguyên tham chiếu nội bộ công khai. |
| 23 | `signals.layer2_visual.logo_bbox` | `signals.layer2_visual.logo_bbox` | Tọa độ hộp giới hạn logo chuẩn hóa `0..1` (`x, y, w, h, label, confidence`) | `object (BoundingBox)` | `VisualMatcher` (`visual_matcher.py`) | Optional | `AVAILABLE` | `null` if no detection | `IMPLEMENTED_ON_FEATURE_BRANCH` | `{"x": 0.42, "y": 0.08, "w": 0.16, "h": 0.11, "label": "BRAND MISMATCH", "confidence": 0.92}` | Chỉ chứa tọa độ hình học trên ảnh chụp sandbox. |

### Nhóm 5 — Tier 3 Intention Signals (5 trường)

| # | `field_name` (`evidence_fields.csv`) | `ScanResult` API Path (`schemas.py`) | Ý nghĩa nghiệp vụ | Kiểu dữ liệu | Thành phần nguồn | Bắt buộc | Availability | Missing-Data Behavior | Implementation Status | Ví dụ an toàn (Synthetic/Demo) | Lưu ý Quyền riêng tư (Privacy) |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: | :-: | :--- | :---: | :--- | :--- |
| 24 | `signals.layer3_intention.has_credential_form` | `signals.layer3_intention.has_credential_form` | Trang có chứa biểu mẫu thu thập thông tin xác thực/nhạy cảm không | `boolean` | `IntentionAnalyzer` (`intention.py`) | Required | `AVAILABLE` | `false` | `IMPLEMENTED_ON_FEATURE_BRANCH` | `true` | Chỉ phân tích cấu trúc DOM; **không bao giờ** nhập hoặc gửi dữ liệu người dùng thật vào form. |
| 25 | `signals.layer3_intention.sensitive_fields` | `signals.layer3_intention.sensitive_fields` | Danh sách loại trường nhạy cảm phát hiện trong DOM (ví dụ `phone`, `otp_6_digits`, `pin_6_digits`, `cccd`) | `array[string]` | `IntentionAnalyzer` (`intention.py`) | Optional | `AVAILABLE` | `[]` (Empty array) | `IMPLEMENTED_ON_FEATURE_BRANCH` | `["phone", "otp_6_digits"]` | Chỉ ghi tên loại trường (field category), tuyệt đối không chứa giá trị nhập. |
| 26 | `signals.layer3_intention.urgency_cues` | `signals.layer3_intention.urgency_cues` | Các cụm từ thúc ép/đe dọa khẩn cấp trích xuất từ DOM | `array[string]` | `IntentionAnalyzer` (`intention.py`) | Optional | `AVAILABLE` | `[]` (Empty array) | `IMPLEMENTED_ON_FEATURE_BRANCH` | `["Xác thực nhận thưởng ngay trong 05:00"]` | Trích xuất từ văn bản công khai trên trang nghi vấn; đã sanitize trước khi hiển thị. |
| 27 | `signals.layer3_intention.intention_score` | `signals.layer3_intention.intention_score` | Điểm ý định đánh cắp thông tin Tầng 3 | `number` | `IntentionAnalyzer` (`intention.py`) | Required | `AVAILABLE` | `0.0` | `IMPLEMENTED_ON_FEATURE_BRANCH` | `0.94` *(chuẩn hóa 0..1 trong `api_contract.json`; thang 0..100 trong CSV spec)* | Chỉ số suy diễn (`DERIVED`). |
| 28 | `signals.layer3_intention.form_bbox` | `signals.layer3_intention.form_bbox` | Tọa độ hộp giới hạn biểu mẫu chuẩn hóa `0..1` (`x, y, w, h, label, confidence`) | `object (BoundingBox)` | `IntentionAnalyzer` (`intention.py`) | Optional | `AVAILABLE` | `null` if no form | `IMPLEMENTED_ON_FEATURE_BRANCH` | `{"x": 0.31, "y": 0.34, "w": 0.38, "h": 0.42, "label": "CREDENTIAL FORM", "confidence": 0.94}` | Chỉ chứa tọa độ hình học trên ảnh chụp sandbox. |

### Nhóm 6 — Decision, Grounded Summary & Human Review (5 trường)

| # | `field_name` (`evidence_fields.csv`) | `ScanResult` API Path (`schemas.py`) | Ý nghĩa nghiệp vụ | Kiểu dữ liệu | Thành phần nguồn | Bắt buộc | Availability | Missing-Data Behavior | Implementation Status | Ví dụ an toàn (Synthetic/Demo) | Lưu ý Quyền riêng tư (Privacy) |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: | :-: | :--- | :---: | :--- | :--- |
| 29 | `risk_score` | `decision.risk_score` | Điểm rủi ro tổng hợp 3 tầng trong khoảng `0.0..100.0` | `number` | `decision.py` (`final_verdict` / `build_contract_decision`) | Required | `AVAILABLE` | `0.0` | `IMPLEMENTED_ON_FEATURE_BRANCH` | `95.4` | Chỉ số suy diễn (`DERIVED`); không tự động kích hoạt gỡ trang. |
| 30 | `verdict` | `decision.verdict` | Kết luận mô hình (`IMPOSTOR_SUSPECTED`, `ABSTAIN_NEEDS_REVIEW`, `BENIGN`) | `string (enum)` | `decision.py` (`final_verdict` / `build_contract_decision`) | Required | `AVAILABLE` | `"ABSTAIN_NEEDS_REVIEW"` | `IMPLEMENTED_ON_FEATURE_BRANCH` | `"IMPOSTOR_SUSPECTED"` | Kết luận AI chỉ mang tính hỗ trợ triage; bắt buộc con người xác minh trước hành động ngoài. |
| 31 | `summary` | `evidence_summary.summary_vi` | Tóm tắt tiếng Việt grounded từ tín hiệu đã khóa (Gemini/Groq hoặc Template fallback) | `string` | `SummaryGenerator` (`summary.py`) | Required | `AVAILABLE` | Deterministic template fallback | `IMPLEMENTED_ON_FEATURE_BRANCH` | `"Trang web giả mạo nhận diện thương hiệu MoMo trên tên miền không thuộc Allowlist..."` | Không cho LLM quyết định `verdict`; vô hiệu hóa Prompt Injection (`prompt_injection_detected`); ngôn ngữ trung tính kỹ thuật. |
| 32 | `review_status` | `review.status` | Trạng thái duyệt của chuyên viên SecOps (`PENDING`, `CONFIRMED_IMPOSTOR`, `MARKED_BENIGN`, `FOLLOW_UP`) | `string (enum)` | `CaseStore` (`storage.py`) / `K2.1` UI | Required | `AVAILABLE` | `"PENDING"` | `IMPLEMENTED_ON_MAIN` | `"CONFIRMED_IMPOSTOR"` | Phân tách hoàn toàn với `decision.verdict`. |
| 33 | `analyst_note` | `review.analyst_note` | Ghi chú xác minh của chuyên viên SecOps (tối đa 2000 ký tự) | `string` | `ReviewRequest` / `K2.1` UI | Optional | `AVAILABLE` | `""` (Empty string) | `IMPLEMENTED_ON_MAIN` | `"Xác nhận logo MoMo kèm form SĐT + OTP 6 số trên domain lạ."` | Chuyên viên không được ghi thông tin cá nhân khách hàng/nạn nhân vào trường ghi chú. |

### Nhóm 7 — Planned Roadmap & Legacy Non-MVP Fields (4 trường)

| # | `field_name` (`evidence_fields.csv`) | `ScanResult` API Path (`schemas.py`) | Ý nghĩa nghiệp vụ | Kiểu dữ liệu | Thành phần nguồn | Bắt buộc | Availability | Missing-Data Behavior | Implementation Status | Ví dụ an toàn (Synthetic/Demo) | Lưu ý Quyền riêng tư (Privacy) |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: | :-: | :--- | :---: | :--- | :--- |
| 34 | `rdap_lookup` | *(Không có trong MVP `schemas.py`)* | Thông tin đăng ký tên miền RDAP / Registrar / ASN | `object` | Future `M4B` | Optional | `NOT_COLLECTED` | `null` (not in MVP) | `PLANNED` | `null` | Tuân thủ chính sách ẩn danh WHOIS/RDAP (GDPR/ICANN); không lưu PII chủ thể cá nhân. |
| 35 | `pdf_takedown_export` | *(Không có trong MVP `schemas.py`)* | Xuất biên bản PDF / Email nháp gửi VNNIC / Registrar | `file/template` | Future `M4B` | Optional | `NOT_COLLECTED` | Spec only in D02 (`PDF_REPORT_TEMPLATE.md`, `EMAIL_DRAFT_TEMPLATE.md`) | `PLANNED` | `null` | Chỉ xuất khi `review.status == "CONFIRMED_IMPOSTOR"` và `is_synthetic == false`; không tự gửi. |
| 36 | `kit_cluster_id` | *(Không có trong MVP `schemas.py`)* | Mã cụm Phishing Kit (SimHash 64-bit) từ kiến trúc cũ Sentinel v1.4 | `string` | Legacy Sentinel v1.4 `M3` | Optional | `NOT_COLLECTED` | `null` (not in MVP) | `NOT_SUPPORTED` | `null` | Giữ trạng thái `LEGACY / NON-MVP` để bảo toàn lịch sử đối chiếu Q1. |
| 37 | `conformal_output` | *(Không có trong MVP `schemas.py`)* | Biên độ tin cậy Online ACI `[q_low, q_high]` từ kiến trúc cũ Sentinel v1.4 | `object` | Legacy Sentinel v1.4 `M2` | Optional | `NOT_COLLECTED` | `null` (not in MVP) | `NOT_SUPPORTED` | `null` | Thay thế bởi `decision.calibrated_prob`, `decision.confidence` và `decision.abstain_reason` trong MVP. |

---

## 3. Ghi chú về các Trường Bổ trợ trong `schemas.py` (Ngoài 37 dòng tóm tắt của `evidence_fields.csv`)

Để tránh nhầm lẫn khi đối chiếu giữa `evidence_fields.csv` (37 trường cốt lõi) và toàn bộ Pydantic schema trong `backend/app/schemas.py`, các trường bổ trợ sau đang tồn tại thực tế trong `ScanResult`:
- **Trên `origin/main`:** `capture.official_reference_url`, `capture.capture_ms`, `signals.layer1_lexical.{typosquat_similarity, homograph_detected, suspicious_keywords, suspicious_tld}`, `signals.layer2_visual.visual_latency_ms`, `signals.layer3_intention.external_form_action`, `decision.{calibrated_prob, confidence, abstain_reason, triggered_rules}`, `evidence_summary.{evidence_bullets, recommended_action, prompt_injection_detected}`, `review.{reviewed_by, reviewed_at}`.
- **Mở rộng riêng trên `origin/feat/be-ai-tiers`:** `capture.{dialogs, opened_pages, qr_codes}` và `signals.layer3_intention.{has_modal, modal_credential_form, qr_present, qr_urls}`.

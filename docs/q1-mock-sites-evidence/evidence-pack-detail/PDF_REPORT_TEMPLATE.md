# PDF Report Template — Mẫu Biên bản Bằng chứng Phòng vệ (MVP-Aligned)

> [!CAUTION]
> **SPECIFICATION / TEMPLATE — PDF EXPORT PLANNED, NOT YET IMPLEMENTED IN MVP**  
> Tài liệu này là **đặc tả bố cục biên bản (Proposed Evidence Report Template)** cho giai đoạn `M4B` (`pdf_takedown_export = PLANNED`). Backend MVP hiện tại **chưa có endpoint xuất file PDF**; các trường hiển thị bên dưới được ánh xạ trực tiếp từ `ScanResult` (`backend/app/schemas.py`) để bảo đảm tính đồng bộ khi triển khai `M4B`.  
> **Trạng thái dữ liệu minh họa:** `SIMULATION_ONLY` (dựa trên ví dụ hợp đồng `shared/api_contract.json`, không phải biên bản pháp lý và không gửi ra ngoài).

---

## HEADER & WATERMARK BẮT BUỘC

```text
========================================================================
BRANDSHIELD INTELLIGENCE — DEFENSIVE EVIDENCE REPORT (TEMPLATE SPEC)
STATUS: [SPECIFICATION / SIMULATION_ONLY — HUMAN_APPROVAL_REQUIRED]
PDF EXPORT IMPLEMENTATION: PLANNED (M4B — NOT IMPLEMENTED IN MVP)
========================================================================
```

---

## MỤC 1 — THÔNG TIN ĐỊNH DANH HỒ SƠ (CASE IDENTITY & PROVENANCE)

| Trường | Ánh xạ `ScanResult` (`schemas.py`) | Giá trị minh họa (`shared/api_contract.json`) | Phân loại |
| :--- | :--- | :--- | :---: |
| **Case ID** | `case_id` | `case_20261127_001` | `OBSERVED` |
| **Thời điểm quét** | `scanned_at` | `2026-11-27T11:30:00+07:00` | `OBSERVED` |
| **Nguồn tiếp nhận** | `source` | `QUICK_CHECK` | `OBSERVED` |
| **URL gốc (đã sanitize)** | `input_url` | `hxxps://namkiet[.]github[.]io/brandshield-intelligence/case-1-momo-otp-impostor/` *(defanged)* | `OBSERVED` |
| **Mã băm toàn vẹn gói kết quả** | `evidence_summary.sha256_hash` | `<computed_canonical_sha256_at_runtime>` *(không bịa hash cho dữ liệu chưa chạy)* | `DERIVED` |

---

## MỤC 2 — QUAN SÁT KỸ THUẬT SANDBOX (`capture.*` — `OBSERVED`)

- **Trạng thái chụp trang (`capture.status`):** `OK`
- **URL đích cuối (`capture.final_url`):** `hxxps://namkiet[.]github[.]io/brandshield-intelligence/case-1-momo-otp-impostor/`
- **Chuỗi chuyển hướng (`capture.redirect_chain`):** 1 hop (không redirect chéo tên miền)
- **Mã phản hồi HTTP (`capture.http_status`):** `200`
- **Chứng chỉ TLS (`capture.tls_valid` / `capture.tls_issuer`):** `true` — `DigiCert Global G2 TLS RSA SHA256 2020 CA1`
- **Thời gian chụp (`capture.capture_ms`):** `1840 ms`
- **Ảnh chụp màn hình `1280x720` (`capture.screenshot_url`):** Đính kèm khung ảnh chụp đối sánh song song với `capture.official_reference_url` (có lớp phủ `logo_bbox` và `form_bbox`).

---

## MỤC 3 — PHÂN TÍCH ĐA PHƯƠNG THỨC 3 TẦNG (`signals.*`)

### 3.1 Tầng 1 — Lexical & Domain Baseline (`signals.layer1_lexical`)
- **Tên miền gốc (`registered_domain`):** `namkiet.github.io`
- **Thuộc Allowlist chính chủ (`is_allowlisted`):** `false`
- **Khớp thương hiệu từ khóa (`matched_brand_lexical`):** `null`
- **Độ tương đồng typosquat (`typosquat_similarity`):** `0.18` | **Homograph:** `false` | **Suspicious TLD:** `false`
- **Từ khóa nghi vấn (`suspicious_keywords`):** `["nhan-qua", "xac-thuc"]`
- **Baseline Score / Verdict (`DERIVED`):** `0.22` (`BENIGN`) — *cho thấy bộ lọc tên miền đơn thuần có thể bỏ sót trang giả mạo trên tên miền lạ*.

### 3.2 Tầng 2 — Visual Brand Impersonation (`signals.layer2_visual`)
- **Thương hiệu nhận diện (`detected_brand`):** `MoMo`
- **Độ tương đồng SigLIP 2 (`visual_similarity`):** `0.92`
- **Lệch thương hiệu – tên miền (`brand_domain_mismatch`):** `true`
- **Ảnh chuẩn đối chiếu (`matched_reference`):** `reference_brands/momo/logo_primary.png`
- **Tọa độ logo (`logo_bbox`):** `x=0.42, y=0.08, w=0.16, h=0.11` (`label="BRAND MISMATCH"`, `confidence=0.92`)

### 3.3 Tầng 3 — DOM Intention & Credential Harvesting (`signals.layer3_intention`)
- **Có biểu mẫu thu thập thông tin (`has_credential_form`):** `true`
- **Trường nhạy cảm quan sát được (`sensitive_fields` — `OBSERVED`):** `["phone", "otp_6_digits"]`
- **Form gửi ra tên miền ngoài (`external_form_action`):** `true`
- **Thông điệp thúc ép (`urgency_cues` — `OBSERVED`):** `["Xác thực nhận thưởng ngay trong 05:00"]`
- **Điểm ý định (`intention_score` — `DERIVED`):** `0.94`
- **Tọa độ biểu mẫu (`form_bbox`):** `x=0.31, y=0.34, w=0.38, h=0.42` (`label="CREDENTIAL FORM"`, `confidence=0.94`)

---

## MỤC 4 — QUYẾT ĐỊNH MÔ HÌNH, BẤT ĐỊNH & TÓM TẮT (`decision.*` & `evidence_summary.*`)

- **Model Verdict (`decision.verdict` — `DERIVED`):** `IMPOSTOR_SUSPECTED`
- **Risk Score (`decision.risk_score`):** `95.4 / 100` | **Calibrated Prob:** `0.954` | **Confidence:** `0.954`
- **Triggered Rules (`decision.triggered_rules`):** `["VISUAL_BRAND_DOMAIN_MISMATCH", "CREDENTIAL_HARVESTING_OTP_FORM"]`
- **Lý do Abstain / Bất định (`decision.abstain_reason`):** `null` *(nếu `verdict == "ABSTAIN_NEEDS_REVIEW"`, bắt buộc hiển thị đầy đủ lý do bất định tại đây và khóa xuất báo cáo gỡ bỏ)*
- **Cảnh báo Prompt Injection (`evidence_summary.prompt_injection_detected`):** `false` *(nếu `true`, ghi rõ đã vô hiệu hóa ở Tầng AI định lượng)*
- **Tóm tắt tiếng Việt Grounded (`evidence_summary.summary_vi`):** Hiển thị nguyên văn bản tóm tắt có trích dẫn chỉ báo từ `evidence_summary.evidence_bullets`.
- **Khuyến nghị nội bộ (`evidence_summary.recommended_action`):** Hiển thị khuyến nghị triage cho SecOps.

---

## MỤC 5 — XÁC MINH CON NGƯỜI & TRẠNG THÁI PHÊ DUYỆT (`review.*` — `ANALYST_VERIFIED`)

| Trường | Ánh xạ `ScanResult` | Trạng thái minh họa | Quy tắc Bắt buộc |
| :--- | :--- | :--- | :--- |
| **Trạng thái duyệt SOC** | `review.status` | `PENDING` *(chỉ đủ điều kiện xuất `M4B` khi `CONFIRMED_IMPOSTOR`)* | Giá trị hợp lệ duy nhất: `PENDING`, `CONFIRMED_IMPOSTOR`, `MARKED_BENIGN`, `FOLLOW_UP` |
| **Chuyên viên xác minh** | `review.reviewed_by` | `null` *(hoặc email nội bộ SecOps sau khi duyệt)* | Bắt buộc khác `null` trước khi xuất |
| **Thời điểm xác minh** | `review.reviewed_at` | `null` *(ISO-8601 sau khi duyệt)* | Bắt buộc khác `null` trước khi xuất |
| **Ghi chú xác minh** | `review.analyst_note` | `""` | Không chứa PII khách hàng/nạn nhân |

---

## MỤC 6 — CÔNG KHAI GIỚI HẠN & DỮ LIỆU CHƯA THU THẬP (UNCERTAINTY & MISSINGNESS DISCLOSURE)

1. **Dữ liệu chưa thu thập trong MVP (`NOT_COLLECTED`):**
   - `rdap_lookup` (Registrar, ngày đăng ký tên miền, ASN, Abuse Contact): `NOT_COLLECTED` (`PLANNED` cho `M4B`).
   - `pdf_takedown_export`: `PLANNED` (tài liệu này chỉ là đặc tả mẫu).
2. **Tính chất báo cáo:** Các chỉ số AI (`visual_similarity`, `intention_score`, `risk_score`, `verdict`) là bằng chứng suy diễn (`DERIVED`), chỉ có giá trị tham khảo kỹ thuật hỗ trợ chuyên viên SecOps. Báo cáo không cấu thành kết luận pháp lý và **không được gửi tự động** ra bên ngoài hệ thống.

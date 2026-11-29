# Email Draft Template — Mẫu Thư Nháp Báo cáo Phòng vệ (MVP-Aligned)

> [!CAUTION]
> **DRAFT — SIMULATION_ONLY / HUMAN_APPROVAL_REQUIRED — DO NOT AUTO-SEND**  
> - Tính năng sinh và xuất Email Draft (`pdf_takedown_export`) hiện đang ở trạng thái **`PLANNED` (`M4B`)** — **chưa implement** trong MVP.  
> - Hệ thống BrandShield **KHÔNG BAO GIỜ tự động gửi email (never auto-send)** tới VNNIC, Registrar hay Hosting Provider. Mọi thư báo cáo thực tế trong tương lai đều phải do chuyên viên SecOps kiểm tra thủ công sau khi xác nhận `review.status == "CONFIRMED_IMPOSTOR"` và chỉ áp dụng cho dữ liệu thật (`is_synthetic == false`).

---

## 1. Điều kiện Trước khi Sử dụng Mẫu Thư (Pre-Draft Checklist)

1. `review.status == "CONFIRMED_IMPOSTOR"` và `review.reviewed_by != null` (đã xác minh qua `K2.1` Human Review UI).
2. `capture.status == "OK"` (hoặc nêu rõ lý do bất định nếu thiếu ảnh chụp/HTTP response).
3. Mọi URL trong thân thư đã được **defang** (`hxxps://`, `[.]`) để tránh người nhận click nhầm.
4. Không đính kèm dữ liệu cá nhân (PII) của khách hàng hoặc nạn nhân.
5. Không sử dụng với URL mô phỏng/demo (`namkiet.github.io/brandshield-intelligence/case-*`, `.example`).

---

## 2. Mẫu Nội dung Thư Nháp (Defensive Report Draft Template)

```text
========================================================================
DRAFT — SIMULATION_ONLY / HUMAN_APPROVAL_REQUIRED — NEVER AUTO-SEND
IMPLEMENTATION STATUS: PLANNED (M4B — SPECIFICATION TEMPLATE ONLY)
========================================================================
To:      {{RECIPIENT_ABUSE_EMAIL_PLACEHOLDER}}
         (Ví dụ: bộ phận xử lý lạm dụng của VNNIC / Registrar / Hosting — nhập thủ công vì rdap_lookup = PLANNED)
Cc:      {{INTERNAL_SECOPS_TEAM_PLACEHOLDER}}
Subject: [DEFENSIVE ABUSE REPORT - DRAFT] Đề nghị xem xét URL nghi ngờ giả mạo {{DETECTED_BRAND}} — Case {{CASE_ID}}

Kính gửi Bộ phận Xử lý Lạm dụng ({{TARGET_RECIPIENT_GROUP}}),

Đội ngũ An ninh Thông tin (SecOps) xin gửi báo cáo kỹ thuật về đường dẫn nghi ngờ giả mạo nhận diện thương hiệu {{DETECTED_BRAND}} kèm các bằng chứng quan sát được dưới đây để Quý đơn vị xem xét theo quy trình xử lý lạm dụng:

1. Thông tin định danh hồ sơ & thời điểm quan sát:
   - Mã hồ sơ nội bộ (case_id): {{CASE_ID}}
   - Thời điểm quét (scanned_at): {{SCANNED_AT_ISO8601}}
   - Kênh tiếp nhận (source): {{SOURCE_ENUM}}
   - Mã băm toàn vẹn gói kết quả (evidence_summary.sha256_hash): {{SHA256_HASH_OR_NOT_AVAILABLE}}

2. Đường dẫn (URL) & quan sát kỹ thuật (OBSERVED):
   - URL gốc (đã defang): {{DEFANGED_INPUT_URL}}
   - URL đích cuối sau chuyển hướng (capture.final_url): {{DEFANGED_FINAL_URL}}
   - Tên miền gốc (signals.layer1_lexical.registered_domain): {{REGISTERED_DOMAIN}}
   - Trạng thái thu thập sandbox (capture.status / http_status): {{CAPTURE_STATUS}} / {{HTTP_STATUS}}
   - Chứng chỉ TLS (capture.tls_valid / tls_issuer): {{TLS_VALID}} / {{TLS_ISSUER}}

3. Tóm tắt bằng chứng kỹ thuật quan sát được:
   - Đối chiếu thương hiệu (Tier 2 Visual): Phát hiện nhận diện tương đồng với {{DETECTED_BRAND}} (visual_similarity={{VISUAL_SIMILARITY}}) trên tên miền ngoài danh sách chính thức (is_allowlisted={{IS_ALLOWLISTED}}).
   - Hành vi biểu mẫu (Tier 3 Intention): has_credential_form={{HAS_CREDENTIAL_FORM}}; trường nhạy cảm quan sát được: {{SENSITIVE_FIELDS}}; thông điệp thúc ép: {{URGENCY_CUES}}.
   - Tóm tắt kỹ thuật (evidence_summary.summary_vi):
     {{SUMMARY_VI}}
   - Đính kèm tham chiếu: Ảnh chụp màn hình 1280x720 ({{SCREENSHOT_REFERENCE_OR_NOT_COLLECTED}}) kèm tọa độ đối chiếu logo/form.

4. Công khai giới hạn & thông tin còn thiếu (Uncertainty Disclosure):
   - Các chỉ số AI (visual_similarity, intention_score, risk_score={{RISK_SCORE}}) chỉ mang tính hỗ trợ kỹ thuật; bằng chứng nền tảng là URL, ảnh chụp và cấu trúc DOM quan sát tại thời điểm {{SCANNED_AT_ISO8601}}.
   - Dữ liệu chưa thu thập tự động trong MVP: RDAP/ASN ({{RDAP_STATUS_NOT_COLLECTED}}).
   - Trạng thái bất định (abstain_reason): {{ABSTAIN_REASON_OR_NONE}}.

5. Xác minh bởi chuyên viên SecOps (ANALYST_VERIFIED):
   - Trạng thái xác minh (review.status): {{REVIEW_STATUS}} (Yêu cầu: CONFIRMED_IMPOSTOR)
   - Chuyên viên xác minh (review.reviewed_by): {{REVIEWED_BY}}
   - Thời điểm xác minh (review.reviewed_at): {{REVIEWED_AT}}
   - Ghi chú xác minh (review.analyst_note): {{ANALYST_NOTE}}

Đề nghị Quý đơn vị xem xét kiểm tra độc lập và áp dụng biện pháp xử lý phù hợp đối với đường dẫn nêu trên theo chính sách hiện hành.

Trân trọng,
{{ORGANIZATION_SECOPS_SIGNATURE_PLACEHOLDER}}
========================================================================
DRAFT — SIMULATION_ONLY / HUMAN_APPROVAL_REQUIRED — NEVER AUTO-SEND
========================================================================
```

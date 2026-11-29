# Recipient Requirements — Yêu cầu Báo cáo Phòng vệ theo Nhóm Đơn vị Tiếp nhận (MVP-Aligned)

**Phiên bản:** `2.0.0-aligned` | **Cập nhật:** 29/11/2026  
**Phạm vi:** Đặc tả yêu cầu thực tế (factual requirements) cho quy trình lập hồ sơ báo cáo phòng vệ giai đoạn `M4B` (`PLANNED`).

> [!WARNING]
> **GIỚI HẠN PHÁP LÝ & AN TOÀN VẬN HÀNH:**
> 1. Tài liệu này là **Proposed Defensive Evidence Specification** được tổng hợp từ thông tin công khai — **không tuyên bố** hồ sơ của BrandShield đạt chứng nhận pháp lý hay chuẩn bắt buộc chính thức của VNNIC, ICANN, hoặc bất kỳ nhà cung cấp hạ tầng nào.
> 2. **Bắt buộc xác minh bởi con người (Human Verification Mandatory):** Mọi quyết định của AI (`IMPOSTOR_SUSPECTED` / `ABSTAIN_NEEDS_REVIEW`) chỉ dùng cho triage nội bộ; chuyên viên SecOps phải xác nhận `review.status == "CONFIRMED_IMPOSTOR"` trước khi sử dụng hồ sơ.
> 3. **Tuyệt đối không tự động gửi yêu cầu gỡ bỏ (No Live Takedown Sending):** MVP hiện tại **chưa implement** tính năng gửi email/API ra ngoài (`pdf_takedown_export = PLANNED`), và mọi dữ liệu demo/mock đều khóa cứng ở trạng thái `SIMULATION_ONLY`.

---

## 1. Bảng Yêu cầu theo Nhóm Đơn vị Tiếp nhận

| Nhóm Đơn vị Tiếp nhận | Phạm vi áp dụng | Yêu cầu Thực tế (Factual Requirements) | Ánh xạ Trường MVP (`schemas.py`) | Trường còn thiếu trong MVP (`PLANNED`) | Trạng thái Nguồn |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **1. VNNIC — Cổng tiếp nhận phản ánh lạm dụng tên miền (DNS Abuse)** | Tên miền `.vn` hoặc website lừa đảo nhắm trực tiếp vào người dùng Việt Nam | - Chọn loại lạm dụng (`Phishing`)<br>- Tên miền vi phạm và **URL cụ thể**<br>- Bằng chứng kỹ thuật chứng minh hành vi giả mạo (ảnh chụp giao diện, mô tả biểu mẫu thu thập thông tin, đối chiếu thương hiệu)<br>- *(Lưu ý: tranh chấp nhãn hiệu `.vn` đòi hỏi thêm hồ sơ pháp lý quyền sở hữu nhãn hiệu ngoài phạm vi công cụ kỹ thuật)* | `signals.layer1_lexical.registered_domain`, `input_url`, `capture.final_url`, `capture.screenshot_url`, `signals.layer2_visual.detected_brand`, `signals.layer3_intention.sensitive_fields`, `evidence_summary.summary_vi`, `evidence_summary.sha256_hash`, `review.status` | `pdf_takedown_export`, hồ sơ pháp lý thương hiệu (ngoài hệ thống) | `PUBLICLY_DOCUMENTED` *(Biểu mẫu BrandShield là Proposed Template)* |
| **2. ICANN Accredited Registrars (RAA Section 3.18.2)** | Tên miền quốc tế gTLD (`.com`, `.net`, `.org`, `.xyz`...) | - Cung cấp **"actionable evidence"** để kích hoạt nghĩa vụ điều tra DNS Abuse<br>- **Exact URL / path** (không chỉ nêu root domain nếu nội dung giả mạo nằm ở subpage)<br>- Dấu thời gian quan sát (ISO-8601), chuỗi redirect, mã HTTP, chứng chỉ TLS<br>- Bằng chứng trực quan / kỹ thuật giúp registrar xác minh độc lập | `input_url`, `capture.final_url`, `capture.redirect_chain`, `capture.http_status`, `capture.tls_valid`, `capture.tls_issuer`, `scanned_at`, `capture.screenshot_url`, `evidence_summary.sha256_hash`, `review.reviewed_by` | `rdap_lookup` (Registrar name, Abuse contact email), `pdf_takedown_export` | `PUBLICLY_DOCUMENTED` |
| **3. Hosting Provider / Cloud / Shared Hosting Abuse Desk** | Hạ tầng lưu trữ (`github.io`, `vercel.app`, `pages.dev`, VPS, CDN...) | - **Exact URL** đang phát tán nội dung giả mạo<br>- Thời điểm quan sát (UTC / ISO-8601)<br>- Bằng chứng cấu trúc trang giả mạo thương hiệu & thu thập thông tin xác thực (OTP/PIN/CCCD)<br>- Thông tin liên hệ của đội SecOps báo cáo | `input_url`, `capture.final_url`, `scanned_at`, `capture.screenshot_url`, `signals.layer2_visual.logo_bbox`, `signals.layer3_intention.form_bbox`, `signals.layer3_intention.sensitive_fields`, `evidence_summary.sha256_hash` | `rdap_lookup` (ASN / Network provider / IP đích), `pdf_takedown_export` | `PROPOSED_TEMPLATE` *(thay đổi theo từng nhà cung cấp)* |
| **4. MoMo SecOps / Internal CSIRT & Anti-Fraud** | Điều phối nội bộ, cảnh báo sớm CSKH, chặn trên QR Gateway / bộ lọc nội bộ | - Mã hồ sơ (`case_id`) và nguồn phát hiện (`source`)<br>- Đầy đủ kết quả 3 tầng AI + đối sánh Baseline Tầng 1<br>- Ảnh chụp đối sánh song song (`screenshot_url` vs `official_reference_url`) kèm bounding box<br>- Trạng thái xác minh chuyên viên (`review.status`, `analyst_note`, `reviewed_by`, `reviewed_at`)<br>- Cảnh báo Prompt Injection (`prompt_injection_detected`) và lý do Abstain (`abstain_reason`) | **Đầy đủ 100% trong `ScanResult`** (`case_id`, `source`, `capture.*`, `signals.*`, `decision.*`, `evidence_summary.*`, `review.*`) | Không thiếu cho quy trình triage nội bộ (`K2.1` UI đã hỗ trợ trên `feat/fe-k2-case-detail`) | `IMPLEMENTED_INTERNAL_WORKFLOW` |

---

## 2. Nguyên tắc Bắt buộc khi Chuẩn bị Báo cáo Phòng vệ

1. **Tách biệt sự kiện quan sát (`OBSERVED`) và suy diễn AI (`DERIVED`):** Khi trình bày với đơn vị ngoài (VNNIC / Registrar / Hosting), phải ưu tiên dẫn chứng `OBSERVED` (`input_url`, `final_url`, `scanned_at`, `screenshot_url`, `sensitive_fields`, `tls_issuer`) thay vì chỉ nêu `risk_score`.
2. **Công khai rõ các giới hạn & dữ liệu còn thiếu:** Nếu `rdap_lookup` chưa có hoặc `capture.status != "OK"`, phải ghi rõ trạng thái `NOT_COLLECTED` / `UNAVAILABLE` — không suy đoán hoặc điền dữ liệu mẫu.
3. **Ngôn ngữ trung tính kỹ thuật:** Chỉ mô tả hành vi kỹ thuật quan sát được (ví dụ: *"trang sử dụng nhận diện tương đồng với logo thương hiệu trên tên miền không thuộc danh sách chính thức và chứa biểu mẫu yêu cầu mã OTP"*); **không** quy kết tội danh pháp lý cho cá nhân/tổ chức.
4. **Cấm gửi dữ liệu mô phỏng ra ngoài:** Mọi URL mock demo (`namkiet.github.io/brandshield-intelligence/case-*` hoặc tên miền `.example`) tuyệt đối không bao giờ được gửi tới cổng báo cáo thực tế.

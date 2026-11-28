# 📝 Tóm Tắt Thay Đổi Định Vị BrandShield Intelligence (So Với Trước Đây)

Tài liệu này ghi lại các thay đổi cốt lõi sau khi rà soát lại sản phẩm theo 12 góc nhìn phản biện từ các khối nghiệp vụ MoMo (UX, Product, Fraud & Risk, Mobile Engineering, Legal/Privacy, Threat Intel, AI/MLOps, Finance).

---

## 1. Bảng So Sánh Nhanh: Trước Đây vs. Hiện Tại

| Trục thay đổi | Trước đây (Bản nháp 26/11 & đầu 27/11) | Hiện tại (Định vị chốt 28/11) | Lý do thay đổi |
| :--- | :--- | :--- | :--- |
| **Định vị sản phẩm** | Vừa giống *Mobile Shield / URL Checker* cho người dùng cuối vừa có phần SecOps Dashboard. | **AI Brand Protection & SecOps Workspace** cho đội ngũ An ninh mạng / Chống gian lận của MoMo. | Người dùng đang vội không tự copy-paste URL để check; đúng chủ đề *"Imagine the Future Workspace"*. |
| **Thứ tự màn hình** | Đặt `Quick Check` (ô dán URL) ở vị trí số 1. | **Primary:** `SecOps Triage Workspace` (`/cases`)<br>**Secondary:** `On-Demand Scan / Report` (`/`)<br>**Validation:** `Benchmark Lab` (`/benchmark`) | Khẳng định sản phẩm chạy theo luồng dữ liệu tự động của SecOps; ô dán URL chỉ là công cụ phụ cho CSKH/SecOps & để BGK test mẫu. |
| **Phạm vi thương hiệu (Scope)** | Đa ngành rộng: ngân hàng, sàn TMĐT, vận chuyển, du lịch, dịch vụ công... | **MoMo Ecosystem Only:** Chỉ bảo vệ **MoMo**, sản phẩm con (Ví Trả Sau / PayLater, MoMo Business) và **Ngân hàng/Đối tác liên kết thanh toán trực tiếp** với MoMo. | Khóa lợi ích trực tiếp cho MoMo, tránh phình chi phí duy trì allowlist và tranh chấp thương hiệu ngoài hệ sinh thái. |
| **Điểm chạm & OS Sandbox** | Mô tả *"chặn ngay khoảnh khắc mở link qua SMS/Zalo"* hoặc *"phản hồi 0.01s trên Mobile Shield"*. | **Thừa nhận giới hạn OS Sandbox:** Không đọc SMS/Zalo hay theo dõi trình duyệt/app ngoài. Tiếp nhận URL qua 5 `source` hợp pháp: `CT_LOGS`, `CSKH_REPORT`, `QR_GATEWAY`, `THREAT_INTEL`, `QUICK_CHECK`. | iOS/Android không cho phép ứng dụng đọc lưu lượng web của app khác; mọi nguồn đầu vào phải có điểm chạm thật. |
| **Hành động sau khi phát hiện** | Nặng về chấm điểm/hiển thị cảnh báo và xuất file PDF chung chung. | **4 hành động rõ sau khi chuyên viên bấm `Confirm`:** (1) Chặn tại điểm chạm MoMo kiểm soát (QR/WebView/Partner); (2) Bổ trợ thượng nguồn & nạp IOC vào Anti-Fraud/Graph Network; (3) Xuất Evidence Pack `SHA-256` gửi Takedown & đẩy Google Safe Browsing/VNCERT (để trình duyệt ngoài tự chặn); (4) Kích hoạt truyền thông cảnh báo sớm. | Chứng minh BrandShield tạo ra hành động giảm thiệt hại thực tế (kể cả với link phát tán qua SMS/Zalo), không phải phát hiện xong để đó. |
| **Quan hệ với Anti-Fraud MoMo 2026** | Nói chung chung *"chống gian lận giao dịch chạy khi tiền rời ví"*. | **Bổ trợ thượng nguồn (Upstream Brand Protection):** Anti-Fraud MoMo bảo vệ trong app & dòng tiền; BrandShield bảo vệ mặt tiền web giả bên ngoài trước khi lộ OTP/CCCD và đẩy IOC nuôi ngược Graph Network. | Tránh trùng lặp với năng lực Anti-Fraud MoMo đã công bố năm 2026 (cảnh báo TK nhận, khoảng dừng, chặn thiết bị). |
| **Build vs. Buy (Google Web Risk)** | Chưa đối chiếu với giải pháp thương mại có sẵn. | **Kiến trúc Hybrid (Defense-in-Depth):** Dùng Google Cloud Web Risk làm Tầng 0 cho threat toàn cầu; BrandShield xử lý ngữ cảnh fintech VN (PayLater, CCCD, OTP 6 ô), Allowlist đối tác MoMo động, giữ dữ liệu báo cáo nội bộ và xuất `SHA-256`. | Trả lời trực diện câu hỏi *"Sao không mua giải pháp có sẵn của Google?"*. |
| **Chống cảnh báo sai Merchant (P4/P5)** | Luật cứng: `brand_domain_mismatch && has_credential_form -> IMPOSTOR_SUSPECTED`. | Tách **`high_risk_financial_form`** (OTP/PIN 6 số, CCCD, thẻ, PayLater) khỏi **`generic_login_form`** (đăng nhập shop thường) + yêu cầu logo vùng nhận diện chính; trường hợp shop có form login thường đẩy sang `ABSTAIN_NEEDS_REVIEW`. | Tránh bắn nhầm cửa hàng hợp pháp (Ca 7) có gắn logo MoMo và có form đăng nhập khách hàng. |
| **Quyền riêng tư URL (NĐ 13/2023)** | Đã có SSRF Guard, chưa nêu bước xử lý query params chứa PII trong URL. | Bổ sung **`URL Query Sanitization`** (`sanitize_url()`): che/hash query params & fragment nhạy cảm (`?phone=`, `?token=`, `?otp=`) trước khi lưu Supabase và gửi Gemini. | Tuân thủ Nghị định 13/2023/NĐ-CP khi URL báo cáo có thể chứa mã xác thực hoặc số điện thoại. |
| **Nhãn hiển thị & Trách nhiệm** | Dùng chữ `"An toàn"` / `"Đánh dấu an toàn"` cho kết luận `BENIGN`. | Đổi toàn bộ hiển thị UI/PDF/Slide thành **`"Chưa phát hiện dấu hiệu giả mạo thương hiệu"`**, nút duyệt thành **`"Không phải mạo danh"`**, kèm Human Sign-off & audit trail. | Phân biệt rạch ròi *"chưa thấy dấu hiệu giả mạo"* với *"website được MoMo bảo chứng an toàn tuyệt đối"*. |
| **Đánh giá AI & Business Case** | Đánh giá 1 bảng metric gộp chung trên `ground_truth.csv`. | Tách 2 lát cắt benchmark (*Cross-Domain Public `GroupKFold`* + *VN Fintech Hard-Negative Stress-Test*) + `Failure Cases`; đo ROI bằng **Operational Efficiency & Break-even Threshold** (không dùng số 6.000 tỷ cả nước). | Chống ảo kết quả do dataset quốc tế/data leakage và bảo vệ tính thuyết phục trước khối Tài chính. |

---

## 2. Các Tệp & Tài Liệu Đã Đồng Bộ

- **Tài liệu định vị đầy đủ:** [`docs/BRANDSHIELD_POSITIONING.md`](BRANDSHIELD_POSITIONING.md)
- **Hợp đồng API & Schema:** [`shared/API_CONTRACT.md`](../shared/API_CONTRACT.md) và [`shared/api_contract.json`](../shared/api_contract.json) (mở rộng `source` enum lên 5 giá trị: `QUICK_CHECK`, `CT_LOGS`, `CSKH_REPORT`, `QR_GATEWAY`, `THREAT_INTEL`)
- **Tài liệu kỹ thuật từng module:** [`README.md`](../README.md), [`frontend/README.md`](../frontend/README.md), [`backend/README.md`](../backend/README.md), [`benchmark/README.md`](../benchmark/README.md), [`mock-sites/README.md`](../mock-sites/README.md)
- **Không gian Notion đội thi:** `Mô tả dự án`, `Playbook Quang / Nam / Kiệt`, `Submission Format`, `Tech Stack` (2 bản) và các Kanban cards (`Q1`, `N2.2`, `K2.2`, `K3.1`, `N3.1`).

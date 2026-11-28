# 02. Bài toán Khách hàng (Customer Problem)

## Phân khúc khách hàng ưu tiên
- **Khách hàng chính:** Ngân hàng thương mại bán lẻ, Ví điện tử và Trung gian thanh toán tại **Việt Nam & Đông Nam Á**.
- **Người mua kinh tế (Economic Buyer):** CISO / Giám đốc An toàn Thông tin hoặc Giám đốc Quản trị Rủi ro Gian lận (Head of Fraud Risk).
- **Người dùng vận hành (Operational User):** Chuyên viên SOC Tier-1/Tier-2 và đội Pháp chế/Brand Protection.

## Chuỗi nhân quả (Causal Problem Model)
`Áp lực pháp lý (SBV 2345 / MAS SRF)` + `Kẻ gian xoay vòng tên miền dùng chung Phishing Kit` → `SOC ngập cảnh báo giả từ công cụ cũ & mất 20–45 phút/vụ lập hồ sơ gỡ bỏ` → `Thời gian ngăn chặn chậm, chi phí vận hành cao ($200–$330/takedown ở hãng ngoại)` → `Tổn thất tài chính, uy tín và rủi ro bồi hoàn cho ngân hàng`.

## 5 Nỗi đau có bằng chứng mạnh nhất (từ 15 vấn đề trong Phase I)
| Mã | Phân khúc | Nỗi đau cụ thể | Động lực tài chính / pháp lý | Mức bằng chứng |
| :--- | :--- | :--- | :--- | :--- |
| `BP-01` | Ngân hàng & Thanh toán Singapore | Chậm phát hiện/gỡ bỏ phishing dẫn tới khách hàng bị lừa chuyển tiền. | Khung Trách nhiệm Chung **MAS/IMDA SRF** (hiệu lực 16/12/2024) đặt tổ chức tài chính ở tuyến chịu trách nhiệm bồi hoàn đầu tiên. | `VERIFIED` |
| `BP-02` | Ngân hàng & Ví điện tử Việt Nam | Kẻ gian dựng web/ứng dụng giả mạo quy trình xác thực sinh trắc học & CSKH ngân hàng. | **Quyết định 2345/QĐ-NHNN** tạo làn sóng lừa đảo mạo danh hỗ trợ cập nhật sinh trắc học. | `VERIFIED` |
| `BP-07` | Ngân hàng, TMĐT, SaaS | Tội phạm xoay vòng hàng chục tên miền dùng chung 1 bộ Phishing Kit trong vài giờ. | Gỡ bỏ từng URL riêng lẻ kiểu "đập chuột" tốn chi phí mà không chặn được chiến dịch. | `VERIFIED` |
| `BP-09` | Đội Pháp chế & SOC | Sau GDPR ẩn WHOIS, nhà đăng ký từ chối đơn nếu thiếu chứng cứ kỹ thuật chuẩn. | Mất 20–45 phút/vụ để chụp ảnh, soi mã nguồn, tra RDAP và soạn đơn thủ công. | `VERIFIED` |
| `BP-13` | Đội SOC tinh gọn | Công cụ DRP truyền thống đẩy hàng nghìn cảnh báo trùng lặp và False Positive. | Gây quá tải cảnh báo (alert fatigue), bỏ sót sự cố nghiêm trọng thật sự. | `VERIFIED` |

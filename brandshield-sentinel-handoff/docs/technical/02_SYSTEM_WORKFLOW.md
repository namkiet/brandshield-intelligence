# 02. Luồng Vận hành Hệ thống (System Workflow)

## Luồng xử lý theo từng bước (End-to-End Processing Flow)

```mermaid
flowchart TD
    S0["1. Nhận URL + Brand Scope"] --> S1["2. Chuẩn hóa URL & tách eTLD+1"]
    S1 --> S2{"3. Kiểm tra Whitelist chính chủ?"}
    S2 -->|"Có"| END_OK["Bỏ qua (Benign Whitelisted)"]
    S2 -->|"Không"| S3["4. Chấm điểm M1 (URL LightGBM, 0.32ms)"]
    S3 --> S4{"5. Nằm trong vùng bất định M1<br/>hoặc Cloud Host?"}
    S4 -->|"Không (~80.3%)"| S5["6A. Tự động chốt + lấy mẫu 2% audit"]
    S4 -->|"Có (~19.7%)"| S6["6B. Tải HTML tĩnh an toàn (max 1MB, 15s)"]
    S6 --> S7["7. Chấm điểm M2 (HTML+URL LightGBM + ACI)"]
    S7 --> S8{"8. Nằm trong vùng bất định M2?"}
    S8 -->|"Có (~11.3%)"| S9["9A. Đẩy vào hàng đợi SOC Triage"]
    S8 -->|"Không (Phish)"| S10["9B. Chạy M3 SimHash + Benign Blocklist"]
    S10 --> S11["10. Chạy M4A Zero-Shot Brand + M4B RDAP Packet"]
    S9 --> S11
    S11 --> S12["11. Chờ SOC bấm 1-Click Duyệt & Gửi"]
    S12 --> S13["12. Ghi nhận nhãn thật về vòng Online ACI"]
```

## Xử lý ngoại lệ cốt lõi
- **Website chết / Timeout ở bước 6B:** Không tự động kết luận là sạch; gắn trạng thái `FETCH_FAILED` và giữ nguyên điểm rủi ro Tầng 1 (`M1`) để đưa vào lịch kiểm tra lại nếu URL có độ tương đồng thương hiệu cao.
- **HTML quá lớn (>1MB):** Cắt an toàn ở 80KB đầu tiên để trích xuất đặc trưng DOM (`M2`, `M3`, `M4A`), tránh tấn công cạn kiệt RAM (DoS).

# 01. Hành trình Người dùng (User Journey)

Sơ đồ dưới đây mô tả hành trình vận hành hàng ngày của chuyên viên SOC (Operational User) khi sử dụng **BrandShield Sentinel**:

```mermaid
sequenceDiagram
    participant Feed as CT Logs / Email / User Reports
    participant BS as BrandShield Sentinel (M1-M4)
    participant SOC as Chuyên viên SOC
    participant Ext as VNNIC / Registrar / Web Risk

    Feed->>BS: Đẩy 15.000 URL nghi ngờ/ngày
    BS->>BS: M1 lọc URL (0.32ms) -> bỏ qua ~80.3% ca rõ ràng
    BS->>BS: M2 tải HTML tĩnh cho ~19.7% ca mơ hồ + Online ACI
    BS->>BS: M3 gom cụm Phishing Kit (SimHash + Benign Blocklist)
    BS->>BS: M4 nhận diện thương hiệu Zero-Shot + tạo gói chứng cứ
    BS->>SOC: Chỉ gửi ~11.3% ca cần duyệt + gói chứng cứ sẵn sàng
    SOC->>SOC: Kiểm tra nhanh bằng chứng (Form, Domain, Brand) trong <2 phút
    SOC->>BS: Bấm 1-Click Phê duyệt (hoặc Từ chối nếu False Positive)
    BS->>Ext: Xuất / Gửi hồ sơ gỡ bỏ chuẩn VNNIC / Registrar
    BS->>BS: Cập nhật nhãn thật vào vòng Online ACI (trễ 24-48h)
```

## Điểm chạm quan trọng nhất
Chuyên viên SOC **không** phải đọc 15.000 dòng log hay tự mở trình duyệt vào trang độc hại. Họ chỉ mở danh sách cảnh báo đã gom theo chiến dịch Kit, xem bản tóm tắt chứng cứ an toàn và bấm **1-click Phê duyệt** hoặc **Từ chối**.

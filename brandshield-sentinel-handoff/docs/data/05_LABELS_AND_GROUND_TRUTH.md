# 05. Nhãn & Dữ liệu Chuẩn (Labels and Ground Truth)

- **Bài toán phân loại Phishing (`M1`, `M2`):** Dùng nhãn nhị phân `phish (1)` vs `benign (0)` từ `DS-02-PHRESHPHISH` (nguồn gốc thu thập 2024–2025 đã lọc rò rỉ). Trong môi trường production MVP, Ground Truth đến từ bảng `soc_decision_logs` (chuyên viên SOC xác nhận + 2% mẫu kiểm toán ngẫu nhiên).
- **Bài toán Nhận diện Thương hiệu (`M4A`):** Dùng cột `target` trên `DS-02-PHRESHPHISH` sau khi chuẩn hóa `html.unescape().lower()`. Trong 2.189 trang phishing có 873 trang gắn nhãn thương hiệu cụ thể và 1.316 trang mang nhãn `other`.
- **Bài toán Chấp nhận Đơn gỡ bỏ (`M4B`):** Hiện **chưa có Ground Truth công khai** — chỉ đo được trong giai đoạn Shadow Pilot tại ngân hàng.

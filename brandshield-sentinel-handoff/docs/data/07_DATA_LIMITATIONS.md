# 07. Giới hạn Dữ liệu (Data Limitations)

1. **Thiếu mẫu giả mạo ngân hàng tiếng Việt:** Mẫu 5.000 dòng `DS-02-PHRESHPHISH` có 83,7% tiếng Anh (`4.185` dòng), chủ yếu nhắm vào Facebook, Meta, Robinhood, AT&T, USPS, Booking. Hiệu năng trên trang lừa đảo tiếng Việt (Vietcombank, Techcombank, BIDV, MoMo...) **chưa được kiểm chứng định lượng** cho tới khi chạy `PILOT-01`.
2. **Chỉ có HTML tĩnh:** `DS-02-PHRESHPHISH` không có cặp HTML đa ngữ cảnh (Mobile UA vs Desktop UA) hay video tương tác CAPTCHA, nên không thể đánh giá bài toán chống cloaking nâng cao trên bộ dữ liệu này.
3. **Không có nhãn tỷ lệ duyệt takedown:** Cần thu thập trực tiếp từ thực tế vận hành với VNNIC và các nhà đăng ký tên miền trong Pilot.

# 02. Đặc tả Tính năng (Feature Specifications)

Mỗi tính năng được trình bày theo hai lớp: **Giải thích Nghiệp vụ (Business)** và **Giải thích Kỹ thuật (Technical)**.

## F1 — Lọc URL Không Crawl (`M1`) — `PROTOTYPED`
- **Business:** Chặn lọc ngay phần lớn đường dẫn vô hại trong chưa đầy một phần nghìn giây để tiết kiệm chi phí máy chủ và tăng tốc phát hiện.
- **Technical:** Trích xuất 16 đặc trưng hình vị URL (entropy, độ dài, dấu gạch ngang, token nhạy cảm) + TF-IDF character n-gram (3–5) đưa vào `LightGBM` (`0,32 ms/URL`), kèm luật ghi đè Cloud-Host (`pages.dev`, `firebaseapp.com`, v.v.) ép chuyển thẳng sang `M2`.

## F2 — Phân tầng HTML Tĩnh & Tự hiệu chuẩn Online ACI (`M2`) — `PROTOTYPED`
- **Business:** Chỉ những đường dẫn khó mới được tải mã nguồn để kiểm tra sâu; hệ thống tự điều chỉnh độ nhạy theo phản hồi hàng ngày của SOC để không bị lỗi thời khi kẻ tấn công đổi chiêu.
- **Technical:** Tải HTML tĩnh (không chạy JS, giới hạn 1MB, cô lập mạng) → trích xuất 15 đặc trưng DOM/form mật khẩu + TF-IDF văn bản/thẻ → `LightGBM` + **Delayed-Feedback Class-Conditional Online ACI** (`alpha_s1=0.03`, `alpha_s2=0.035`, `gamma=0.025`, 2% random audit).

## F3 — Gom cụm Phishing Kit có Rào chắn Mẫu Web Sạch (`M3`) — `PROTOTYPED`
- **Business:** Tự động nhận ra nhiều tên miền giả mạo đang dùng chung cùng một bộ mã nguồn lừa đảo để xử lý gỡ bỏ theo lô, đồng thời ngăn việc gộp nhầm các mẫu website hợp pháp như WordPress hay Wix.
- **Technical:** Tính `SimHash 64-bit` trên tag-trigram của 120 thẻ DOM đầu tiên + chữ ký `<form>`/`password` (`1,33 ms/trang`), phân nhóm theo 48-bit LSH bucket trên cửa sổ trượt 30 ngày, chỉ chạy **sau `M2`** và lọc qua **Benign-Template Blocklist** (giảm va chạm web sạch xuống `0,84%`).

## F4 — Nhận diện Thương hiệu Zero-Shot & Gói Chứng cứ VNNIC (`M4`) — `M4A PROTOTYPED / M4B PLANNED`
- **Business:** Tự động xác định thương hiệu bị giả mạo và soạn sẵn hồ sơ gỡ bỏ chuẩn hóa để chuyên viên SOC chỉ cần kiểm tra và duyệt 1-click.
- **Technical:** `M4A` chấm điểm trọng số từ điển tài sản thương hiệu trên `<title>`, `<meta>`, URL và nội dung HTML (`67,74%` Top-1, `97,42%` coverage, `$0` LLM). `M4B` kết hợp dữ liệu RDAP/ASN + DOM hash sinh file JSON/PDF/Email mẫu chuẩn VNNIC/Registrar, khóa sau cổng xác nhận 1-click.

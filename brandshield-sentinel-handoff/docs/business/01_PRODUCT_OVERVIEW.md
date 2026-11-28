# 01. Tổng quan Sản phẩm (Product Overview)

## BrandShield Sentinel là gì?
**BrandShield Sentinel (v1.4)** là hệ thống phần mềm B2B bảo vệ thương hiệu (Brand Protection) tập trung vào phát hiện, gom cụm bộ công cụ lừa đảo (Phishing Kit) và lập hồ sơ chứng cứ gỡ bỏ website giả mạo. Toàn bộ lõi xử lý chạy trên **CPU thông thường**, **không phụ thuộc vào paid LLM API** (như ChatGPT hay Claude).

## Tại sao chọn kiến trúc hợp nhất `ARCH-C`?
Trong Giai đoạn II, đội ngũ đã so sánh 5 kiến trúc sản phẩm tích hợp (`ARCH-A` đến `ARCH-E`):
- **`ARCH-A` (BrandShield-Lite):** Chỉ lọc URL→HTML — rẻ nhưng không giải quyết nút thắt điều tra và lập hồ sơ gỡ bỏ.
- **`ARCH-B` (BrandShield-Hunter) & `ARCH-D` (Uncloak) & `ARCH-E` (SOAR):** Phụ thuộc dữ liệu chưa truy cập được (passive DNS thương mại, cặp HTML cloaking, log đa chuyên gia SOC) → bị chặn ở Data Hard Gate.
- **`ARCH-C` (BrandShield Sentinel — ĐƯỢC CHỌN):** Kết hợp 4 module lõi (`M1` URL Router + `M2` Adaptive Conformal Static-HTML Cascade + `M3` Guarded SimHash Kit Clustering + `M4` Zero-Shot Brand Attribution & VNNIC Evidence Packet) tạo ra hiệu ứng cộng hưởng thực tế trên cùng một quy trình SOC.

## Chỉ số Sao Bắc Đẩu (North Star Metric)
**`CAT-TVE` — Cost-Adjusted Time-to-Verified-Takedown-Ready-Evidence:**
1. Thời gian từ lúc tiếp nhận URL nghi ngờ đến lúc xuất gói chứng cứ sẵn sàng duyệt 1-click: mục tiêu **`<2 phút`** (so với 20–45 phút thủ công).
2. Chi phí hạ tầng phân tích: **`$0,93 / 10.000 URL`** (`-79,6%` so với Full-Crawl).
3. Chỉ số bảo vệ an toàn (Guardrails): `Auto-FPR <= 2,0%`, `Auto-FNR <= 12,0%` (sau retrain hàng tháng), tỷ lệ va chạm web sạch ở SimHash `<1%` (`0,84%` đã đo).

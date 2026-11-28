# 08. Hướng dẫn Triển khai (Deployment Guide — PROPOSED)

> **Trạng thái:** `PROPOSED DEPLOYMENT ARCHITECTURE` cho giai đoạn MVP. Hiện tại chỉ có Python scripts chạy cục bộ để tái lập thực nghiệm.

## 1. Cấu hình hạ tầng tối thiểu cho MVP (Ngân hàng vừa — 500k URL/tháng)
- **Compute:** 2 máy ảo CPU (8 vCPU, 16 GB RAM mỗi máy) — **không cần GPU**.
- **Database:** PostgreSQL 15+ (managed hoặc on-premise).
- **Cache / LSH:** Redis 7+ (lưu chỉ mục SimHash 30 ngày & Benign-Template Blocklist).
- **Isolated Fetcher:** Container riêng chạy trên mạng DMZ chỉ có quyền outbound HTTP/HTTPS qua proxy, chặn toàn bộ IP nội bộ (RFC1918 + `169.254.169.254`).
- **Biến môi trường:** Sao chép `.env.example` thành `.env` và điền thông tin kết nối (tuyệt đối không commit `.env`).

## 2. Chế độ triển khai cho Ngân hàng Việt Nam
- **SaaS Cloud (VN Region):** Phù hợp fintech/TMĐT cần triển khai nhanh.
- **On-Premise / Private VPC:** Bắt buộc với nhiều ngân hàng thương mại Việt Nam yêu cầu giữ nhật ký URL và cảnh báo SOC trong nội mạng; kiến trúc CPU-only Zero-LLM của BrandShield đặc biệt phù hợp đóng gói Docker Compose / Helm Chart chạy On-Premise.

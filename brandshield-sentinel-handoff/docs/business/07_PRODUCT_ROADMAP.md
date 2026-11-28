# 07. Lộ trình Sản phẩm (Product Roadmap)

## Nguyên tắc đi từng bước (Stage-Gate)
BrandShield **không** xây dựng tràn lan tính năng khi chưa chứng minh giá trị. Mỗi giai đoạn đều gắn với cổng nghiệm thu định lượng.

| Giai đoạn | Thời gian | Phạm vi chính | Cổng nghiệm thu bắt buộc |
| :--- | :--- | :--- | :--- |
| **Phase 3A — Pre-MVP Validation** | Tuần 1–3 | Thực nghiệm `EXP-P2-03` (retrain LightGBM hàng tháng + Delayed ACI); 10 cuộc phỏng vấn CISO/MSSP (`WTP-01`). | `Auto-FNR <= 12%` ở `Auto-FPR <= 2%`; `>= 3/10` khách hàng cam kết pilot trả phí. |
| **Phase 3B — MVP Build** | Tuần 4–6 | FastAPI Backend, PostgreSQL/Redis, Static Fetcher cô lập, `M1–M4` tích hợp, giao diện duyệt 1-click VNNIC/Registrar. | Chịu tải 500k URL/tháng trên 2 VM CPU; pass 100% unit/integration & SSRF security tests. |
| **Phase 3C — Shadow Pilot** | Tuần 7–10 | Chạy song song 30 ngày trên luồng URL thực tế của 1–2 ngân hàng Việt Nam (`PILOT-01`). | `Recall@FPR=1% >= 80%` trên dữ liệu ngân hàng VN; `<2 phút` tạo gói chứng cứ. |
| **Phase 4 — Enterprise v2** | Tháng 4–9 | Tầng 2.5 Headless Chromium có chọn lọc cho trang JS-cloaking (`<2KB` HTML); Đồ thị CT-pDNS (`M5`) khi có nguồn dữ liệu; Tích hợp SOAR/SIEM. | Giữ tỷ lệ crawl <35% trong khi bắt được trang React/Turnstile cloaking. |

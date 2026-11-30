# Assumptions & Blockers — Giả định, Điểm chưa Xác minh & Điểm Nghẽn

## 1. Các quyết định nghiệp vụ do Agent tự thiết lập trong phạm vi Q1
- Chọn bộ thương hiệu hư cấu (`FinFlow Pay`, `VietNova Bank`, `CoffeeHouse Partner`) và tên miền kiểm thử chuẩn RFC 2606 (`.example`) để tuyệt đối không gây nhầm lẫn với MoMo hay ngân hàng thật.
- Tách biệt cấu trúc thẻ DOM giữa `KIT_A` (`<header>/<nav>/<main>/<section>/<aside>/<footer>`) và `KIT_B` (`<div>/<table>/<dl>/<ul>`) để `M3` SimHash 64-bit có căn cứ kỹ thuật phân tách rõ ràng.
- Giữ `artifact_hash = null` trong các ví dụ JSON tổng hợp thay vì tạo chuỗi SHA-256 giả khi Kiệt chưa dựng file HTML fixture thật.

## 2. Những điểm chưa xác minh & Giới hạn của bộ 8 Fixture
- Bộ 8 mẫu tổng hợp chỉ phục vụ kiểm thử chức năng và kịch bản nghiệp vụ, **không** dùng để chứng minh độ chính xác (accuracy/recall/FPR) tổng quát của hệ thống.
- `MS05` chứng minh giới hạn thực tế của `M4A`: khi thiếu tín hiệu văn bản, `M4A` trả về `UNATTRIBUTED` (không dùng Computer Vision/OCR để đọc ảnh SVG).
- Chưa xác minh thực tế phản hồi của mô hình `M1`/`M2` đã huấn luyện trên PhreshPhish (83,7% tiếng Anh) khi chạy trên 8 trang tiếng Việt tổng hợp — cần Nam chạy đo thực tế sau `K1.2`.

## 3. Tính năng chưa có trong Repository (Blockers cho Live Demo)
1. **8 Mock Site HTML Fixtures (`FIXTURE_NOT_BUILT`):** Phụ thuộc Kiệt hoàn thành Task `K1.2`.
2. **Synthetic URL-to-Fixture Resolver:** Phụ thuộc Nam bổ sung lớp ánh xạ `synthetic_url -> fixture_reference` khi chạy kiểm thử `M1 -> M2`.
3. **Backend FastAPI, Isolated Static Fetcher, SOC UI & `M4B` Evidence Compiler/PDF Exporter (`PLANNED` / `BLOCKED`):** Chưa có code triển khai trong repository; do đó mọi kiểm thử end-to-end Live UI/PDF hiện ở trạng thái `BLOCKED`.

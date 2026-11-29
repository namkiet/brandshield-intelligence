# Reference Brand Kit — Hướng dẫn Tích hợp cho Nam & Kiệt (Q2)

## 1. Hợp đồng Loader Thực tế (`visual_matcher.py` & `brands.json`)
- **Tier 2 (`visual_matcher.py` trên `feat/be-ai-tiers`):** Nạp 1 file ảnh `<brand_id>.png` cho mỗi `id` trong `brands.json`, tự động pad vuông nền trắng và chạy embedding **SigLIP 2**.
- **Phát hiện kiểm toán quan trọng:** Trong 12 starter PNGs mà Nam tải tự động từ Google Favicon trên `feat/be-ai-tiers`, có **5 icon độ phân giải rất thấp (`32x32` đến `48x48`)**: `agribank` (`32x32`), `vpbank` (`32x32`), `vietcombank` (`48x48`), `techcombank` (`48x48`), `sacombank` (`48x48`). Cần thay thế bằng logo chính thức `>= 256px` từ Press Kit chính chủ (chỉ nạp cục bộ/HF Space, **không** tái phân phối thương hiệu lên Git công khai khi chưa có quyền tái phân phối).

## 2. Danh sách File trong `benchmark/reference_brands/`
- `brands.verified.json`: Từ điển & Allowlist đã kiểm chứng (khớp 100% schema `backend/app/data/brands.json`). **Nam** review rồi copy vào `backend/app/data/brands.json` nếu đồng ý.
- `official_domains.csv`: Danh sách tên miền chính chủ đã xác minh ngày 29/11/2026.
- `brand_sources.csv`: Nguồn chủ sở hữu quyền thương hiệu (không suy diễn quan hệ đối tác nếu chưa có nguồn công khai).
- `logo_manifest.csv`: Kiểm kê chính xác kích thước, SHA-256 và trạng thái bản quyền của 12 starter PNGs trên `feat/be-ai-tiers`.

# Schemas Directory — Phân loại Chính xác 3 Nhóm Schema

Theo quy tắc quản trị tri thức của BrandShield, mọi schema trong thư mục này được gắn nhãn rõ ràng:

| Thư mục / File | Phân loại bắt buộc | Mô tả |
| :--- | :--- | :--- |
| [datasets/observed_phreshphish_schema.json](datasets/observed_phreshphish_schema.json) | **`OBSERVED SOURCE SCHEMA`** | Kiểm tra trực tiếp từ 5.000 bản ghi tải thật của `DS-02-PHRESHPHISH` (CC-BY-4.0). |
| [database/proposed_schema.sql](database/proposed_schema.sql) | **`PROPOSED APPLICATION SCHEMA`** | Thiết kế PostgreSQL đề xuất cho MVP — **chưa triển khai migration thực tế**. |
| [api/proposed_openapi.yaml](api/proposed_openapi.yaml) | **`PROPOSED API CONTRACT`** | Thiết kế REST API đề xuất cho FastAPI — **chưa triển khai server thực tế**. |

> **Lưu ý:** Hiện chưa có **`IMPLEMENTED DATABASE SCHEMA`** nào vì dự án đang ở giai đoạn bàn giao thiết kế & prototype ML sang đội phát triển MVP.

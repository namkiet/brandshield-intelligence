# 05. Đặc tả API Đề xuất (API Specification — PROPOSED)

> **Trạng thái:** `PROPOSED API CONTRACT` — Chưa triển khai FastAPI server. Đặc tả OpenAPI 3.0 đầy đủ nằm tại [schemas/api/proposed_openapi.yaml](../../schemas/api/proposed_openapi.yaml).

## Các Endpoint cốt lõi cho MVP

| Method | Endpoint | Chức năng | Ghi chú bảo mật |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/urls/analyze` | Đẩy 1 hoặc batch URL vào `M1 -> M2 -> M3 -> M4A` | Rate-limit, xác thực API Key / JWT |
| `GET` | `/api/v1/soc/queue` | Lấy danh sách cảnh báo cần duyệt (~11,25% ca mơ hồ + ca đã gom Kit) | RBAC: chỉ vai trò `SOC_ANALYST` |
| `POST` | `/api/v1/soc/alerts/{alert_id}/decision` | Chuyên viên SOC bấm **1-Click Approve / Reject** và gán nhãn thật | Ghi audit log bắt buộc; đẩy nhãn vào vòng Delayed ACI |
| `GET` | `/api/v1/kits/{kit_bucket}` | Xem danh sách các tên miền cùng Phishing Kit trong 30 ngày | Hỗ trợ duyệt gỡ bỏ hàng loạt (Batch Takedown) |
| `POST` | `/api/v1/brands` | Khai báo/cập nhật Brand Dictionary Zero-Shot & Whitelist | RBAC: vai trò `ADMIN` |
| `GET` | `/api/v1/health/aci` | Theo dõi ngưỡng `alpha_t`, tỷ lệ crawl và tỷ lệ chuyển SOC hiện tại | Giám sát Concept Drift |

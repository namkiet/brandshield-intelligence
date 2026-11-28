# 06. Cấu trúc Cơ sở Dữ liệu (Database Schema — PROPOSED)

> **Phân loại bắt buộc:** Toàn bộ bảng dưới đây thuộc nhóm **`PROPOSED APPLICATION SCHEMA`** (thiết kế cho MVP PostgreSQL, **chưa có migration chạy thật**). File SQL đầy đủ nằm tại [schemas/database/proposed_schema.sql](../../schemas/database/proposed_schema.sql).

## Sơ đồ Thực thể — Quan hệ (Database ERD)

```mermaid
erDiagram
    BRAND_PROFILES ||--o{ URL_ALERTS : "protects"
    KIT_CLUSTERS ||--o{ URL_ALERTS : "groups"
    URL_ALERTS ||--o| TAKEDOWN_PACKETS : "generates"
    URL_ALERTS ||--o{ SOC_DECISION_LOGS : "audited_by"

    BRAND_PROFILES {
        uuid brand_id PK
        text brand_name
        jsonb aliases_json
        jsonb official_domains_json
        timestamptz created_at
    }
    KIT_CLUSTERS {
        bigint kit_bucket PK
        text simhash_hex
        boolean is_benign_template
        int site_count_30d
        timestamptz first_seen_at
        timestamptz last_seen_at
    }
    URL_ALERTS {
        uuid alert_id PK
        text url
        text apex_domain
        float p1_url_score
        float p2_html_score
        text verdict
        bigint kit_bucket FK
        uuid predicted_brand_id FK
        float brand_confidence
        timestamptz ingested_at
    }
    TAKEDOWN_PACKETS {
        uuid packet_id PK
        uuid alert_id FK
        text channel_type
        jsonb evidence_json
        text approval_status
        text approved_by
        timestamptz approved_at
    }
    SOC_DECISION_LOGS {
        uuid log_id PK
        uuid alert_id FK
        text analyst_id
        text ground_truth_label
        boolean is_random_audit
        timestamptz decided_at
    }
```

## Ghi chú thiết kế quan trọng
- **Không lưu toàn bộ HTML độc hại trong bảng chính:** Nếu cần lưu bằng chứng chụp tĩnh phục vụ pháp lý, nén và mã hóa trên Object Storage cô lập (S3/MinIO) có TTL 90 ngày, chỉ lưu `sha256` và metadata trích xuất trong PostgreSQL.
- **Bảng `SOC_DECISION_LOGS`:** Là nguồn dữ liệu gốc (Ground Truth) nuôi vòng cập nhật **Delayed-Feedback Online ACI** và **tái huấn luyện LightGBM hàng tháng**.

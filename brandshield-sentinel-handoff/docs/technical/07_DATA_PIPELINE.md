# 07. Luồng Dữ liệu (Data Pipeline)

## Sơ đồ Data Pipeline (Offline Training + Online Inference)

```mermaid
flowchart LR
    subgraph OFFLINE["Offline Training & Calibration (Monthly)"]
        DS["DS-02-PHRESHPHISH +<br/>SOC Verified Logs"] --> SPLIT["Strict Temporal +<br/>eTLD+1 Disjoint Split"]
        SPLIT --> TR["Train M1 & M2 LightGBM"]
        SPLIT --> CAL["Init ACI Buffers (200/class)<br/>& Benign-Template Blocklist"]
    end

    subgraph ONLINE["Online Streaming Inference (Real-time)"]
        STREAM["URL Stream"] --> FEAT1["URL Feature Extractor"] --> M1_INF["M1 Inference"]
        M1_INF -->|"Uncertain"| FETCH["Isolated Static Fetcher"] --> FEAT2["DOM Feature Extractor"] --> M2_INF["M2 + ACI Gate"]
        M2_INF --> SIM["M3 SimHash LSH"] --> BRAND["M4 Zero-Shot Brand + RDAP"]
    end

    TR -.-> M1_INF
    TR -.-> M2_INF
    CAL -.-> M2_INF
    CAL -.-> SIM
```

## Quy tắc chống Data Leakage bắt buộc trong Pipeline
1. **Tuyệt đối không chia ngẫu nhiên (random split):** Mọi tập train/calibration/test phải chia theo **mốc thời gian (`date`)** và loại bỏ toàn bộ bản ghi có chung tên miền gốc (`eTLD+1`) giữa train và test.
2. **Deduplication bắt buộc:** Loại bỏ URL trùng lặp (như đã phát hiện 49,68% trùng lặp ở `DS-03-HF-PHISHING-URL`) trước khi huấn luyện.
3. **Benign-Template Blocklist:** Chỉ được xây dựng từ tập web sạch của quá khứ (Train/Tranco), không nhìn trộm tập Test.

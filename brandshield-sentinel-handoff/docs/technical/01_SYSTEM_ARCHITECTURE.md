# 01. Kiến trúc Hệ thống (System Architecture)

> **Trạng thái rõ ràng:** Lõi ML (`M1`, `M2`, `M3`, `M4A`) đang ở mức **`PROTOTYPED`** (Python scripts chạy thật trên CPU). Các thành phần Backend API, PostgreSQL, Redis, Static Fetcher Container và SOC UI là **kiến trúc đề xuất (`PROPOSED`)** để đội Engineering dựng MVP.

## Sơ đồ Kiến trúc Tổng thể (High-Level Architecture)

```mermaid
flowchart LR
    subgraph INGEST["1. Ingestion Layer (PROPOSED)"]
        CT["CT Logs / OpenPhish"]
        API_IN["REST API / Webhook"]
    end

    subgraph CORE["2. Zero-LLM CPU Inference Core (PROTOTYPED)"]
        M1["M1: Zero-Crawl URL Router<br/>(LightGBM + Char n-gram)"]
        FETCH["Isolated Static HTML Fetcher<br/>(No JS, SSRF-Safe Container)"]
        M2["M2: Static HTML Classifier<br/>+ Delayed-Feedback Online ACI"]
        M3["M3: Guarded SimHash LSH<br/>(30d Window + Benign Blocklist)"]
        M4["M4: Zero-Shot Brand Dict<br/>+ Evidence Compiler"]
    end

    subgraph STORAGE["3. Data Layer (PROPOSED)"]
        PG[("PostgreSQL<br/>(Alerts, Kits, Brands, Audit)")]
        RD[("Redis<br/>(SimHash Buckets, Blocklist)")]
    end

    subgraph UI["4. Human-in-the-loop Layer (PROPOSED)"]
        SOC["SOC Review Queue & 1-Click Gate"]
        OUT["VNNIC / Registrar / Web Risk"]
    end

    CT --> M1
    API_IN --> M1
    M1 -->|"~19.7% Uncertain / Cloud"| FETCH --> M2
    M1 -->|"~80.3% Clear"| PG
    M2 -->|"Flagged"| M3 --> M4 --> SOC
    M2 -->|"~11.3% Uncertain"| SOC
    M3 <--> RD
    M4 <--> PG
    SOC -->|"1-Click Approve"| OUT
    SOC -->|"Delayed Labels (24-48h)"| M2
```

## Giải thích 2 lớp
- **Nghiệp vụ:** Hệ thống phân tầng giúp chỉ tốn tài nguyên mạng/máy chủ cho khoảng 20% đường dẫn thực sự khó, đồng thời đảm bảo mọi quyết định gỡ bỏ đều qua mắt chuyên viên SOC.
- **Kỹ thuật:** Tách biệt hoàn toàn vùng tải HTML không tin cậy (`Isolated Static HTML Fetcher`) khỏi vùng cơ sở dữ liệu nội bộ (`PostgreSQL`/`Redis`). Toàn bộ inference chạy trên CPU thông thường, không cần GPU và không gọi paid LLM API.

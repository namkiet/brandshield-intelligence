# 06. Ánh xạ Dataset sang Module (Dataset-to-Module Mapping)

| Module | Trạng thái dữ liệu | Dataset nguồn | Trường dữ liệu bắt buộc | Giao thức chia tập (Evaluation Split) |
| :--- | :---: | :--- | :--- | :--- |
| `M1` Zero-Crawl URL Router | `READY` | `DS-02-PHRESHPHISH`, `DS-07-TRANCO`, `DS-06-OPENPHISH` | `url`, `domain`, `label`, `date` | Temporal (2024→2025) + `eTLD+1` disjoint |
| `M2` Static-HTML Cascade + ACI | `READY` | `DS-02-PHRESHPHISH` | `url`, `html`, `label`, `date` | Temporal (60/20/20) + `eTLD+1` disjoint + 40-step label lag |
| `M3` Guarded SimHash Kit Clustering | `READY` | `DS-02-PHRESHPHISH` | `html`, `label`, `date` | Blocklist học trên Train benign; test collision trên Future Test benign |
| `M4A` Zero-Shot Brand Attribution | `READY` | `DS-02-PHRESHPHISH` | `url`, `html`, `target` | Temporal + `eTLD+1` disjoint trên 9 thương hiệu có `>=15` mẫu |
| `M4B` VNNIC Evidence Compiler | `PARTIALLY READY` | `DS-02-PHRESHPHISH` (HTML) + thiếu log registrar | `url`, `html`, `target`, live RDAP | Kiểm tra độ đầy đủ offline; đo tỷ lệ duyệt đơn ở Pilot |
| `M5/M6/M7/M8` (v2 Roadmap) | `BLOCKED` | Thiếu pDNS, cloaking pairs, 90d snapshots, SOC logs | — | Đã loại khỏi MVP |

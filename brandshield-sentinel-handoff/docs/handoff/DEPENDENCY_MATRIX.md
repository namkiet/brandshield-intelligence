# Dependency Matrix — Bản đồ Phụ thuộc Triển khai MVP

```mermaid
flowchart LR
    BS01["BS-01: EXP-P2-03<br/>(Monthly Retrain + ACI)"] --> BS03["BS-03: M1+M2 Service"]
    BS02["BS-02: FastAPI + PG + Redis"] --> BS03
    BS02 --> BS04["BS-04: SSRF-Safe Fetcher"]
    BS03 --> BS05["BS-05: M3 SimHash Redis"]
    BS04 --> BS05
    BS05 --> BS06["BS-06: M4 Brand & VNNIC Packet"]
    BS06 --> BS07["BS-07: SOC UI & 1-Click Gate"]
    BS08["BS-08: 10 WTP Interviews<br/>(Awaiting Approval)"] --> BS09["BS-09: 30-Day VN Bank Pilot"]
    BS07 --> BS09
```

- **Đường găng kỹ thuật (Critical Path):** `BS-01` & `BS-02` (chạy song song Tuần 1–2) → `BS-03` & `BS-04` → `BS-05` → `BS-06` → `BS-07` → `BS-09`.
- **Đường găng thương mại:** `BS-08` chạy song song ngay từ Tuần 1 để chốt khách hàng cho `BS-09`.

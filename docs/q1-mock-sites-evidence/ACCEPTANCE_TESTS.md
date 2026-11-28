# Acceptance Tests & QA Validation Summary (Task Q1)

## 1. Kết quả Kiểm tra Tự động Q1 (Đã chạy thực tế)
- **Ground Truth (`data/mock_ground_truth.csv`):** `PASS` — đúng 8 dòng (`5 PHISH`: `KIT_A` 3, `KIT_B` 2; `3 BENIGN`), 0 URL thật, 0 PII.
- **Cluster Relationships (`data/expected_cluster_relationships.csv`):** `PASS` — đúng 28 cặp (`4 SAME_KIT`, `6 DIFFERENT_KIT`, `15 PHISH_BENIGN_SEPARATED`, `3 BENIGN_BENIGN_NOT_APPLICABLE`).
- **JSON Schema Draft 2020-12 (`schemas/evidence_pack.schema.json`):** `PASS` — 4/4 ví dụ (`single_case.json`, `kit_cluster.json`, `incomplete_evidence.json`, `rejected_case.json`) hợp lệ 100%, đều có `is_synthetic = true` và `submission_status` thuộc `NOT_SENT` / `SIMULATION_ONLY`.
- **Safety & Anti-Leakage (`MS01–MS08`):** `PASS` — 8/8 spec có banner MoMo Tech Contest, không có form/OTP/QR/JS, `MS05` có 0 lần xuất hiện chuỗi `"finflow"`.

## 2. Trạng thái 16 Test Suites (`TS01–TS16`)
| Nhóm Test Suite | Trạng thái | Ghi chú |
| :--- | :---: | :--- |
| `TS01–TS04`, `TS12–TS15`, `TC-TS16-01` (Đặc tả, An toàn, Data, Schema, Gate, Handoff) | **`PASS` (9)** | Đã xác minh trực tiếp trên bộ tài liệu Q1. |
| `TS05–TS11` (Kiểm thử Pipeline `M1–M4A` trên 8 Fixture) | **`NOT_RUN` (7)** | Chờ Kiệt dựng 8 fixture (`K1.2`) và Nam chạy ánh xạ `synthetic_url`. |
| `TC-TS16-02` (Live API/UI & `M4B` PDF Export) | **`BLOCKED` (1)** | Chờ triển khai Backend FastAPI, SOC UI và `M4B`. |

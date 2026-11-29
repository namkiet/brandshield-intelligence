# Acceptance Tests & QA Validation Summary (Task Q1 — Reconciled)

## 1. Kết quả Kiểm tra Tự động & Đối chiếu Q1 (Đã chạy thực tế)
- **Ground Truth (`data/mock_ground_truth.csv`):** `PASS` — 8 dòng khớp 100% `mock_1`..`mock_8` trong `shared/api_contract.json` (`5 IMPOSTOR_SUSPECTED`, `2 BENIGN`, `1 ABSTAIN_NEEDS_REVIEW`), 0 URL phishing thật, 0 PII.
- **Manifest (`data/mock_sites_manifest.json`):** `PASS` — 8 URLs `https://namkiet.github.io/brandshield-intelligence/case-1-.../` .. `case-8-.../`, khớp `mock-sites/test_mock_sites.py`.
- **Evidence Fields (`data/evidence_fields.csv`):** `PASS` — 37 trường đối chiếu trực tiếp với `backend/app/schemas.py` (`ScanResponse`, `CaptureInfo`, `Layer1Lexical`, `Layer2Visual`, `Layer3Intention`, `ReviewRequest`), phân rõ `IMPLEMENTED_MVP` và `ROADMAP_V2`.
- **Safety & Anti-Leakage (`mock-sites/test_mock_sites.py`):** `PASS` — 8/8 trang có banner MoMo Tech Contest, `noindex`, `preventDefault`, không thu thập dữ liệu thật.
- **Legacy Sentinel v1.4 (`MS01–MS08`):** Được giữ lại làm tài liệu tham khảo lịch sử với nhãn `LEGACY / SUPERSEDED FOR MVP` (xem [Q1_RECONCILIATION.md](Q1_RECONCILIATION.md)).

## 2. Trạng thái Kiểm thử Tích hợp (MVP Alignment)
| Nhóm Kiểm thử | Trạng thái | Ghi chú |
| :--- | :---: | :--- |
| `Q1-DOC-01..04` (Reconciliation, Mock Truth, Manifest, Evidence Fields) | **`PASS`** | Xác minh tự động 100% khớp `shared/api_contract.json` và `schemas.py`. |
| `K1.2-SAFETY` (`mock-sites/test_mock_sites.py`) | **`PASS`** | Đã được Kiệt triển khai và xác minh trên `main`. |
| `E2E-PIPELINE` (Live `POST /api/scan` trên `mock_1`..`mock_8`) | **`PENDING_INTEGRATION`** | Đợi merge nhánh `feat/be-ai-tiers` + `feat/fe-k2-case-detail` của Nam và Kiệt. |

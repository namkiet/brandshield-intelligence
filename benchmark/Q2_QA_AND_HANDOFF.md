# Q2 QA Validation & Developer Handoff (`docs/quang-q1-q2-alignment`)

**Ngày kiểm tra:** 29/11/2026 | **Base Commit:** `f983e8a` (`main`)

## 1. Kết quả Single-Pass QA
| Kiểm tra | Kết quả | Chi tiết |
| :--- | :---: | :--- |
| **Q1 Reconciliation** | `PASS` | Đã đối chiếu `D01`, `D02`, `mock_ground_truth.csv`, `mock_sites_manifest.json`, `evidence_fields.csv`, thêm `Q1_RECONCILIATION.md`; giữ `MS01–MS08` cũ là `LEGACY`. |
| **Q2 Evaluation Dataset (`benchmark/ground_truth.csv`)** | `PASS` | `123` mẫu (`50 IMPOSTOR`, `72 BENIGN`, `1 AMBIGUOUS`/`NEEDS_LABEL_CONFIRMATION`), `8` synthetic fixtures, `115` real data, `123` unique `sample_id`, `domain_group` đầy đủ, 0 URL phishing sống hay raw HTML độc hại. |
| **Modality Eligibility (Trung thực)** | `PASS` | `tier1_eligible = 123`, `tier3_eligible = 98`, `tier2_eligible = 0`, `full_pipeline_eligible = 0` *(do PhreshPhish không có screenshot)*. |
| **Reference Brand Kit (`benchmark/reference_brands/`)** | `PASS` | `brands.verified.json` khớp 100% schema `backend/app/data/brands.json` (12 thương hiệu); `logo_manifest.csv` ghi nhận chính xác hash/kích thước của 12 starter PNGs trên `feat/be-ai-tiers` (phát hiện 5 icon `32px–48px` cần thay); không redistribute trademark PNGs chưa rõ bản quyền. |
| **Data Compliance & Evaluation Protocol** | `PASS` | Đủ `DATA_COMPLIANCE.md` (NĐ 13/2023, `the-le-cuoc-thi.pdf`) và `EVALUATION_PROTOCOL.md`. |
| **Git Scope Protection** | `PASS` | **0** file thay đổi trong `frontend/`, `backend/`, `shared/`, `mock-sites/`, `.github/`, root `README.md`, hoặc `benchmark/README.md`. |

## 2. Hướng dẫn Tích hợp cho Nam (`N3.1` & `N2.1`)
- **Chạy benchmark (`N3.1`):** Dùng `benchmark/ground_truth.csv` và `benchmark/EVALUATION_PROTOCOL.md` (lọc `tier1_eligible == true` cho Tier 1; `tier3_eligible == true` cho Tier 3; dùng `domain_group` cho `GroupKFold`; tách riêng `synthetic_mock_sites`).
- **Cập nhật Brand Dictionary:** Kiểm tra `benchmark/reference_brands/brands.verified.json`; nếu đồng ý, copy vào `backend/app/data/brands.json`.
- **Thay thế 5 logo độ phân giải thấp trên `feat/be-ai-tiers`:** `agribank` (`32x32`), `vpbank` (`32x32`), `vietcombank` (`48x48`), `techcombank` (`48x48`), `sacombank` (`48x48`) — thay cục bộ bằng bản `>= 256px` từ Press Kit chính chủ.

## 3. Hướng dẫn cho Kiệt (`K1.2` & `K2.1`)
- Đối chiếu `docs/q1-mock-sites-evidence/D02_EVIDENCE_PACK_SPECIFICATION.md` và `data/evidence_fields.csv` với màn hình Case Detail (`feat/fe-k2-case-detail`).
- Dùng đoạn khai báo sẵn trong mục 4 của `benchmark/DATA_COMPLIANCE.md` khi đóng gói README cuối cuộc thi.

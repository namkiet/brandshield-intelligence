# BrandShield — Tài liệu Đặc tả Q1 (Đã Đối chiếu với MVP Thực tế)

- **Người phụ trách:** Quang (Task `Q1`) | **Cập nhật:** 29/11/2026 (`2.0.0-aligned`)
- **Kiến trúc thực tế:** **BrandShield Intelligence — Multi-Modal 3-Tier** (`Tier 1 Lexical` + `Tier 2 SigLIP 2 Visual` + `Tier 3 DOM Intention` + `Playwright SafeSandboxScanner` + `Gemini/Groq Summary`).
- **Đối chiếu thay đổi:** Xem [Q1_RECONCILIATION.md](Q1_RECONCILIATION.md).

---

## 1. Tài liệu Đặc tả Chính (Đã chuẩn hóa theo `shared/api_contract.json` & `backend/app/schemas.py`)
1. [D01_MOCK_SITES_SPECIFICATION.md](D01_MOCK_SITES_SPECIFICATION.md) — Đặc tả 8 Mock Sites thực tế của Kiệt (`case-1-momo-otp-impostor`..`case-8-ambiguous-abstain` trên `gh-pages`), giữ bộ `MS01–MS08` cũ trong `mock-sites-detail/` ở trạng thái `LEGACY / SUPERSEDED FOR MVP`.
2. [D02_EVIDENCE_PACK_SPECIFICATION.md](D02_EVIDENCE_PACK_SPECIFICATION.md) — Đặc tả Evidence Fields & Evidence Pack bám sát `schemas.py` (`IMPLEMENTED_ON_MAIN`, `IMPLEMENTED_ON_FEATURE_BRANCH`, `PLANNED`, `NOT_SUPPORTED`).
3. [DEVELOPER_HANDOFF.md](DEVELOPER_HANDOFF.md), [ACCEPTANCE_TESTS.md](ACCEPTANCE_TESTS.md), [ASSUMPTIONS_AND_BLOCKERS.md](ASSUMPTIONS_AND_BLOCKERS.md) — Tài liệu bàn giao kỹ thuật, tiêu chí kiểm thử và giả định/rào cản.

---

## 2. Tài liệu Con D02 — Evidence Pack Detail (`evidence-pack-detail/`)
- [evidence-pack-detail/EVIDENCE_FIELD_DATA_DICTIONARY.md](evidence-pack-detail/EVIDENCE_FIELD_DATA_DICTIONARY.md) — Từ điển dữ liệu 37 trường bằng chứng (khớp `data/evidence_fields.csv` & `schemas.py`).
- [evidence-pack-detail/EVIDENCE_SOURCE_MAPPING.md](evidence-pack-detail/EVIDENCE_SOURCE_MAPPING.md) — Ánh xạ 37 trường với tệp nguồn/hàm trên `origin/main`, `origin/feat/be-ai-tiers`, `origin/feat/fe-k2-case-detail`.
- [evidence-pack-detail/RECIPIENT_REQUIREMENTS.md](evidence-pack-detail/RECIPIENT_REQUIREMENTS.md) — Yêu cầu báo cáo phòng vệ theo nhóm tiếp nhận (VNNIC / Registrar / Hosting / MoMo SecOps).
- [evidence-pack-detail/PDF_REPORT_TEMPLATE.md](evidence-pack-detail/PDF_REPORT_TEMPLATE.md) — Mẫu biên bản PDF (`SPECIFICATION / PLANNED` — chưa implement trong MVP).
- [evidence-pack-detail/EMAIL_DRAFT_TEMPLATE.md](evidence-pack-detail/EMAIL_DRAFT_TEMPLATE.md) — Mẫu thư nháp báo cáo phòng vệ (`SIMULATION_ONLY / NEVER AUTO-SEND`).
- [evidence-pack-detail/APPROVAL_GATE_SPEC.md](evidence-pack-detail/APPROVAL_GATE_SPEC.md) — Đặc tả Cổng Phê duyệt Human-in-the-Loop (`PENDING`, `CONFIRMED_IMPOSTOR`, `MARKED_BENIGN`, `FOLLOW_UP`).

---

## 3. Dữ liệu & JSON Schema (`data/` & `schemas/`)
- [data/mock_ground_truth.csv](data/mock_ground_truth.csv) & [data/mock_sites_manifest.json](data/mock_sites_manifest.json) — Ground Truth và Manifest khớp 8 site thực tế.
- [data/evidence_fields.csv](data/evidence_fields.csv) — Bảng tra cứu 37 trường dữ liệu thực tế & roadmap.
- [schemas/README.md](schemas/README.md) — Đối chiếu giữa MVP `ScanResult` và Legacy Sentinel v1.4 `evidence_pack.schema.json`.
- [schemas/evidence_pack.schema.json](schemas/evidence_pack.schema.json) — Draft JSON Schema (`LEGACY / SENTINEL v1.4`).
- Ví dụ hợp lệ tại `schemas/examples/`:
  - [single_case.json](schemas/examples/single_case.json)
  - [incomplete_evidence.json](schemas/examples/incomplete_evidence.json)
  - [rejected_case.json](schemas/examples/rejected_case.json)
  - [human_review_required.json](schemas/examples/human_review_required.json)
  - [kit_cluster.json](schemas/examples/kit_cluster.json) *(`LEGACY / NON-MVP`)*

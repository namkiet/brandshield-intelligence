# BrandShield — Tài liệu Đặc tả Q1 (Đã Đối chiếu với MVP Thực tế)

- **Người phụ trách:** Quang (Task `Q1`) | **Cập nhật:** 29/11/2026 (`2.0.0-aligned`)
- **Kiến trúc thực tế:** **BrandShield Intelligence — Multi-Modal 3-Tier** (`Tier 1 Lexical` + `Tier 2 SigLIP 2 Visual` + `Tier 3 DOM Intention` + `Playwright SafeSandboxScanner` + `Gemini/Groq Summary`).
- **Đối chiếu thay đổi:** Xem [Q1_RECONCILIATION.md](Q1_RECONCILIATION.md).

## Danh mục Tài liệu Q1 (Đã chuẩn hóa theo `shared/api_contract.json` & `schemas.py`)
1. [D01_MOCK_SITES_SPECIFICATION.md](D01_MOCK_SITES_SPECIFICATION.md) — Đặc tả 8 Mock Sites thực tế của Kiệt (`case-1-momo-otp-impostor`..`case-8-ambiguous-abstain` trên `gh-pages`), giữ bộ `MS01–MS08` cũ trong `mock-sites-detail/` ở trạng thái `LEGACY / SUPERSEDED FOR MVP`.
2. [D02_EVIDENCE_PACK_SPECIFICATION.md](D02_EVIDENCE_PACK_SPECIFICATION.md) — Mapping Evidence Fields bám sát `schemas.py` (`IMPLEMENTED_ON_MAIN`, `IMPLEMENTED_ON_FEATURE_BRANCH`, `PLANNED`, `NOT_SUPPORTED`).
3. [data/mock_ground_truth.csv](data/mock_ground_truth.csv) & [data/mock_sites_manifest.json](data/mock_sites_manifest.json) — Ground Truth và Manifest khớp 8 site thực tế.
4. [data/evidence_fields.csv](data/evidence_fields.csv) — Bảng tra cứu 37 trường dữ liệu thực tế & roadmap.
5. [DEVELOPER_HANDOFF.md](DEVELOPER_HANDOFF.md), [ACCEPTANCE_TESTS.md](ACCEPTANCE_TESTS.md), [ASSUMPTIONS_AND_BLOCKERS.md](ASSUMPTIONS_AND_BLOCKERS.md).

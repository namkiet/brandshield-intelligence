# BrandShield — Tài liệu Đặc tả Q1: 8 Mock Sites & Evidence Pack

- **Người phụ trách (Author):** Quang (Task `Q1`)
- **Kiến trúc tham chiếu:** BrandShield Sentinel v1.4 — `ARCH-C` (`M1`, `M2`, `M3`, `M4A`, `M4B`)
- **Repository đích:** `namkiet/brandshield-intelligence` (Branch: `docs/quang-q1-mock-sites-evidence`)
- **Người tiếp nhận:** Kiệt (Frontend & Mock Sites `K1.2`) và Nam (Backend & ML Pipeline)
- **Trạng thái:** `Q1_SPECIFICATION_COMPLETE` | `FIXTURE_NOT_BUILT` | `MVP_NOT_IMPLEMENTED`

---

## 1. Mục đích & Phạm vi Q1
Bộ tài liệu này cung cấp đầy đủ đặc tả nghiệp vụ, nội dung hiển thị (`FINAL COPY`), dữ liệu kiểm thử (`Ground Truth`, `Kit Clustering`, `Manifest`) và hợp đồng dữ liệu `Evidence Pack` để Kiệt dựng 8 Mock Sites an toàn và Nam tích hợp kiểm thử pipeline `M1–M4B` mà không cần tự suy diễn yêu cầu.

## 2. Danh sách Tài liệu Chính
| Tài liệu | Mục đích | Link |
| :--- | :--- | :--- |
| **D01 — Đặc tả 8 Mock Sites** | Tổng hợp 8 trang (`5 PHISH / 3 BENIGN`), `KIT_A` & `KIT_B`, quy tắc chống rò rỉ | [D01_MOCK_SITES_SPECIFICATION.md](D01_MOCK_SITES_SPECIFICATION.md) |
| **Chi tiết MS01–MS08 & An toàn** | `FINAL COPY` tiếng Việt, wireframe DOM và 13 quy tắc an toàn bắt buộc | [mock-sites-detail/SAFETY_REQUIREMENTS.md](mock-sites-detail/SAFETY_REQUIREMENTS.md) |
| **D02 — Đặc tả Evidence Pack** | 11 nhóm Evidence Fields (A–K), phân loại 3 trục, quy tắc thiếu dữ liệu | [D02_EVIDENCE_PACK_SPECIFICATION.md](D02_EVIDENCE_PACK_SPECIFICATION.md) |
| **Bàn giao Kiệt & Nam** | Lộ trình triển khai, Cross-Team Data Contract, phân biệt `PROTOTYPED`/`PLANNED` | [DEVELOPER_HANDOFF.md](DEVELOPER_HANDOFF.md) |
| **Kế hoạch Kiểm thử & QA** | 16 Test Suites (`TS01–TS16`) và kết quả kiểm tra tự động Q1 | [ACCEPTANCE_TESTS.md](ACCEPTANCE_TESTS.md) |
| **Giả định & Blockers** | Các quyết định thiết kế, giới hạn 8 fixture và hạng mục chờ MVP | [ASSUMPTIONS_AND_BLOCKERS.md](ASSUMPTIONS_AND_BLOCKERS.md) |
| **Dữ liệu Kiểm thử (`data/`)** | `mock_ground_truth.csv`, `mock_sites_manifest.json`, `expected_cluster_relationships.csv`, `evidence_fields.csv` | [data/mock_ground_truth.csv](data/mock_ground_truth.csv) |
| **JSON Schema & Ví dụ (`schemas/`)** | `evidence_pack.schema.json` (Draft 2020-12) và 4 ví dụ JSON tổng hợp | [schemas/evidence_pack.schema.json](schemas/evidence_pack.schema.json) |

---

## 3. Hướng dẫn Nhanh theo Vai trò

### Dành cho Kiệt (Task `K1.2` — Dựng 8 Mock Sites & UI Evidence Pack)
1. Đọc [mock-sites-detail/SAFETY_REQUIREMENTS.md](mock-sites-detail/SAFETY_REQUIREMENTS.md) *(bắt buộc gắn banner MoMo Tech Contest, cấm form submit/OTP/QR/JS)*.
2. Đọc [D01_MOCK_SITES_SPECIFICATION.md](D01_MOCK_SITES_SPECIFICATION.md) và `mock-sites-detail/MS01_SPEC.md`..`MS08_SPEC.md` để lấy `FINAL COPY` và cấu trúc DOM tách biệt `KIT_A` vs `KIT_B`.
3. Xem [DEVELOPER_HANDOFF.md](DEVELOPER_HANDOFF.md) (Mục Kiệt) để biết danh sách route `/demo/ms01-*`..`/demo/ms08-*` và giao diện Approval Gate.

### Dành cho Nam (Tích hợp Pipeline `M1–M4B` & Kiểm thử)
1. Đọc [DEVELOPER_HANDOFF.md](DEVELOPER_HANDOFF.md) (Mục Nam) và [mock-sites-detail/SCENARIO_COVERAGE_MATRIX.md](mock-sites-detail/SCENARIO_COVERAGE_MATRIX.md).
2. Nạp bộ dữ liệu trong `data/` (`mock_sites_manifest.json`, `mock_ground_truth.csv`, `expected_cluster_relationships.csv`).
3. Đối chiếu hợp đồng dữ liệu `Evidence Pack` tại [D02_EVIDENCE_PACK_SPECIFICATION.md](D02_EVIDENCE_PACK_SPECIFICATION.md) và [schemas/evidence_pack.schema.json](schemas/evidence_pack.schema.json).

---

## 4. Dependencies Quan trọng
1. **Task `K1.2` (Kiệt):** 8 trang HTML tĩnh chưa được dựng (`FIXTURE_NOT_BUILT`).
2. **Synthetic URL-to-Fixture Resolver (Nam):** Cần ánh xạ `synthetic_url` (`.example`) sang `fixture_reference` cục bộ (`/demo/ms01-*`) khi chạy kiểm thử `M1 -> M2`.
3. **MVP Backend / `M4B` (`PLANNED`):** FastAPI, Isolated Fetcher, SOC UI và `M4B` Evidence Compiler chưa có code triển khai trong repository.

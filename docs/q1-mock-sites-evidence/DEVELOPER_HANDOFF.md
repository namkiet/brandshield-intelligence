# Developer Handoff — Bàn giao cho Kiệt & Nam (Task Q1)

## 1. Bàn giao cho Kiệt (Frontend & 8 Mock Sites — Task `K1.2`)
1. Đọc [mock-sites-detail/SAFETY_REQUIREMENTS.md](mock-sites-detail/SAFETY_REQUIREMENTS.md) — gắn cố định banner `[TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST - KHÔNG THU THẬP DỮ LIỆU]`, cấm `<form>` submit, ô nhập OTP/PIN/mật khẩu, QR thanh toán, redirect ngoài.
2. Dán nguyên `FINAL COPY` từ `mock-sites-detail/MS01_SPEC.md`..`MS08_SPEC.md` vào 8 route `/demo/ms01-reward-study`..`/demo/ms08-safety-guide`.
3. Giữ đúng cấu trúc DOM theo nhóm Kit: `MS01–MS03` dùng chung khung `KIT_A` (`<header>/<nav>/<main>/<section>/<aside>/<footer>`); `MS04–MS05` dùng chung khung `KIT_B` (`<div>/<table>/<dl>/<ul>`); **riêng `MS05` tuyệt đối không chứa chuỗi `"FinFlow"`** để kiểm thử giới hạn `M4A`.
4. Bàn giao 8 đường dẫn fixture cục bộ cho Nam để chạy ánh xạ từ [data/mock_sites_manifest.json](data/mock_sites_manifest.json).

## 2. Bàn giao cho Nam (Backend / ML Pipeline `M1–M4B`)
1. **Module test được ngay ở mức Prototype CLI sau `K1.2`:** `M1` (URL Router), `M2` (Static HTML + Delayed Online ACI), `M3` (SimHash 64-bit + Benign Blocklist), `M4A` (Zero-Shot Brand Dict).
2. **Module mới chỉ có Specification (`PLANNED`):** `M4B` Evidence Compiler, FastAPI endpoints, Isolated Static Fetcher, Live RDAP.
3. **Synthetic URL Mapping:** Truyền `synthetic_url` (`.example`) từ `mock_sites_manifest.json` vào `M1`, lấy HTML tĩnh từ `fixture_reference` của Kiệt cho `M2`/`M3`/`M4A`. Không sửa model hay retrain trong phạm vi Q1.
4. **Evidence Contract:** Bám sát [schemas/evidence_pack.schema.json](schemas/evidence_pack.schema.json) và [data/evidence_fields.csv](data/evidence_fields.csv); khóa cứng `submission_status = "SIMULATION_ONLY"` khi `is_synthetic == true`.

## 3. Cross-Team Data Contract
| Req ID | Fixture | Input | Source Module | Output Field | Owner |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `REQ-01` | `MS01`–`MS08` | `synthetic_url` | `M1` (`PROTOTYPED`) | `url_risk_score`, `routing_decision` | Nam (ML) / Kiệt (UI) |
| `REQ-02` | `MS01`–`MS08` | Static HTML (`<=80KB`) | `M2` (`PROTOTYPED`) | `m2_verdict`, `m2_risk_score`, `conformal_output` | Nam (ML) / Kiệt (Fixture) |
| `REQ-03` | `MS01`–`MS05`, `MS08` | Flagged HTML | `M3` (`PROTOTYPED`) | `kit_cluster_id`, `simhash_64`, `benign_template_guard_status` | Nam (ML) / Kiệt (DOM) |
| `REQ-04` | `MS03`, `MS05`–`MS08` | URL + HTML | `M4A` (`PROTOTYPED`) | `target_brand`, `brand_confidence_score`, `attribution_status` | Nam (ML) / Kiệt (Copy) |
| `REQ-05` | `MS01`–`MS08` | Alert + RDAP + Kit | `M4B` (`PLANNED`) | `evidence_pack.json`, `approval_status`, `submission_status` | Nam (BE) / Kiệt (UI) |

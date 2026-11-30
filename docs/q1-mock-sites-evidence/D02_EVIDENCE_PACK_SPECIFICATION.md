# D02 — TÀI LIỆU ĐẶC TẢ EVIDENCE FIELDS & MẪU NỘI DUNG EVIDENCE PACK (MASTER SPECIFICATION)

**Phiên bản:** `1.0.0` | **Tham chiếu kiến trúc:** BrandShield Sentinel v1.4 (`ARCH-C` — `M1`, `M2`, `M3`, `M4A`, `M4B`) | **Trạng thái:** `SPECIFICATION_COMPLETE` (`M4B` đang ở trạng thái `PLANNED`)

---

## 1. Mục tiêu của Deliverable D02
1. Giúp **Kiệt** biết chính xác toàn bộ trường dữ liệu, thứ tự 9 mục hiển thị PDF/UI và quy tắc cổng duyệt 1-click (`APPROVAL_GATE_SPEC.md`) để thiết kế giao diện Evidence Pack.
2. Giúp **Nam** biết chính xác nguồn trích xuất từng trường từ `M1–M4A`, RDAP và SOC logs (`EVIDENCE_SOURCE_MAPPING.md`, `evidence_pack.schema.json`).
3. Đảm bảo mọi kết luận trong hồ sơ đều **tất định (deterministic)**, **không dùng paid LLM API**, gắn chặt với `evidence_id` quan sát được, và **tuyệt đối không tự động gửi đơn gỡ bỏ** khi chưa qua chuyên viên SOC phê duyệt.

## 2. Quy tắc Phân loại 3 Trục Độc lập (Bắt buộc)
Không trộn lẫn 3 trục sau trong schema hay giao diện:
- **Evidence Type (Bản chất bằng chứng):** `OBSERVED` (dữ liệu quan sát thực tế) | `DERIVED` (kết quả suy luận thuật toán — **không** trình bày như sự kiện đã xác minh) | `ANALYST_VERIFIED` (chuyên viên SOC đã kiểm chứng).
- **Availability Status (Trạng thái thu thập):** `AVAILABLE` | `NOT_PRESENT` | `NOT_COLLECTED` | `UNAVAILABLE` | `NOT_APPLICABLE` | `ERROR`.
- **Implementation Status (Trạng thái lập trình trong repo):** `IMPLEMENTED` | `PROTOTYPED` | `PROPOSED` | `PLANNED` | `UNKNOWN`.

## 3. Tóm tắt 11 Nhóm Evidence Fields (Nhóm A–K — Tổng cộng 78 trường)
*(Chi tiết 20 thuộc tính cho từng trường nằm tại [EVIDENCE_FIELDS_DATA_DICTIONARY.md](EVIDENCE_FIELDS_DATA_DICTIONARY.md) và [evidence_fields.csv](evidence_fields.csv).)*

| Nhóm | Tên nhóm | Số trường | P0 | P1 | P2 | Nguồn chính | Trạng thái Repo |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- | :--- |
| **A** | Case Identity | 10 | 6 | 4 | 0 | API / DB (`url_alerts`) | `PROPOSED` |
| **B** | URL & Network Observations | 13 | 5 | 6 | 2 | `M1` + Isolated Static Fetcher | `PROTOTYPED` / `PLANNED` |
| **C** | M1 URL Routing | 9 | 5 | 4 | 0 | `M1` URL LightGBM | `PROTOTYPED` |
| **D** | M2 Static HTML Evidence | 14 | 8 | 6 | 0 | `M2` HTML LightGBM + Online ACI | `PROTOTYPED` |
| **E** | M3 Kit Evidence | 12 | 5 | 7 | 0 | `M3` SimHash 64-bit + Blocklist | `PROTOTYPED` |
| **F** | M4A Brand Attribution | 8 | 5 | 3 | 0 | `M4A` Zero-Shot Brand Dict + SOC | `PROTOTYPED` |
| **G** | RDAP, Registrar & ASN | 9 | 2 | 7 | 0 | External RDAP/ASN Lookup | `PLANNED` |
| **H** | Evidence Integrity (+ Conditional Screenshot) | 12 | 5 | 5 | 2 | Artifact Store + SHA-256 | `PLANNED` |
| **I** | Grounded Technical Summary | 5 | 4 | 1 | 0 | `M4B` Deterministic Template | `PLANNED` |
| **J** | Human Review & Approval | 11 | 7 | 4 | 0 | SOC UI + `soc_decision_logs` | `PROPOSED` |
| **K** | Takedown Packet Metadata | 12 | 8 | 4 | 0 | `M4B` + `takedown_packets` | `PLANNED` |

## 4. Danh mục Tài liệu Con trong D02
- Data Dictionary đầy đủ: [EVIDENCE_FIELDS_DATA_DICTIONARY.md](EVIDENCE_FIELDS_DATA_DICTIONARY.md) & [evidence_fields.csv](evidence_fields.csv)
- Ánh xạ nguồn thực tế: [EVIDENCE_SOURCE_MAPPING.md](EVIDENCE_SOURCE_MAPPING.md)
- Yêu cầu công khai VNNIC / ICANN / Hosting: [RECIPIENT_REQUIREMENTS.md](RECIPIENT_REQUIREMENTS.md)
- Mẫu biên bản PDF 9 mục: [PDF_REPORT_TEMPLATE.md](PDF_REPORT_TEMPLATE.md)
- Mẫu Email nháp (Simulation Only): [EMAIL_DRAFT_TEMPLATE.md](EMAIL_DRAFT_TEMPLATE.md)
- Đặc tả Cổng Phê duyệt 1-Click: [APPROVAL_GATE_SPEC.md](APPROVAL_GATE_SPEC.md)
- JSON Schema Draft & 4 Ví dụ tổng hợp: [evidence_pack.schema.json](evidence_pack.schema.json) và thư mục `examples/`.

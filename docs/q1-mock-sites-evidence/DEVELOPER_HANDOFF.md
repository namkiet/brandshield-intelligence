# Developer Handoff — Bàn giao cho Kiệt & Nam (Task Q1 — Reconciled)

> **Lưu ý:** Tài liệu này đã được đối chiếu với code thực tế của đội trên `main` (`mock-sites/`, `shared/api_contract.json`, `backend/app/schemas.py`). Các đặc tả `MS01–MS08` cũ thuộc Sentinel v1.4 được đánh dấu `LEGACY / SUPERSEDED FOR MVP` (chi tiết tại [Q1_RECONCILIATION.md](Q1_RECONCILIATION.md)).

## 1. Bàn giao cho Kiệt (Frontend & 8 Mock Sites — `mock-sites/` & `feat/fe-k2-case-detail`)
1. **8 Mock Sites thực tế (`mock_1`..`mock_8`):** Đã được Kiệt triển khai tại `mock-sites/case-1-momo-otp-impostor/` .. `mock-sites/case-8-ambiguous-abstain/` và publish trên GitHub Pages, khớp 100% với `quick_sample_pills` trong `shared/api_contract.json`.
2. **An toàn (đã xác minh bởi `mock-sites/test_mock_sites.py`):** Cả 8 trang đều có banner `"TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST - KHÔNG THU THẬP DỮ LIỆU"`, `noindex`, `preventDefault` chặn submit form, và không chứa form/OTP/QR thu thập dữ liệu thật.
3. **Evidence Rendering (`evidence_fields.csv`):** UI trang Case Detail (`feat/fe-k2-case-detail`) bám theo schema thực tế trong `backend/app/schemas.py` (`capture`, `layer1_lexical`, `layer2_visual` với `BoundingBox` normalized `{x, y, w, h, label, confidence}` trong `[0.0, 1.0]`, `layer3_intention`, `verdict`, `confidence`, `review_status`). Lưu ý không dùng `[ymin, xmin, ymax, xmax]` nếu không chuyển đổi sang `{x, y, w, h}`.

## 2. Bàn giao cho Nam (Backend & Multi-Modal 3-Tier AI Pipeline — `feat/be-ai-tiers`)
1. **Kiến trúc thực tế:** 3 tầng độc lập (`layer1_lexical` LightGBM/XGBoost + RDAP, `layer2_visual` SigLIP 2 + YOLO-World/OWLv2, `layer3_intention` Qwen2.5-3B-Instruct 4-bit) thay thế cho `M1–M4B` (`SimHash`/`ACI` trong v1.4).
2. **Data Contract & Mock Mapping:** Dùng `mock_ground_truth.csv` và `mock_sites_manifest.json` (`mock_1`..`mock_8`) để đối chiếu đầu ra `verdict` (`IMPOSTOR_SUSPECTED`, `BENIGN`, `ABSTAIN_NEEDS_REVIEW`) trên 8 mock sites.
3. **Benchmark Q2 tiếp nối:** Toàn bộ dataset đánh giá mở rộng (123 mẫu) và 12 thương hiệu chuẩn đã sẵn sàng tại `benchmark/` (`ground_truth.csv`, `evaluation_manifest.csv`, `reference_brands/`).

## 3. Cross-Team Data Contract (Actual MVP)
| Req ID | Fixture / Scope | Input | Source Module (`schemas.py`) | Output Field chính | Owner |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `REQ-01` | `mock_1`–`mock_8` | URL (`https://namkiet.github.io/...`) | `CaptureInfo` + `Layer1Lexical` | `final_url`, `screenshot_base64`, `layer1_lexical.*` | Nam (BE) / Kiệt (UI) |
| `REQ-02` | `mock_1`–`mock_8` | Screenshot `1280x720` | `Layer2Visual` | `matched_brand`, `logo_similarity`, `bounding_box` | Nam (AI) / Kiệt (UI) |
| `REQ-03` | `mock_1`–`mock_8` | DOM / Text / Form | `Layer3Intention` | `llm_verdict`, `intent_summary`, `credential_harvest_signals` | Nam (AI) / Kiệt (UI) |
| `REQ-04` | `mock_1`–`mock_8` | Fusion 3 tầng | `ScanResponse` | `verdict`, `confidence`, `evidence_summary` | Nam (BE) / Kiệt (UI) |
| `REQ-05` | `mock_1`–`mock_8` | Analyst Review | `ReviewRequest` | `review_status` (`CONFIRMED_IMPOSTOR` / `FALSE_POSITIVE` / `PENDING`) | Kiệt (UI) / Nam (BE) |

# Q2 QA Validation & Developer Handoff (`docs/quang-q1-q2-alignment`)

**Ngày kiểm tra:** 29/11/2026 | **Base Commit:** `f983e8a` (`main`) | **Execution Mode:** Multi-Agent Parallel (Agent 00 Orchestrator + Agent 01, Agent 02, Agent 03)

## 1. Kết quả Independent QA (Agent 00)

| Hạng mục Kiểm tra | Trạng thái | Chi tiết xác minh thực tế |
| :--- | :---: | :--- |
| **Primary Multimodal Dataset (`benchmark/ground_truth.csv`)** | `PASS` | `132` mẫu (`99` LNU-Phish `CC-BY-NC-ND-4.0` + `25` VN benign/controls + `8` mock sites); 35 cột schema v2.0.0; `0` lỗi, `0` trùng lặp. |
| **Secondary Dataset (`benchmark/secondary_phreshphish_manifest.csv`)** | `PASS` | `123` mẫu (`90` PhreshPhish + `25` VN + `8` mock sites), đã nâng cấp PSL `tldextract==5.1.2` và tách nhãn phishing/impostor. |
| **Screenshots & HTML Pairing (`screenshot_manifest.csv`)** | `PASS` | `128 / 128` ảnh trên đĩa decode PIL thành công & khớp SHA-256 (`99` LNU-Phish + `21/25` VN live capture + `8/8` mocks); `107` HTML/DOM; `107` multimodal complete. |
| **PSL Domain Normalization (`validate_dataset.py`)** | `PASS` | `19/19` PSL unit tests PASS (`tldextract==5.1.2`); sửa `od.ua`, `wixsite.com`, `blogspot.com`, 3 IPv4 literals. |
| **Honest Ground Truth & Brand Labels** | `PASS` | Không bịa nhãn thương hiệu cho 40 mẫu phishing LNU-Phish (`brand_impersonation_label = UNKNOWN`, `label_status = NEEDS_LABEL_CONFIRMATION`); `MOCK-004` (`NEEDS_MAPPING`), `MOCK-008` (`AMBIGUOUS`). |
| **Reference Brand Kit (`benchmark/reference_brands/`)** | `PASS` (Local-Only Assets) | `12/12` thương hiệu khớp 8 top-level keys của `backend/app/data/brands.json`; `26` official domains DNS-verified; `12/12` logo mới độ phân giải cao (`>= 512px`) PIL+SHA-256 verified, thay toàn bộ 5 favicon `32–48px` (`redistribution_allowed = false`, lưu local-only). |
| **Data Leakage vs Nam Training Set** | `BLOCKED` | `0` trùng lặp nội bộ; chưa có training manifest trên `feat/be-ai-tiers` -> giữ `INDEPENDENCE_UNVERIFIED` cho dữ liệu công khai. |
| **Full Pipeline Runtime Readiness** | `PARTIAL` | `8/132` (`MOCK-001..008`) chạy được trực tiếp qua URL; `99` mẫu LNU-Phish cần Nam bổ sung offline replay adapter (`offline_adapter_required = 99`). |
| **Q1 Minimal Reconciliation** | `PASS` | Đã sửa tài liệu `BoundingBox` khớp `{x, y, w, h, label, confidence}` trong `schemas.py`; ghi rõ `mock_4`, `mock_8` và `8/8` mock screenshots. |
| **Git Scope & Developer Protection** | `PASS` | **0** file thay đổi trong `frontend/`, `backend/`, `shared/`, `mock-sites/`, `.github/`, `benchmark/evaluate.py`, root `README.md`, `benchmark/README.md`. |

## 2. Bàn giao cho Nam (AI / Backend — `N3.1` & `N2.1`)
1. **Dùng ngay cho Benchmark (`N3.1`):**
   - Primary multimodal manifest: `benchmark/ground_truth.csv` (`132` mẫu: `tier1=132`, `tier2=128`, `tier3=107`, `multimodal_complete=107`).
   - Secondary T1/T3 manifest: `benchmark/secondary_phreshphish_manifest.csv` (`123` mẫu PhreshPhish + VN + mock).
   - Quy trình & luật chấm: `benchmark/EVALUATION_PROTOCOL.md` (tách closed-set vs open-set, tách `synthetic_mock_sites`, dùng `domain_group` cho `GroupKFold`).
   - Tái lập dữ liệu: `python benchmark/prepare_dataset.py --help` (đã gỡ toàn bộ đường dẫn cục bộ cố định) và `python benchmark/capture_benign_screenshots.py`.
2. **Dùng ngay cho Brand Kit (`N2.1`):**
   - `benchmark/reference_brands/brands.verified.json` khớp 100% 8 top-level keys của `backend/app/data/brands.json` (26 official domains DNS-verified).
   - `12/12` logo độ phân giải cao (`>= 512px`, `<brand_id>.png`) đã chuẩn bị sẵn tại local-only (`Q2_AGENT_STAGING/agent02_brandkit/local_logos/`, `redistribution_allowed = false`) — Nam chép cục bộ để thay 5 favicon `32–48px` (`agribank`, `vpbank`, `vietcombank`, `techcombank`, `sacombank`).
3. **Dependencies thuộc Nam:**
   - Bổ sung offline replay adapter để nạp `local_artifacts` (URL + HTML + Screenshot) của 99 mẫu LNU-Phish vào `Tier1/Tier2/Tier3`.
   - Đối chiếu domain tập train Tier 1 với `benchmark/ground_truth.csv` & `secondary_phreshphish_manifest.csv` để mở khóa `INDEPENDENCE_UNVERIFIED`.

## 3. Bàn giao cho Kiệt (Frontend — `K1.2` & `K2.1`)
1. Đọc `docs/q1-mock-sites-evidence/Q1_RECONCILIATION.md` và `data/evidence_fields.csv` (`BoundingBox` dùng `{x, y, w, h, label, confidence}` trong `[0.0, 1.0]`).
2. Chốt nhãn cuối cùng với Nam cho `mock_4` (`partner_bank`) và `mock_8` (`ABSTAIN_NEEDS_REVIEW`).
3. Dùng đoạn khai báo sẵn trong `benchmark/DATA_COMPLIANCE.md` khi cập nhật README cuối cuộc thi.

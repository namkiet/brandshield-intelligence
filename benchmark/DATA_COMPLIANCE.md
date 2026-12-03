# DATA COMPLIANCE — KHAI BÁO TUÂN THỦ DỮ LIỆU, BẢN QUYỀN & PHÁP LÝ (`v2.1.0`)

**Ngày cập nhật:** 03/12/2026 | **Phạm vi:** `benchmark/` phục vụ **MoMo Tech Contest 2026** *(Tài liệu khai báo minh bạch; không thay thế thẩm định pháp lý độc lập).*

## 1. Thống kê Dữ liệu Thực tế
- **Primary Multimodal Dataset (`benchmark/ground_truth.csv` — `131` mẫu):**
  - `LNU-Phish Full-Snippet` (`99` mẫu: `59` benign + `40` phishing; `99/99` có screenshot + archived HTML; lưu local-only).
  - `VN Legitimate Same-Session Captures` (`24` tên miền VN: `24/24` chụp đồng bộ Screenshot `1280x720` + DOM trong cùng phiên trình duyệt `chromium-cdp`, `session_matched = true`; `VNB-007` (`tpbank.vn`) bị loại khỏi manifest vì origin `112.213.89.38` timeout ở cả `tpbank.vn` và `www.tpbank.vn` từ mạng capture). Gồm `11` `OFFICIAL_DOMAIN_CONTROL`, `11` `CONTENT_HARD_NEGATIVE`, `2` `UNVERIFIED_CANDIDATE`.
  - `K1.2_MOCK_SITES` (`8` mẫu: `8/8` có screenshot `1280x720` + HTML tĩnh an toàn).
  - **Tổng hợp Modality:** `tier1 = 131`, `tier2 = 131`, `tier3 = 131`, `multimodal_complete = 131`, `full_pipeline_runtime_ready = 8`, `offline_adapter_required = 123`.
- **Secondary T1/T3 Dataset (`benchmark/secondary_phreshphish_manifest.csv` — `123` mẫu):** `90` mẫu `DS-02-PHRESHPHISH` (`CC-BY-4.0`) + `25` VN + `8` mock sites.

## 2. Nguồn gốc, Giấy phép & Giới hạn Tái phân phối
| Nguồn | Giấy phép / Trạng thái | Phân phối trên Git công khai | Chính sách xử lý |
| :--- | :--- | :---: | :--- |
| `LNU-Phish Full-Snippet` | `CC-BY-NC-ND-4.0` (NonCommercial, **NoDerivatives**) | **KHÔNG** (local-only) | Lưu nguyên bản cục bộ; không công khai raw phishing HTML/URL/ảnh; chỉ tiền xử lý tạm trong RAM (`RGBA->RGB`), không chia sẻ ảnh derived vi phạm điều khoản ND. |
| `DS-02-PHRESHPHISH` | `CC-BY-4.0` | Chỉ lưu `sha256` record ID | Không commit raw phishing HTML/URL sống; tái lập cục bộ qua `prepare_dataset.py`. |
| `VN Benign Captures` | Public corporate/news pages | Chỉ lưu manifest & metadata | Chụp thụ động, không đăng nhập, không vượt CAPTCHA/WAF; giữ file ảnh/DOM cục bộ. |
| `K1.2_MOCK_SITES` | Internal Contest Fixture | Có (`mock-sites/`) | Có banner MoMo Tech Contest, `noindex`, `preventDefault`. |
| `12 Reference Brand Logos` (+ high-res variants) | Corporate Trademarks (`SOURCE_VERIFIED`, `RIGHTS_UNVERIFIED`) | **KHÔNG** (`redistribution_allowed = false`) | Đã xác minh nguồn chính thức & SHA-256 (`logo_manifest.csv`), nhưng **chưa có văn bản cấp phép sử dụng/tái phân phối** -> không đóng gói/chia sẻ công khai; runtime production dùng private volume. Runtime mặc định chỉ nạp 12 PNG gốc; worktree hiện có 27 PNG high-res (12 gốc + 15 variant opt-in qua `BRANDSHIELD_REFERENCE_INCLUDE_VARIANTS=true`). Nếu repo sẽ public, phải gỡ khỏi cây public (và lịch sử nếu cần) hoặc giữ repo private. |

## 3. Phương pháp Gán nhãn & Xác minh Domain
- **Offline Brand Annotation (`benchmark/brand_annotation.csv`):** Thực hiện hoàn toàn ngoại tuyến trên 40 mẫu phishing LNU-Phish bằng đọc tĩnh HTML text + quan sát ảnh lưu trữ cục bộ (không thực thi HTML, không dùng SigLIP 2 làm oracle, không gửi dữ liệu phishing tới API bên ngoài). Kết quả: `32` `AI_ASSISTED_PROVISIONAL`, và `8` mẫu trong `annotation_review_queue.csv` đã được duyệt (`REVIEWED_CONFIRMED`: `4` `NOT_BRAND_IMPERSONATION`, `4` `AMBIGUOUS`). Không tự động nâng cấp nhãn provisional thành Ground Truth xác minh độc lập.
- **Official Domain Verification (`benchmark/reference_brands/official_domains.csv`):** `26` domain đã kiểm tra chứng chỉ HTTPS TLS (subject/SAN) + nội dung trang chính thức: `23` `OFFICIAL_OWNERSHIP_VERIFIED`, `1` `OFFICIAL_REFERENCE_VERIFIED` (`vpbank.com.vn`), `2` `DNS_ONLY` (`tpbank.vn`, `tpbank.com.vn` timeout).

## 4. Quyền riêng tư, Bảo mật & Giới hạn Demo vs Production
- **Bảo mật & Riêng tư:** 0 dữ liệu người dùng thật, 0 dữ liệu giao dịch nội bộ MoMo, 0 PII, 0 secret/token, 0 URL phishing sống trong Git.
- **Giới hạn bắt buộc khai báo:** Tập 131 mẫu có quy mô nghiên cứu/demo, `INDEPENDENCE_UNVERIFIED` với tập train nội bộ của Nam, `full_pipeline_runtime_ready = 8` (123 mẫu cần offline adapter), và 12 logo đang ở trạng thái `RIGHTS_UNVERIFIED`. Không sử dụng kết quả benchmark này để khẳng định hiệu năng production hay tuân thủ pháp lý tuyệt đối (NĐ 13/2023/NĐ-CP runtime thuộc phạm vi kiểm soát của Backend/Frontend).
- **Đoạn khai báo gợi ý cho README nộp bài:**
  > *"Bộ benchmark của BrandShield Intelligence sử dụng tập dữ liệu nghiên cứu mở (`LNU-Phish` CC-BY-NC-ND-4.0 lưu cục bộ, `PhreshPhish` CC-BY-4.0), các trang công khai Việt Nam chụp thụ động và 8 fixture tĩnh an toàn (`noindex`, `preventDefault`). Repository công khai không lưu trữ URL phishing sống, HTML độc hại, PII hay tài sản thương hiệu chưa được cấp phép tái phân phối."*

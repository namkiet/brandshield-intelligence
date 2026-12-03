# EVALUATION PROTOCOL — BRANDSHIELD Q2 MULTIMODAL BENCHMARK (`v2.1.0`)

**Ngày cập nhật:** 02/12/2026 | **Primary Manifest:** `benchmark/ground_truth.csv` (`131` mẫu) | **Secondary Manifest:** `benchmark/secondary_phreshphish_manifest.csv` (`123` mẫu)

## 1. Quy tắc Đánh giá & Định nghĩa Chỉ số (Metrics)
- **False Positive Rate (FPR):** `FP / (FP + TN)` trên các mẫu `BENIGN` đã xác minh. *(Lưu ý: Đã chuẩn hóa thuật ngữ thành **False Positive Rate**, không dùng "False Takedown Rate" vì tập benchmark không có dữ liệu quyết định/hành động gỡ bỏ thực tế.)*
- **Precision / Recall / Threat Coverage:** Tính riêng theo từng phạm vi Ground Truth — **không gộp chung** bài toán phát hiện phishing tổng quát với bài toán quy kết giả mạo thương hiệu.
  - **Cảnh báo tên trường `precision_at_k`:** Trong `benchmark/benchmark_results.json` và `shared/api_contract.json`, trường `precision_at_k` giữ tên cũ để tương thích schema, nhưng **công thức thực tế trong `benchmark/evaluate.py` là Precision tổng `TP / (TP + FP)` trên toàn bộ các ca dự đoán `IMPOSTOR_SUSPECTED`** — **không phải** Precision@K xếp hạng top-K. Khi `TP + FP = 0`, giá trị là `null` (hiển thị `N/A`).
  - **Phân biệt `recall` vs `threat_coverage_recall`:** `recall` chỉ đếm các ca tự động gắn `IMPOSTOR_SUSPECTED` (`TP / (TP + FN)`), nên trên tập offline 131 mẫu đạt `0.0%` (`0/37`, khiến `Precision = 0/0 = N/A`) vì `32` mẫu phishing `LNU-Phish` nhắm thương hiệu quốc tế ngoài từ điển 12 brand VN và `5` mock site VN chạy trên `namkiet.github.io` không có crop `<img>` DOM như Playwright sống. `threat_coverage_recall` đếm **`IMPOSTOR_SUSPECTED + ABSTAIN_NEEDS_REVIEW`** (`35/37 = 94.6%` tổng, `30/32 = 93.8%` Public, `5/5 = 100.0%` VN) để đo khả năng không bỏ lọt mối đe dọa thành `BENIGN`.
- **Abstain Rate & Selective Accuracy:** Đánh giá cơ chế `ABSTAIN_NEEDS_REVIEW` riêng biệt; `ABSTAIN` là quyết định của mô hình, **không phải** nhãn ground truth mặc định (`MOCK-008` mang nhãn `brand_impersonation_label = AMBIGUOUS`, `label_status = NEEDS_LABEL_CONFIRMATION`, loại khỏi mẫu số F1 nhị phân).

## 2. Phân tách Phạm vi Ground Truth & Provisional Annotation Policy
1. **General Phishing Evaluation (`phishing_label`):**
   - Hợp lệ trên `130 / 131` mẫu có `phishing_label ∈ {PHISHING, BENIGN}` (`45 PHISHING`, `85 BENIGN`; loại `MOCK-008` có `UNKNOWN`).
2. **Verified Brand Impersonation (`brand_impersonation_label` trong `ground_truth.csv`):**
   - Không tự động gán `PHISH -> IMPOSTOR`. Trong `40` mẫu phishing LNU-Phish: `32` mẫu giữ `brand_impersonation_label = UNKNOWN` / `label_status = NEEDS_LABEL_CONFIRMATION`, `8` mẫu đã review xong (`4` `NOT_BRAND_IMPERSONATION` với `ground_truth_label = BENIGN`, `4` `AMBIGUOUS`, `label_status = REVIEWED_CONFIRMED`).
3. **Provisional Brand Attribution (`benchmark/brand_annotation.csv`):**
   - `32 / 40` mẫu phishing LNU-Phish được gán nhãn `AI_ASSISTED_PROVISIONAL` (`IMPOSTOR`, `open_set_eligible = true`, `closed_set_eligible = false` vì không nhắm 12 thương hiệu VN); `8 / 40` mẫu trong `benchmark/annotation_review_queue.csv` đã được duyệt xong (`REVIEWED_CONFIRMED`: `4` `NOT_BRAND_IMPERSONATION`, `4` `AMBIGUOUS`).
   - **Chính sách bắt buộc:** Kết quả tính trên `32` nhãn `AI_ASSISTED_PROVISIONAL` phải báo cáo tách biệt dưới mục **Provisional Open-Set Attribution**, không gộp vào **Independently Verified Ground Truth**.
4. **Closed-Set vs Open-Set:**
   - **Closed-Set (12 thương hiệu VN trong `brands.verified.json`):** Chỉ áp dụng cho `synthetic_mock_sites` (`MOCK-001..003, MOCK-005` nhắm `momo`; `MOCK-004` `NEEDS_MAPPING`) và `11` `OFFICIAL_DOMAIN_CONTROL` VN.
   - **Open-Set:** Áp dụng cho các thương hiệu quốc tế (`32` mẫu provisional LNU-Phish và `41` mẫu `OUT_OF_DICTIONARY` trong `secondary_phreshphish_manifest.csv`).

## 3. Mẫu số Đánh giá theo Tầng (Modality-Specific Denominators)
| Khả năng đánh giá | Mẫu đủ điều kiện (Primary `131`) | Mẫu không đủ điều kiện | Điều kiện / Ghi chú |
| :--- | :---: | :---: | :--- |
| **Tier 1 — Lexical & Allowlist** | `131` | `0` | Chạy trực tiếp hoặc qua offline URL metadata |
| **Tier 2 — Visual Brand Matcher (`SigLIP 2`)** | `131` | `0` | `99` LNU-Phish + `24` VN live + `8` mocks (xử lý `RGBA->RGB` trong RAM, không lưu/chia sẻ ảnh derived LNU-Phish) |
| **Tier 3 — Intention Analyzer** | `131` | `0` | `99` LNU-Phish HTML + `24` VN same-session DOM + `8` mock HTML |
| **Full Modality Complete (T1+T2+T3)** | `131` | `0` | Có đủ URL/Metadata + Screenshot + HTML/DOM |
| **Full Pipeline Runtime Ready (Live URL)** | `8` | `123` | `MOCK-001..008`; `99` LNU-Phish + `24` VN offline cần Offline Replay Adapter |

## 4. Chống Rò rỉ Dữ liệu (Domain & Visual Duplicate Grouping)
- Sử dụng `GroupKFold` theo `domain_group` (chuẩn hóa PSL `tldextract==5.1.2`).
- **Visual Duplicate Constraint (`benchmark/duplicate_image_groups.csv`):** Nhóm `DUP-001` (`MM-064` và `MM-067`, 2 host khác nhau dùng chung ảnh chụp lừa đảo Alibaba, SHA-256 trùng khớp) **bắt buộc phải nằm cùng một fold** khi chia train/val/test.
- **Tách lát cắt (`evaluation_slice`):** Báo cáo riêng `synthetic_mock_sites` (`8`), `vn_official_control` (`11`), `vn_hard_negative_candidate` (`13`), và `archived_multimodal_lnu_phish` (`99`).
- **Independence Warning:** Mọi mẫu công khai giữ `leakage_check_status = INDEPENDENCE_UNVERIFIED` cho tới khi Nam đối chiếu loại trùng `registered_domain` / hash với tập huấn luyện Tier 1.

## 5. Yêu cầu Offline Replay Adapter (Thuộc Nam — Không Sửa `backend/` trong Q2)
- Vì không truy cập URL phishing sống, Nam cần adapter đọc `ground_truth.csv` + `artifact_manifest.csv` + thư mục cục bộ (`local_artifacts/` & `local_vn_captures/`) để cấp trực tiếp `(url_metadata, screenshot_bytes, dom_html)` vào `Tier1Analyzer`, `VisualMatcher`, `IntentionAnalyzer` khi chạy `benchmark/evaluate.py`.

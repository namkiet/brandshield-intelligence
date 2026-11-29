# EVALUATION PROTOCOL — GIAO THỨC ĐÁNH GIÁ CHÍNH THỨC (Q2 v2.1)

**Phiên bản:** `2.1.0` (đồng bộ `AGENT_SHARED_CONTRACT.json` v2.0.0, tích hợp Agent 01 + Agent 02 + Agent 03)  
**Nguyên tắc cốt lõi:** Không trộn lẫn bài toán, không bịa nhãn thương hiệu cho tập phishing thiếu target, không đánh tráo model verdict thành ground truth, không gộp dữ liệu tổng hợp vào chỉ số dữ liệu thật, và không truy cập URL phishing sống.

---

## 1. Tách biệt Bài toán & Nhãn Ground Truth

| Cột | Tập giá trị hợp lệ | Phân bố Bộ Chính (132 mẫu) | Phân bố Bộ Thứ cấp (123 mẫu) |
| :--- | :--- | :--- | :--- |
| `phishing_label` | `PHISHING`, `BENIGN`, `UNKNOWN` | `BENIGN=86`, `PHISHING=45`, `UNKNOWN=1` | `BENIGN=72`, `PHISHING=50`, `UNKNOWN=1` |
| `brand_impersonation_label` | `IMPOSTOR`, `BENIGN`, `AMBIGUOUS`, `UNKNOWN` | `BENIGN=86`, `UNKNOWN=40`, `IMPOSTOR=5`, `AMBIGUOUS=1` | `BENIGN=72`, `IMPOSTOR=46`, `UNKNOWN=4`, `AMBIGUOUS=1` |
| `ground_truth_label` | `IMPOSTOR`, `BENIGN`, `AMBIGUOUS`, `UNKNOWN` | Khớp `brand_impersonation_label` (cấm `IMPOSTOR_SUSPECTED`, `ABSTAIN_NEEDS_REVIEW`) | Khớp `brand_impersonation_label` |
| `label_status` | `VERIFIED`, `NEEDS_LABEL_CONFIRMATION`, `UNVERIFIED` | `VERIFIED=90`, `NEEDS_LABEL_CONFIRMATION=42` | `VERIFIED=117`, `NEEDS_LABEL_CONFIRMATION=6` |

- **Quy tắc chống ép nhãn (Anti-Conflation Rule):**
  - Toàn bộ **40 mẫu `PHISHING`** trong `LNU-Phish-Snippet` (bộ chính) và **4 mẫu `PHISHING`** có `target` là `other`/`unknown` trong `DS-02-PHRESHPHISH` (bộ thứ cấp) **phải** giữ `brand_impersonation_label = UNKNOWN` và `label_status = NEEDS_LABEL_CONFIRMATION`.
  - Do đó, trên bộ chính 132 mẫu: **LNU-Phish (99 mẫu)** dùng để chấm điểm **Multimodal Phishing Detection (T1+T2+T3)** theo `phishing_label`; chỉ các mẫu đã xác minh thương hiệu mới được chấm điểm **Brand Impersonation Attribution**.

---

## 2. Đánh giá Closed-Set vs Open-Set

Bộ từ điển chính thức gồm đúng **12 Brand ID** (`brands.verified.json`, 26 tên miền xác minh DNS, 42 ánh xạ bí danh/sản phẩm trong `brand_mapping.csv` + `brand_id_mapping.csv`):

1. **Closed-Set Brand Impersonation (`brand_mapping_status == IN_DICTIONARY`):**
   - Áp dụng cho 12 thương hiệu VN (`momo`, `vietcombank`, `techcombank`, `bidv`, `agribank`, `vpbank`, `tpbank`, `sacombank`, `mbbank`, `acb`, `vib`, `shinhan`).
   - Báo cáo: Top-1 Brand Accuracy, Precision/Recall cho `IMPOSTOR`, và False Positive Rate trên 12 `OFFICIAL_DOMAIN_CONTROL` (9/12 có screenshot cho T2).
   - `MOCK-004` (`partner_bank`, `brand_mapping_status = NEEDS_MAPPING`) bị loại khỏi Closed-Set cho tới khi ánh xạ xong 1 Brand ID cụ thể.
2. **Open-Set / Cross-Domain Generalization (`brand_mapping_status == OUT_OF_DICTIONARY` hoặc `UNKNOWN`):**
   - Bộ chính (`LNU-Phish`, 99 mẫu `multimodal_complete`): chấm điểm khả năng phát hiện phishing đa phương thức (`phishing_label`: 40 `PHISHING` vs 59 `BENIGN`) ngoài từ điển 12 thương hiệu VN.
   - Bộ thứ cấp (`DS-02-PHRESHPHISH`, 90 mẫu T1+T3): chấm điểm tổng quát hóa cross-domain trên 41 mẫu `OUT_OF_DICTIONARY` có nhãn thương hiệu toàn cầu + 45 `BENIGN`.

---

## 3. Phân tầng Hard Negatives (`hard_negative_type`)

| `hard_negative_type` | Bộ Chính (132 mẫu) | Vai trò đánh giá |
| :--- | :--- | :--- |
| `OFFICIAL_DOMAIN_CONTROL` | **12** (9 có ảnh 1280x720) | Kiểm thử Allowlist (T1) & Zero-False-Positive trên trang chính chủ (T1+T2). |
| `CONTENT_HARD_NEGATIVE` | **2** (`MOCK-006`, `MOCK-007`, đủ 3 tầng) | Đo giảm cảnh báo giả (**False Takedown Reduction**) của T2+T3 so với Baseline T1 trên trang hợp pháp có chứa logo/tên thương hiệu. |
| `UNVERIFIED_CANDIDATE` | **13** (12 có ảnh 1280x720) | Stress-test T1+T2 trên các trang fintech/báo chí/cơ quan nhà nước VN; chỉ nâng hạng lên `CONTENT_HARD_NEGATIVE` sau khi thu thập & xác minh HTML có đề cập thương hiệu mục tiêu. |
| `NOT_APPLICABLE` | **105** (99 LNU-Phish + 5 mock impostor + 1 mock ambiguous) | Không tính vào nhóm Hard Negative. |

---

## 4. Quy tắc Đánh giá Cổng Abstain (`ABSTAIN_NEEDS_REVIEW`)

- `ABSTAIN_NEEDS_REVIEW` là **đầu ra của mô hình (model verdict)**, tuyệt đối không dùng làm ground truth mặc định.
- Mọi báo cáo benchmark bắt buộc xuất đồng thời:
  1. **Coverage:** `1 - abstain_rate`.
  2. **Selective Precision / Recall / F1:** Tính trên tập mẫu có `predicted != ABSTAIN_NEEDS_REVIEW` (tách riêng theo bài toán `phishing_label` và `brand_impersonation_label`).
  3. **Abstain Breakdown:** Tỷ lệ abstain trên từng nhóm nhãn thật (`PHISHING`/`IMPOSTOR`, `BENIGN`, và lát cắt riêng `AMBIGUOUS` gồm `MOCK-008`).
  4. **False Takedown Rate (FTR):** `FP / (FP + TN)` trên toàn bộ `BENIGN` và báo cáo riêng trên `OFFICIAL_DOMAIN_CONTROL` + `CONTENT_HARD_NEGATIVE`.

---

## 5. Quy tắc Thực thi Offline Adapter vs Live Runtime & Chia tập Chống Rò rỉ

| Cột điều kiện | Bộ Chính (132 mẫu) | Bộ Thứ cấp (123 mẫu) | Quy tắc thực thi |
| :--- | :--- | :--- | :--- |
| `tier1_eligible` | **132** | **123** | Chạy Tầng 1 (Lexical/Allowlist). |
| `tier2_eligible` | **128** | **0** | Chạy Tầng 2 (SigLIP 2 Visual Matcher với 12 logo local-only). |
| `tier3_eligible` | **107** | **98** | Chạy Tầng 3 (Intention/DOM Form Analyzer). |
| `multimodal_complete` | **107** | **0** | Đủ cả 3 phương thức (99 LNU-Phish + 8 Mocks). |
| `offline_adapter_required` | **99** | **90** | **Bắt buộc** chạy qua Offline Adapter (đọc HTML + screenshot cục bộ; **cấm** Playwright truy cập URL phishing sống). |
| `full_pipeline_runtime_ready` | **8** | **0** | Chạy trực tiếp end-to-end qua `POST /api/v1/scan` (8 fixture tĩnh `MOCK-001..008`; 99 LNU-Phish giữ `false` vì yêu cầu offline adapter). |

- **Chia tập chống rò rỉ:** Mọi đánh giá Cross-Validation phải dùng **`GroupKFold` theo `domain_group`** (`registered_domain` chuẩn PSL cho domain thật, `ip_literal:sha256/<12-hex>` cho 3 mẫu IPv4 literal, và tách riêng lát cắt `is_synthetic == true`). Không bao giờ gộp điểm của 8 fixture tổng hợp vào điểm headline của dữ liệu thật.

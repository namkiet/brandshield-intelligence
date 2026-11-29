# EVALUATION PROTOCOL — HƯỚNG DẪN ĐÁNH GIÁ CHO NAM (N3.1)

**Phiên bản:** `q2-v1.0.0` | **File đầu vào:** `benchmark/ground_truth.csv`, `benchmark/evaluation_manifest.csv`

## 1. Quy tắc Chia Tập & Tách Biệt
1. **Sử dụng cột `domain_group`** khi chạy `GroupKFold` để tránh rò rỉ dữ liệu cùng tên miền gốc (`eTLD+1`).
2. **Tách riêng 3 lát cắt (`evaluation_slice`):**
   - `cross_domain_public` (90 mẫu PhreshPhish 2025) — đo `Precision`, `Recall`, `F1`, `FPR`, `FNR` trên dữ liệu công khai.
   - `vn_fintech_hard_negative` (25 mẫu domain VN sạch) — đo riêng **Hard-Negative False Positive Rate** (`HNFPR`).
   - `synthetic_mock_sites` (8 mẫu `K1.2`) — báo cáo tách biệt dưới dạng **Demo Functional Check**, tuyệt đối **không** gộp vào chỉ số accuracy của dữ liệu thật.

## 2. Quy tắc Công bằng theo Modality (Tier Eligibility)
- **Đánh giá Tier 1 (`baseline.py`) vs Tier 3 (`intention.py`):** Chạy trên 98 mẫu `tier3_eligible == true` (hoặc 90 mẫu `cross_domain_public`).
- **Đánh giá Tier 2 (`visual_matcher.py`) & Full 3-Tier Pipeline:** Hiện có `0` mẫu public có archived screenshot (`tier2_eligible == false`) → Nam cần ghi rõ giới hạn này hoặc chạy riêng trên 8 mẫu `K1.2` có Playwright live screenshot (tách biệt với real-data benchmark).
- **Xử lý `ABSTAIN_NEEDS_REVIEW`:** Không tính `ABSTAIN` là dự đoán đúng mặc định! Báo cáo song song `Abstain Rate`, `Automation Coverage = 1 - Abstain Rate`, và `Selective Risk` (tỷ lệ sai trên phần không `ABSTAIN`). Loại `MOCK-008` (`NEEDS_LABEL_CONFIRMATION`) khỏi mẫu số binary accuracy chính.

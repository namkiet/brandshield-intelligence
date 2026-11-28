# 09. Kiểm thử & Xác thực (Testing and Validation)

## 1. Kiểm thử Đã có sẵn & Chạy được ngay
- **Documentation QA & Secret Scan:**
  ```bash
  python scripts/qa_check.py
  ```
- **Dataset Validation & Leakage Audit:**
  ```bash
  python scripts/run_dataset_validation.py
  ```
- **Reproducible ML Benchmarks (`EXP-P2-01`):**
  ```bash
  python scripts/run_phase2_ablation_pareto.py
  ```

## 2. Bộ kiểm thử Bắt buộc khi xây dựng MVP (`PLANNED`)
1. **Unit Tests (`pytest`):** Kiểm tra tách `eTLD+1`, chuẩn hóa HTML entity (`at&amp;t -> at&t`), tính SimHash 64-bit, và cập nhật ngưỡng Delayed Online ACI.
2. **Security / SSRF Tests:** Xác nhận Isolated Fetcher từ chối `http://127.0.0.1`, `http://169.254.169.254/latest/meta-data/`, redirect sang IP nội bộ, và file HTML vượt quá 1MB.
3. **Anti-Leakage Regression Gate:** Tự động kiểm tra `train_apex.isdisjoint(test_apex)` và `max(train_date) <= min(test_date)` trước khi xuất bản bất kỳ phiên bản mô hình hàng tháng nào.
4. **Performance Benchmarks:** Đo `Recall@FPR=1%`, `PR-AUC`, `Auto-FPR`, `Auto-FNR`, `Crawl Avoidance %`, và `Benign-Template Collision %`.

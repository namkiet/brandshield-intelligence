# 04. Thuật toán & Mô hình (Algorithms and Models)

## 1. Tại sao chọn Classical ML + Online ACI + SimHash thay vì LLM / Deep Learning?
- **Chi phí:** Production không được phụ thuộc paid LLM API (`$0/10k URLs`). Mô hình Vision-Language (PhishLLM) tốn chi phí cao và chậm (1–3 giây/trang), trong khi `LightGBM + TF-IDF + SimHash` chạy trong `0,32–1,52 ms/trang` trên CPU.
- **Khả năng giải thích & kiểm soát lỗi:** Online Adaptive Conformal Inference (ACI) cho phép ngân hàng cấu hình trực tiếp biên rủi ro mong muốn (`alpha`) thay vì dùng ngưỡng xác suất tĩnh dễ trôi theo thời gian.

## 2. Chi tiết thuật toán từng phần
1. **LightGBM GBDT (`M1` & `M2`):**
   - Thư viện: `lightgbm==4.6.0`, `scikit-learn==1.6.1`.
   - Lý do chọn: Tốc độ inference cực nhanh trên ma trận thưa (sparse TF-IDF + numeric tabular), chống overfitting tốt với `subsample=0.8, colsample_bytree=0.8, num_leaves=31`.
2. **Delayed-Feedback Class-Conditional Online ACI (`M2`):**
   - Duy trì 2 bộ đệm trượt (`window = 200`) chứa điểm bất phù hợp (nonconformity score): `p` cho lớp sạch (`y=0`) và `1 - p` cho lớp lừa đảo (`y=1`).
   - Khi nhãn SOC hoặc nhãn từ 2% mẫu kiểm toán ngẫu nhiên về sau độ trễ `delay_steps`, cập nhật tham số lỗi theo công thức Gibbs & Candès:
     `alpha_t+1 = clip(alpha_t + gamma * (alpha_target - err_t), 0.003, 0.20)`
   - *Lưu ý bắt buộc từ Red Team:* Phải kết hợp **tái huấn luyện LightGBM hàng tháng** (kiểm chứng ở `EXP-P2-03`) để giữ `Auto-FNR <= 12%`.
3. **64-bit DOM-Trigram SimHash (`M3`):**
   - Dùng hàm băm `blake2b` 8-byte trên tập trigram thẻ HTML + trọng số form mật khẩu; lấy 48-bit đầu làm khóa gom cụm `O(1)` trên Redis.
   - Bắt buộc lọc qua **Benign-Template Blocklist** để tránh va chạm 26% mẫu web sạch.
4. **Thuật toán đã loại bỏ qua thực nghiệm (Ablation Rejections):**
   - *Supervised Multi-Class LogisticRegression cho Brand Attribution:* **BỊ LOẠI** (chỉ đạt `16,13%` do dịch chuyển phân phối thương hiệu theo thời gian).
   - *Regex HTML De-Obfuscation (`ID-28`):* **BỊ LOẠI** khỏi MVP (làm giảm `Recall@FPR=1%` từ `0,5102` xuống `0,4857`).

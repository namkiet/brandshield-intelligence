# 04. Báo cáo Chất lượng Dữ liệu (Data Quality Report)

Kiểm toán thực tế bởi Agent 04 và Agent 06 phát hiện 3 vấn đề chất lượng dữ liệu nghiêm trọng mà nhiều nghiên cứu khác thường bỏ qua:

1. **Thiên lệch thu thập nặng ở `DS-01-PHIUSIIL` (`EXP-03`):**
   - `URLSimilarityIndex = 100.0` cho **100%** trang sạch (so với trung bình `54.86` ở trang phishing).
   - `IsHTTPS = 1.0` cho **100%** trang sạch (so với `36.9%` ở trang phishing — trái ngược với thực tế 2025 khi >80% trang phishing dùng HTTPS).
   - *Hành động:* Cấm dùng PhiUSIIL để tuyên bố độ chính xác thương mại.
2. **Tỷ lệ trùng lặp 49,68% ở `DS-03-HF-PHISHING-URL`:**
   - Gần một nửa số dòng bị lặp lại hoàn toàn, gây Data Leakage nghiêm trọng nếu chia ngẫu nhiên.
3. **Lỗi mã hóa HTML Entity trong cột `target` của `DS-02-PHRESHPHISH`:**
   - Cùng một thương hiệu xuất hiện dưới 2 nhãn `at&t` (48 dòng) và `at&amp;t` (12 dòng) → bắt buộc chạy `html.unescape()` trước khi đánh giá `M4A`.

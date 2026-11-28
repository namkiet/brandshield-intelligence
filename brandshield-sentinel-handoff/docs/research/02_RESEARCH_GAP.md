# 02. Khoảng trống Nghiên cứu (Research Gap)

Tổng hợp từ kiểm toán học thuật (Agent 03) và thực nghiệm Giai đoạn I–II, có **3 khoảng trống thực tiễn** mà BrandShield Sentinel giải quyết:

1. **Khoảng trống Chi phí — Chất lượng ở các hệ thống phát hiện tham chiếu thương hiệu:** Các nghiên cứu hàng đầu (*Phishpedia*, *PhishIntention*, *KnowPhish*, *PhishLLM*) yêu cầu GPU chạy Faster-RCNN/Siamese hoặc gọi API VLM/LLM đắt đỏ, không khả thi về chi phí cho ngân hàng tầm trung tại Đông Nam Á.
2. **Khoảng trống Hiệu chuẩn Trôi dạt có Độ trễ (Delayed-Feedback Drift):** Hầu hết bài báo phishing đánh giá trên tập chia ngẫu nhiên (gây Data Leakage) hoặc hiệu chuẩn tĩnh — chưa đánh giá phân tầng URL→HTML kết hợp **Delayed-Feedback Online ACI** dưới dịch chuyển thời gian 2024→2025.
3. **Khoảng trống Rào chắn Mẫu Web Sạch khi Gom cụm DOM-Kit:** Nhiều đề xuất băm HTML để gom Phishing Kit bỏ qua tỷ lệ va chạm cực lớn với mẫu web hợp pháp (`26,02%` đo được ở `EXP-P2-02`) nếu không có Benign-Template Exclusion Blocklist.

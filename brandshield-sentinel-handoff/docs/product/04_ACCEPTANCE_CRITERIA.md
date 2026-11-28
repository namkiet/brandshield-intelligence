# 04. Tiêu chí Nghiệm thu (Acceptance Criteria)

MVP chỉ được coi là hoàn tất và đủ điều kiện chuyển sang thương mại hóa (`FINAL GO`) khi vượt qua toàn bộ các tiêu chí định lượng sau:

## A. Nghiệm thu Kỹ thuật & Mô hình
1. **Hiệu năng phân tầng (`M1+M2`):**
   - Tỷ lệ tránh crawl HTML tĩnh `>= 70%` trên luồng URL thực tế.
   - Độ trễ trung bình Tầng 1 `< 2 ms/URL` trên CPU.
   - Khi bật tái huấn luyện LightGBM hàng tháng (`EXP-P2-03`): đạt `Auto-FNR <= 12,0%` tại `Auto-FPR <= 2,0%`.
2. **An toàn gom cụm Kit (`M3`):**
   - Tỷ lệ va chạm web sạch sau Benign-Template Blocklist `< 1,5%` (đã đo `0,84%` trên tập kiểm thử).
3. **Bảo mật & Vận hành:**
   - 100% yêu cầu tải HTML chạy trong container cô lập, vượt qua kiểm thử chặn SSRF (chặn IP nội bộ và metadata cloud).
   - 100% yêu cầu gỡ bỏ đi qua cổng duyệt 1-click có lưu audit log người duyệt.
   - Zero paid LLM API calls trong toàn bộ luồng production.

## B. Nghiệm thu Thực địa & Thương mại (Shadow Pilot & WTP)
4. **Shadow Pilot 30 ngày tại ngân hàng VN (`PILOT-01`):**
   - Đạt `Recall@FPR=1% >= 80%` trên tối thiểu 50 sự cố giả mạo ngân hàng Việt Nam thực tế.
   - Thời gian trung bình từ lúc nhận URL đến lúc xuất gói chứng cứ sẵn sàng duyệt `< 2 phút`.
5. **Xác nhận WTP (`WTP-01`):**
   - Hoàn tất tối thiểu 10 cuộc phỏng vấn cấu trúc với CISO/SOC Lead ngân hàng và Giám đốc MSSP, đạt tối thiểu **3 cam kết pilot trả phí `>= $12.000/năm`**.

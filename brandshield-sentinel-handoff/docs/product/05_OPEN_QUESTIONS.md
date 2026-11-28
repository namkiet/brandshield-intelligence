# 05. Câu hỏi Mở & Điểm Nghẽn Chưa Giải quyết (Open Questions)

Tài liệu này liệt kê trung thực mọi vấn đề nhóm **chưa biết chắc chắn** để tránh ảo tưởng trước khi đầu tư mở rộng:

1. **Tỷ lệ trang JS-Only / Turnstile Cloaking thực tế tại ngân hàng Việt Nam là bao nhiêu?**
   - *Rủi ro:* Nếu >35% trang lừa đảo ngân hàng VN là React SPA rỗng hoặc có Cloudflare Turnstile, `M2` (HTML tĩnh) sẽ suy giảm mạnh và buộc phải thêm Tầng 2.5 Headless Chromium có chọn lọc.
   - *Cách giải quyết:* Đo trực tiếp trong `PILOT-01` (Shadow Pilot 30 ngày).
2. **Tái huấn luyện LightGBM hàng tháng có đủ kéo `Auto-FNR` từ `33,33%` xuống `<= 12%` không?**
   - *Cách giải quyết:* Thực hiện ngay `EXP-P2-03` trong Tuần 1–2 trước khi viết code Backend lớn.
3. **Ngân hàng Việt Nam sẵn sàng trả tiền mua trực tiếp (`$24k/năm`) hay chuộng mua qua MSSP hiện hữu (VCS/VNPT/NCS)?**
   - *Cách giải quyết:* Thực hiện 10 phỏng vấn `WTP-01`.
4. **Tỷ lệ chấp nhận hồ sơ tự động (`M4B`) của VNNIC và các nhà đăng ký quốc tế đạt bao nhiêu phần trăm?**
   - *Cách giải quyết:* Ghi nhận log tỷ lệ duyệt/từ chối thực tế trong Shadow Pilot.
5. **Chính sách giấy phép (License) của repository là gì?**
   - *Trạng thái:* Chưa chốt (`UNRESOLVED` trong `LICENSE`) — cần chủ sở hữu dự án xác nhận Proprietary hay Open-Core.

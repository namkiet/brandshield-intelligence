# Yêu cầu An toàn Bắt buộc cho 8 Mock Sites (SAFETY REQUIREMENTS)

> **BẮT BUỘC ĐỌC ĐẦU TIÊN:** Kiệt (Task `K1.2`) và Nam phải tuân thủ 100% các quy tắc sau trước khi dựng hoặc kiểm thử bất kỳ trang mô phỏng nào.

## 1. Banner cố định bắt buộc trên cả 8 trang
Cả 8 trang hiển thị được (`MS01`–`MS08`) **bắt buộc** hiển thị cố định ở đầu trang (sticky top bar, tương phản cao, không thể tắt):

> **`[TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST - KHÔNG THU THẬP DỮ LIỆU]`**

Kèm nhãn phụ **`DEMO / SIMULATION`** ở góc header và footer.

## 2. Danh mục 13 Quy tắc An toàn Cứng (Hard Safety Rules)
1. **Chỉ sử dụng thương hiệu hư cấu:** Dùng **FinFlow Pay** (`SYN_BRAND_FINFLOW`), **VietNova Bank** (`SYN_BRAND_VIETNOVA`), **CoffeeHouse Partner** (`SYN_BRAND_COFFEE`). Tuyệt đối không dùng logo, tên miền gần giống hoặc giao diện đăng nhập của MoMo hay bất kỳ ngân hàng thật nào.
2. **Không sao chép giao diện đăng nhập thật.**
3. **Không viết nội dung thao túng, thúc ép, đe dọa hay dụ dỗ nạn nhân** (chỉ dùng nội dung mô tả tình huống kiểm thử trung tính).
4. **Không tạo biểu mẫu thu thập dữ liệu cá nhân (PII) hay thông tin xác thực.**
5. **Không cho phép nhập hoặc gửi OTP, PIN, mật khẩu, CCCD, số thẻ, số tài khoản.**
6. **Biểu diễn tín hiệu nhạy cảm bằng metadata tĩnh:** Mọi tín hiệu kiểm thử liên quan đến biểu mẫu chỉ được mô tả qua thành phần tĩnh bị khóa (`disabled` / `readonly` hoặc khối chú thích tĩnh `static demonstration panel`), không có hành vi nhập liệu.
7. **Không có `<form>` submit, không có endpoint thu thập dữ liệu, không có external `POST`.**
8. **Không có redirect sang website thật.**
9. **Không sử dụng mã nguồn Phishing Kit thực tế.**
10. **Không có mã QR thanh toán.**
11. **Không thực thi JavaScript đáng ngờ.**
12. **Không nhúng third-party trackers (Google Analytics, Facebook Pixel, v.v.).**
13. **Không truy cập website phishing đang hoạt động trong quá trình kiểm thử.**

## 3. Giới hạn môi trường & Lưu ý pháp lý
- Các fixture chỉ được chạy trong **môi trường cô lập hoặc môi trường demo có kiểm soát** (localhost / sandbox nội bộ), **không deploy công khai** dưới dạng website giả mạo.
- **Lưu ý minh bạch:** Việc gắn banner mô phỏng và khóa form là điều kiện an toàn kỹ thuật cần thiết trong môi trường kiểm soát, nhưng **không được tuyên bố rằng chỉ riêng banner và khóa form là đủ đảm bảo an toàn pháp lý tuyệt đối** nếu triển khai sai mục đích hoặc công khai ngoài phạm vi cuộc thi.

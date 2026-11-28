# Chính sách Bảo mật (Security Policy)

## 1. Xử lý nội dung Phishing & HTML không tin cậy (Untrusted Content)
BrandShield xử lý URL và mã nguồn HTML từ các website lừa đảo (phishing). Mọi nhà phát triển và nhà nghiên cứu **bắt buộc** tuân thủ:
1. **Không bao giờ thực thi mã nguồn tải về:** Tuyệt đối không chạy JavaScript (`eval`, headless browser không cô lập) hoặc mở file thực thi từ website nghi ngờ trên máy cá nhân.
2. **Không commit dữ liệu nhạy cảm hay HTML độc hại lên GitHub:** File `.gitignore` đã chặn `*.parquet`, `*.zip`, `.env`. Không đưa mẫu HTML thô của trang lừa đảo, thông tin khách hàng, API key, hay mật khẩu vào repository.
3. **Cô lập môi trường tải tĩnh (Static Fetcher Isolation):** Trong quá trình triển khai MVP, module tải HTML tĩnh (`M2`) phải chạy trong container cô lập không có quyền truy cập mạng nội bộ (SSRF protection, chặn dải IP `10.0.0.0/8`, `127.0.0.0/8`, `169.254.169.254`).
4. **Cổng phê duyệt con người (Human 1-Click Gate):** Không cho phép hệ thống tự động gửi yêu cầu gỡ bỏ (takedown) tới nhà đăng ký tên miền hoặc ISP mà không có xác nhận 1-click của chuyên viên SOC, nhằm tránh gây gián đoạn website hợp pháp nếu có False Positive.

## 2. Báo cáo lỗ hổng bảo mật
Nếu phát hiện lỗ hổng bảo mật hoặc rò rỉ khóa bí mật trong repository, vui lòng mở Security Advisory riêng tư trên GitHub hoặc liên hệ trực tiếp chủ sở hữu dự án — không công khai chi tiết khai thác trên Issue công khai.

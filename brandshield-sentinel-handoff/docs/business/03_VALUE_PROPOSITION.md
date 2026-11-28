# 03. Tuyên bố Giá trị (Value Proposition)

## Giá trị cốt lõi trên 3 trục khách hàng quan tâm nhất

| Trục giá trị | Cách làm cũ | BrandShield Sentinel v1.4 | Bằng chứng thực nghiệm (`EXP-P2-01/02`) |
| :--- | :--- | :--- | :--- |
| **1. Tốc độ (SPEED)** | Crawl toàn bộ URL hoặc kiểm tra thủ công từng cảnh báo; mất 20–45 phút soạn 1 hồ sơ gỡ bỏ. | Lọc 80,3% URL trong `0,32 ms/URL`; gom cụm Kit trong `1,33 ms/trang`; xuất sẵn gói chứng cứ trong `<2 phút`. | Đã đo độ trễ CPU thực tế trên 5.000 mẫu `DS-02-PHRESHPHISH`. |
| **2. Hiệu quả Chi phí (COST)** | Trả \$38k–\$54k/năm cho hãng ngoại hoặc tốn hạ tầng crawl 100% + phí paid LLM API. | Tránh crawl **80,34%** URL (`$0,93` vs `$4,55 / 10k URL`), **\$0 chi phí paid LLM API**, mục tiêu giá \$24k–\$32k/năm. | Đã đo trên CPU; giá bán là giả định cần kiểm chứng WTP. |
| **3. Tự động hóa An toàn (AUTOMATION)** | Hoặc làm thủ công quá tải, hoặc dùng AI hộp đen dễ gây False Positive nguy hiểm. | Tự động xử lý **88,75%** luồng kiểm duyệt bằng Online ACI, giữ **cổng duyệt 1-click** bắt buộc trước khi gửi đơn gỡ bỏ. | `Auto-Acc = 86,68%` (cao hơn Full-Crawl 84,33%); va chạm web sạch giảm 31x xuống `0,84%`. |

## Điều BrandShield KHÔNG hứa hẹn (Trung thực với khách hàng)
- **Không** hứa hẹn thay thế mạng chặn trình duyệt toàn cầu của Netcraft/Google Safe Browsing ở phiên bản v1 (thay vào đó tích hợp API gửi báo cáo sang Google Web Risk).
- **Không** hứa hẹn gửi đơn gỡ bỏ hoàn toàn không cần con người (do độ chính xác nhận diện thương hiệu Zero-Shot hiện ở mức `69,54%` precision — cần 1-click của chuyên viên SOC để loại bỏ rủi ro pháp lý).

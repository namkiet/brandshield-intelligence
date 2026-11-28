# 06. Định giá & Kinh tế Đơn vị (Pricing & Unit Economics)

Mô hình chi phí dưới đây được tính từ dưới lên (bottom-up COGS), **bao gồm đầy đủ**: Compute CPU, Proxy tải HTML tĩnh, Lưu trữ, Data Feeds/RDAP, Giám sát vận hành, Bảo trì, Nhân công SOC (nếu có) và \$0 chi phí paid LLM API.

## 1. Bảng Unit Economics theo 4 quy mô vận hành

| Quy mô | Số Brand | URL/tháng | HTML Crawl (~20%) | COGS/tháng (USD) | COGS/năm (USD) | Giá mục tiêu/năm *(Giả định)* | Biên gộp (Gross Margin) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `S1` — Ngân hàng nhỏ (Assisted) | 3 | 100.000 | 20.000 | \$740 | \$8.880 | \$18.000 | **50,7%** |
| `S2` — Ngân hàng vừa (Assisted, 100 takedowns) | 5 | 500.000 | 100.000 | \$1.460 | \$17.520 | \$32.000 | **45,3%** |
| **`S2B` — Ngân hàng vừa (Software-Only)** ★ | **5** | **500.000** | **100.000** | **\$850** | **\$10.200** | **\$24.000** | **57,5%** |
| `S3` — Ngân hàng lớn / MSSP OEM | 20 | 2.000.000 | 400.000 | \$3.730 | \$44.760 | \$85.000 | **47,3%** |

## 2. Cơ cấu chi phí hàng tháng cho gói `S2B` (500k URL/tháng, Software-Only)
- **Compute CPU (2x 8-vCPU VM):** \$140/tháng
- **Proxy tải 100k HTML tĩnh:** \$160/tháng
- **Lưu trữ PostgreSQL + Redis + S3:** \$55/tháng
- **Open Feeds & RDAP/WHOIS:** \$100/tháng
- **Monitoring & Logging:** \$45/tháng
- **Bảo trì mô hình & Hỗ trợ kỹ thuật phân bổ:** \$350/tháng
- **Paid LLM API (ChatGPT / Claude / VLM):** **\$0/tháng**
- **Tổng COGS:** **\$850/tháng (\$10.200/năm)**. *(Khi mở rộng lên 10+ khách hàng, chi phí bảo trì \$350/tháng được chia sẻ giúp biên lợi nhuận gộp tăng lên ~68%).*

## 3. Phân tích ROI giả định cho Khách hàng (Ngân hàng vừa)
- **Chi phí hiện tại (ước tính):** 100 vụ lừa đảo/năm × \$220–\$250/vụ takedown (theo giá công khai Netcraft/FortiRecon) + nền tảng \$15k–\$30k = **\$38.100 – \$54.400/năm**.
- **Chi phí với BrandShield `S2B`:** **\$24.000/năm** + ~12 giờ/tháng nhân sự SOC nội bộ bấm duyệt 1-click.
- **Lợi ích ròng kỳ vọng:** Tiết kiệm \$14k–\$30k/năm so với gói hãng ngoại đồng thời chủ động dữ liệu nội địa. *Lưu ý: Giá trị này cần kiểm chứng qua phỏng vấn `WTP-01`.*

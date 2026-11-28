# 04. Phân tích Đối thủ & Bảng giá Công khai (Competitor Analysis)

Toàn bộ dữ liệu dưới đây được kiểm toán ở Giai đoạn II (34 bản ghi giá và 10 ma trận tính năng). Tuyệt đối không bịa giá khi nhà cung cấp không công khai (`UNKNOWN / QUOTE REQUIRED`).

## 1. Bảng giá chuẩn hóa trên cùng một phạm vi dịch vụ
**Kịch bản chuẩn hóa:** 1 Ngân hàng tầm trung — **5 thương hiệu bảo vệ, 500.000 URL/tháng phân tích, 100 vụ gỡ bỏ (takedown)/năm**.

| Nhà cung cấp | Phân loại nguồn giá | TCO chuẩn hóa/năm (USD) | Nền tảng / năm | 100 Takedowns | Lưu ý khác biệt phạm vi |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **BrandShield Sentinel (Software-Only)** | `HYPOTHETICAL TARGET` | **\$24.000** | \$24.000 | SOC nội bộ tự gửi | Chưa gồm nhân công takedown; COGS \$10.200/năm |
| **BrandShield Sentinel (Assisted)** | `HYPOTHETICAL TARGET` | **\$32.000** | \$24.000 | \$8.000 | Gồm hỗ trợ lập & gửi 100 hồ sơ; COGS \$17.520/năm |
| **Netcraft (UK G-Cloud 15)** | `PUBLIC VERIFIED PRICE` | **\$38.100 – \$53.340** | £12k–£24k (~$15,2k–$30,5k) | £18k (~$22,9k) | **Bao gồm mạng chặn trình duyệt toàn cầu** (Chrome/Edge/Safari) mà BrandShield v1 chưa có |
| **Fortinet FortiRecon** | `PUBLIC VERIFIED MSRP` | **\$54.400** | \$29.400 (SKU 500 assets) | \$25.000 (2x50 credits) | Bao gồm quét EASM rộng hơn; giá chiết khấu đại lý có thể thấp hơn 15–30% |
| **Bolster AI** | `ESTIMATED (Vendr)` / Official `QUOTE` | ~\$37.500 *(ước tính)* | `UNKNOWN` | `UNKNOWN` | Không phải báo giá chính thức từ Bolster |
| **Google Cloud Web Risk** | `PUBLIC VERIFIED PRICE` | \$2.400 *(Chỉ API)* | \$0,50/1k >100k | Không có | **KHÔNG tương đương phạm vi** — chỉ Lookup API danh sách đen |
| **Fortra PhishLabs / Doppel** | `UNKNOWN / QUOTE REQUIRED` | `UNKNOWN` | `UNKNOWN` | `UNKNOWN` | Chỉ báo giá theo hợp đồng doanh nghiệp riêng |
| **VCS / VNPT VCI / NCS (VN)** | `UNKNOWN / QUOTE REQUIRED` | `UNKNOWN` | `UNKNOWN` | `UNKNOWN` | Thế mạnh lớn về quan hệ VNNIC/ISP nội địa; thiếu tự động hóa AI phân tầng |
| **CyStack Protect Data** | `PUBLIC VERIFIED PRICE` | \$9.600+ *(20M+ VND/tháng)* | \$9.600+ | Không công khai | Tập trung giám sát/DLP, không tương đương gói takedown tự động |

## 2. Bốn khoảng trống cấu trúc thị trường
1. `GAP-01` (Tốc độ vs Chi phí & Minh bạch): Đối thủ toàn cầu mạnh nhưng đắt (\$38k–\$54k+/năm) và khó tùy biến cho ngân hàng tầm trung SEA.
2. `GAP-02` (AI hộp đen & Chi phí LLM): Một số nền tảng AI mới thiếu minh bạch ngưỡng quyết định hoặc phụ thuộc mô hình nặng/VLM tốn kém.
3. `GAP-03` (Khoảng trống tự động hóa tại VN/SEA): Nhà cung cấp nội địa mạnh về gỡ bỏ VNNIC/ISP nhưng phụ thuộc nhiều vào thao tác thủ công của chuyên viên SOC.
4. `GAP-04` (Cloaking & Tái xuất): Kẻ gian xoay vòng hạ tầng nhanh khiến quy trình xử lý từng domain riêng lẻ không theo kịp.

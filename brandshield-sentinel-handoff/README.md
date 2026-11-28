# BrandShield Sentinel

**Hệ thống phát hiện, gom cụm bộ công cụ lừa đảo (Phishing Kit) và lập hồ sơ gỡ bỏ website giả mạo thương hiệu — chạy hoàn toàn trên CPU, không phụ thuộc paid LLM API.**

BrandShield Sentinel giúp các ngân hàng, ví điện tử và đội bảo mật (SOC) phát hiện sớm website giả mạo thương hiệu, tự động lọc bỏ hơn 80% đường dẫn không cần tải trình duyệt, gom các tên miền dùng chung một bộ Phishing Kit thành một chiến dịch và tạo sẵn hồ sơ chứng cứ để chuyên viên duyệt gỡ bỏ chỉ bằng 1-click.

- **Khách hàng mục tiêu chính:** Ngân hàng thương mại bán lẻ, Trung gian thanh toán / Ví điện tử tại Việt Nam & Đông Nam Á (và đối tác MSSP nội địa).
- **Trạng thái dự án hiện tại:** `PROTOTYPED / CONDITIONAL GO (86.0/100)` — Đã hoàn tất nghiên cứu Giai đoạn I–II, kiểm chứng dữ liệu thực tế và chạy 6 thực nghiệm PoC tái lập được trên CPU. **Chưa phải phần mềm production**; đang chuyển giao sang đội phát triển để dựng MVP thử nghiệm song song (Shadow Pilot 10 tuần).

---

## Mục lục nhanh
- [1. Dự án trong 60 giây](#1-dự-án-trong-60-giây)
- [2. Bài toán khách hàng (Ví dụ minh họa)](#2-bài-toán-khách-hàng-ví-dụ-minh-họa)
- [3. BrandShield làm gì?](#3-brandshield-làm-gì)
- [4. Hệ thống hoạt động như thế nào?](#4-hệ-thống-hoạt-động-như-thế-nào)
- [5. Điểm khác biệt so với giải pháp hiện có](#5-điểm-khác-biệt-so-với-giải-pháp-hiện-có)
- [6. Datasets & Mức độ sẵn sàng dữ liệu](#6-datasets--mức-độ-sẵn-sàng-dữ-liệu)
- [7. Kiến trúc kỹ thuật (Technical Architecture)](#7-kiến-trúc-kỹ-thuật-technical-architecture)
- [8. Giá trị kinh doanh (Business Value)](#8-giá-trị-kinh-doanh-business-value)
- [9. Nền tảng khoa học (Scientific Foundation)](#9-nền-tảng-khoa-học-scientific-foundation)
- [10. Trạng thái dự án hiện tại](#10-trạng-thái-dự-án-hiện-tại)
- [11. Quick Start & Onboarding](#11-quick-start--onboarding)
- [12. Roadmap (Lộ trình triển khai)](#12-roadmap-lộ-trình-triển-khai)
- [13. Dành cho Developer](#13-dành-cho-developer)
- [14. Dành cho Business Team](#14-dành-cho-business-team)
- [15. Hạn chế & Câu hỏi mở (Limitations & Open Questions)](#15-hạn-chế--câu-hỏi-mở-limitations--open-questions)
- [16. Cộng tác trong nhóm (Team Collaboration)](#16-cộng-tác-trong-nhóm-team-collaboration)

> **Người mới bắt đầu?** Đọc [docs/00_START_HERE.md](docs/00_START_HERE.md) để chọn đúng lộ trình đọc cho vai trò Business, Developer hoặc Researcher.

---

## 1. Dự án trong 60 giây

- **Ai gặp vấn đề?** Các ngân hàng bán lẻ, ví điện tử và tổ chức tài chính tại Việt Nam và Đông Nam Á, nơi đội SOC phải bảo vệ khách hàng trước hàng trăm website giả mạo mỗi tháng.
- **Điều gì đang xảy ra hôm nay?** Kẻ tấn công đăng ký hàng chục tên miền nhái thương hiệu dùng chung một bộ mã nguồn lừa đảo (Phishing Kit) và xoay vòng liên tục trong vài giờ. Các công cụ giám sát cũ đổ hàng nghìn cảnh báo giả vào đội SOC, trong khi chuyên viên mất 20–45 phút để điều tra và soạn một bộ hồ sơ gỡ bỏ.
- **Tại sao điều này nguy hiểm và tốn kém?** Quy định pháp lý mới (như Quyết định 2345/QĐ-NHNN tại Việt Nam và Khung Trách nhiệm Chung MAS/IMDA SRF tại Singapore) khiến tổ chức tài chính chịu áp lực trực tiếp về uy tín và bồi hoàn nếu chậm ngăn chặn. Thuê giải pháp toàn cầu (Netcraft, FortiRecon) tiêu tốn \$38.000–\$54.000+/năm cho quy mô ngân hàng vừa.
- **BrandShield thay đổi điều gì?** Hệ thống dùng mô hình nhẹ để lọc nhanh ở mức URL trước; chỉ những trường hợp khó mới tải mã nguồn HTML tĩnh để kiểm tra sâu, tự động gom các trang dùng chung Phishing Kit và tạo sẵn bộ hồ sơ chứng cứ chuẩn VNNIC/Registrar.
- **Tại sao thay đổi này quan trọng?** Thực nghiệm trên dữ liệu thực 2024–2025 cho thấy BrandShield cắt giảm **79,6% chi phí hạ tầng crawl**, chạy hoàn toàn trên CPU (**\$0 chi phí paid LLM API**), và gom được **55,28% trang lừa đảo** vào các cụm Kit tái sử dụng để xử lý theo lô.

---

## 2. Bài toán khách hàng (Ví dụ minh họa)

> *Lưu ý: Kịch bản dưới đây là **ví dụ minh họa thực tế (Illustrative Scenario)** tổng hợp từ nghiên cứu thị trường (`BP-02`, `BP-07`, `BP-09`, `BP-13`), không phải số liệu triển khai của một khách hàng cụ thể.*

| Giai đoạn | Trước khi có BrandShield | Với BrandShield Sentinel (Mục tiêu MVP) | Kết quả kỳ vọng |
| :--- | :--- | :--- | :--- |
| **Phát hiện & Lọc** | 15.000 URL nghi ngờ/ngày từ CT Logs và báo cáo người dùng; hệ thống cũ crawl toàn bộ hoặc bắn hàng trăm cảnh báo giả vào SOC. | `M1` lọc nhanh bằng URL (`0,32 ms/URL`), bỏ qua ~80% ca rõ ràng; `M2` chỉ tải HTML tĩnh cho ~19,7% ca mơ hồ và chỉ chuyển ~11,25% ca khó nhất cho SOC. | Giảm ~80% chi phí crawl và ~89% khối lượng lọc thủ công. |
| **Điều tra chiến dịch** | 12 tên miền giả mạo mới xuất hiện trong tuần đều bị mở 12 ticket rời rạc; mỗi chuyên viên điều tra lại từ đầu. | `M3` nhận ra 12 tên miền dùng chung khung DOM của cùng 1 Phishing Kit (`1,33 ms/trang`) và gộp vào 1 chiến dịch duy nhất. | Giảm công sức điều tra lặp lại cho cùng một Phishing Kit. |
| **Lập hồ sơ gỡ bỏ** | Chuyên viên mất 20–45 phút chụp ảnh, soi form, tra RDAP/WHOIS và soạn đơn gửi VNNIC hoặc nhà đăng ký quốc tế. | `M4` tự động gắn nhãn thương hiệu bị nhắm mục tiêu và xuất sẵn bộ chứng cứ chuẩn; chuyên viên kiểm tra và bấm **1-click Phê duyệt**. | Rút thời gian chuẩn bị hồ sơ từ 20–45 phút xuống `<2 phút` mà vẫn kiểm soát an toàn False Positive. |

---

## 3. BrandShield làm gì?

| Feature (Tính năng) | Giải thích đơn giản | Giá trị cho khách hàng | Input | Output | Trạng thái |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **M1 — Zero-Crawl URL Router** | Dùng mô hình nhẹ chấm điểm ngay chuỗi URL và phát hiện tên miền cloud miễn phí (`pages.dev`, `firebaseapp.com`). | Loại bỏ ~80% URL không cần tải trang web, tiết kiệm hạ tầng và tăng tốc xử lý. | Raw URL, Domain | Risk Score (0–1), Routing Decision (`AUTO` / `ESCALATE_M2`) | `PROTOTYPED` |
| **M2 — Adaptive Static-HTML Cascade** | Chỉ tải HTML tĩnh an toàn (không chạy JavaScript) cho ca mơ hồ; tự điều chỉnh ngưỡng rủi ro theo phản hồi SOC. | Kiểm soát độ chính xác ổn định dù kẻ tấn công đổi chiến thuật theo thời gian; giảm tải SOC. | URL + Static HTML + Delayed SOC Labels | Verdict (`PHISH` / `BENIGN` / `DEFER_SOC`), Conformal Bounds | `PROTOTYPED` |
| **M3 — Guarded SimHash Kit Clustering** | Tạo "dấu vân tay" khung cấu trúc HTML để gom các trang lừa đảo dùng chung Phishing Kit, kèm bộ lọc chặn mẫu web sạch. | Gỡ bỏ theo lô thay vì xử lý lẻ từng tên miền; giảm 31x nguy cơ gộp nhầm web sạch. | Flagged Static HTML | `kit_cluster_id`, SimHash 64-bit, danh sách trang cùng cụm | `PROTOTYPED` |
| **M4A — Zero-Shot Brand Attribution** | So khớp từ điển tài sản thương hiệu (tiêu đề, meta, URL, nội dung) để biết trang lừa đảo đang nhắm vào thương hiệu nào mà không cần gọi LLM. | Mở rộng từ 5 lên 1.000 thương hiệu không cần train lại mô hình, \$0 chi phí API LLM. | URL + Static HTML + Brand Dictionary | `target_brand`, Confidence Score | `PROTOTYPED` |
| **M4B — Deterministic Evidence Compiler & 1-Click Gate** | Tự động gom bằng chứng kỹ thuật (form mật khẩu, redirect, DOM hash, RDAP/ASN) thành mẫu đơn chuẩn VNNIC/Registrar chờ chuyên viên duyệt 1-click. | Rút ngắn thời gian lập hồ sơ gỡ bỏ xuống `<2 phút`, tránh rủi ro pháp lý do gỡ nhầm. | Verified Alert + RDAP + Kit Metadata | Takedown Packet (JSON/PDF/Email Template) | `PLANNED` |

> Chi tiết kỹ thuật từng module xem tại [docs/technical/03_MODULE_SPECIFICATIONS.md](docs/technical/03_MODULE_SPECIFICATIONS.md).

---

## 4. Hệ thống hoạt động như thế nào?

Sơ đồ dưới đây mô tả luồng xử lý thực tế của kiến trúc **BrandShield Sentinel v1.4 (`ARCH-C`)** đã chốt ở Giai đoạn II:

```mermaid
flowchart TD
    IN["Nguồn URL đầu vào (CT Logs, SOC Feed, Báo cáo khách hàng)"] --> M1["M1: Zero-Crawl URL Router (LightGBM, 0.32 ms/URL)"]
    M1 -->|"~80.3% Rõ ràng (Auto-Decided)"| AUD["Lấy mẫu kiểm toán ngẫu nhiên 2%"]
    M1 -->|"~19.7% Mơ hồ hoặc Cloud Host"| M2["M2: Tải HTML tĩnh an toàn + LightGBM + Delayed Online ACI"]
    M2 -->|"~8.4% Tự động chốt"| M3["M3: SimHash DOM-Kit Clustering + Benign-Template Blocklist"]
    M2 -->|"~11.3% Cực mơ hồ"| SOC["Hàng đợi SOC Triage (Human-in-the-loop)"]
    M3 --> M4["M4: Zero-Shot Brand Attribution + Đóng gói Hồ sơ VNNIC/RDAP"]
    SOC -->|"Xác nhận & Nhãn trễ 24-48h"| M4
    AUD -->|"Phản hồi hiệu chuẩn"| ACI["Vòng cập nhật Online ACI & Retrain hàng tháng"]
    SOC -->|"Phản hồi nhãn thật"| ACI
    ACI -.-> M2
    M4 --> GATE{"Cổng Duyệt 1-Click của Chuyên viên SOC"}
    GATE -->|"Phê duyệt"| SEND["Gửi hồ sơ gỡ bỏ (VNNIC / Registrar / Google Web Risk)"]
    GATE -->|"Từ chối (False Positive)"| ACI
```

- **Đầu vào:** Luồng URL nghi ngờ từ Certificate Transparency (CT) Logs, cổng email hoặc phản ánh khách hàng.
- **Xử lý:** Lọc 2 tầng (`M1 → M2`) giúp giảm ~80% chi phí crawl; các ca xác định nguy hiểm đi qua gom cụm Kit (`M3`) và gắn nhãn thương hiệu + đóng gói chứng cứ (`M4`).
- **Đầu ra:** Gói chứng cứ gỡ bỏ chuẩn hóa đi qua cổng phê duyệt 1-click của con người, đồng thời trả nhãn phản hồi về vòng tự hiệu chuẩn (`Online ACI`).

---

## 5. Điểm khác biệt so với giải pháp hiện có

Bảng so sánh dưới đây áp dụng chung một kịch bản chuẩn hóa (**5 thương hiệu, 500.000 URL/tháng, 100 vụ gỡ bỏ/năm**). Các thông tin không công khai được ghi rõ là `UNKNOWN`.

| Tiêu chí | **BrandShield Sentinel v1.4** *(Đề xuất / Đã prototype)* | **Netcraft** *(Thương mại)* | **Fortinet FortiRecon** *(Thương mại)* | **Bolster AI** *(Thương mại)* | **Google Cloud Web Risk** *(Hạ tầng API)* | **VCS / VNPT / NCS** *(Nội địa VN)* |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Chi phí chuẩn hóa/năm** | **\$24k** (Software-only) / **\$32k** (Assisted) *(Giả định)* | **\$38,1k – \$53,3k** *(Public Verified — UK G-Cloud 15)* | **\$54,4k** *(Public Verified MSRP)* | ~\$37,5k *(Estimated Vendr; Official QUOTE)* | \$2,4k *(Chỉ Lookup API — không tương đương)* | `UNKNOWN / QUOTE REQUIRED` |
| **Chi phí paid LLM API** | **\$0** *(Đã đo trên CPU)* | `UNKNOWN` | `UNKNOWN` | Dùng AI/CV nặng nội bộ | Không áp dụng | `UNKNOWN` |
| **Cắt giảm chi phí crawl** | **80,34%** *(Đã đo ở `EXP-P2-01`)* | `UNKNOWN` | `UNKNOWN` | `UNKNOWN` | Không crawl HTML | `UNKNOWN` |
| **Gom cụm Kit theo DOM** | **55,28%** trang phishing *(Đã đo ở `EXP-P2-01`)* | Có năng lực tương quan nội bộ | `UNKNOWN` | Có | Không | Bán thủ công |
| **Mạng chặn trình duyệt toàn cầu** | **Chưa có** ở v1 *(tích hợp API Google Web Risk)* | **Rất mạnh** (Chrome/Edge/Safari) | Không | Hạn chế | **Rất mạnh** (Safe Browsing) | Không |
| **Hồ sơ chuẩn VNNIC/ISP VN** | **Có** *(Planned trong `M4B`)* | Thấp | Thấp | Thấp | Không | **Rất cao** |

> Chi tiết 34 bản ghi giá công khai và phân tích đầy đủ xem tại [docs/business/04_COMPETITOR_ANALYSIS.md](docs/business/04_COMPETITOR_ANALYSIS.md) và [docs/business/06_PRICING_AND_UNIT_ECONOMICS.md](docs/business/06_PRICING_AND_UNIT_ECONOMICS.md).

---

## 6. Datasets & Mức độ sẵn sàng dữ liệu

Mọi dataset trong bảng dưới đều đã được tải và kiểm tra schema thực tế bằng script [scripts/dataset_validator.py](scripts/dataset_validator.py) (không đánh giá dựa trên mô tả web).

| Dataset | Nguồn | Chứa dữ liệu gì | Dùng cho module | Khả năng truy cập | Readiness |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **DS-02-PHRESHPHISH** | Hugging Face (`phreshphish/phreshphish`) | 5.000 mẫu thực 2024–2025: `url`, `html` thô, `label`, `target` thương hiệu, `date`, `lang` (CC-BY-4.0) | `M1`, `M2`, `M3`, `M4A` (Benchmark chính) | Tải & parse thành công | `VERIFIED` |
| **DS-07-TRANCO-TOP1M** | Tranco List (NDSS 2019) | 50.000 tên miền hợp pháp hàng đầu (Open Research Data) | `M1` (Whitelist & negative baseline) | Tải & parse thành công | `VERIFIED` |
| **DS-06-OPENPHISH-FEED** | OpenPhish Community | 299 URL phishing đang hoạt động (chỉ nhãn dương) | `M1` (Seed kiểm thử URL mới) | Tải & parse thành công | `VERIFIED` |
| **DS-01-PHIUSIIL** | UCI ML Repository (#967) | 50.000 dòng, 56 đặc trưng URL+DOM (CC-BY-4.0) | **CẤM dùng làm benchmark chính** (thiên lệch `IsHTTPS=1.0` ở 100% web sạch) | Tải thành công nhưng có bias | `VERIFIED (BIASED)` |
| **DS-03-HF-PHISHING-URL** | Hugging Face (`imanoop7`) | 5.000 URL (MIT) | Phát hiện **49,68% dòng trùng lặp** — chỉ dùng nếu deduplicate | Tải thành công | `VERIFIED (DUPLICATES)` |
| **DS-04 / DS-05 / DS-08** | UCI #327 / URLhaus `/csv/` / PhishPedia GDrive | Tabular / Feed / Ảnh logo | Không dùng trong MVP | Lỗi Timeout / 410 Gone / GDrive HTML wall | `BLOCKED` |

- **Khoảng trống dữ liệu cần lưu ý:** (1) Chưa có dataset công khai về tỷ lệ chấp nhận đơn gỡ bỏ của registrar/VNNIC (`M4B`); (2) `DS-02-PHRESHPHISH` có 83,7% tiếng Anh, rất ít mẫu ngân hàng tiếng Việt → cần kiểm chứng trong Shadow Pilot.
- Xem chi tiết tại [docs/data/01_DATASET_CATALOG.md](docs/data/01_DATASET_CATALOG.md) và [docs/data/02_DATA_DICTIONARY.md](docs/data/02_DATA_DICTIONARY.md).

---

## 7. Kiến trúc kỹ thuật (Technical Architecture)

> *Lưu ý: Phần lõi ML (`M1–M4A`) đã ở mức `PROTOTYPED` (chạy thật qua Python scripts). Các thành phần Backend API, Database và Frontend SOC là **kiến trúc đề xuất (`PROPOSED`)** cho giai đoạn xây dựng MVP.*

- **Machine Learning Core (`PROTOTYPED`):** Python 3.13, `LightGBM`, `scikit-learn` (TF-IDF), `SimHash 64-bit` (LSH), `Delayed-Feedback Online ACI`. Chạy 100% trên CPU (`0,32–1,52 ms/URL`).
- **Backend API (`PROPOSED`):** FastAPI (Python) cung cấp REST Endpoints cho tiếp nhận URL, hàng đợi SOC và xuất gói chứng cứ. Xem [schemas/api/proposed_openapi.yaml](schemas/api/proposed_openapi.yaml).
- **Database & Cache (`PROPOSED`):** PostgreSQL lưu trữ alerts, kit clusters, brand profiles, audit logs; Redis lưu chỉ mục SimHash 30 ngày & Benign-Template Blocklist. Xem [schemas/database/proposed_schema.sql](schemas/database/proposed_schema.sql).
- **Frontend SOC Dashboard (`PROPOSED`):** Giao diện tối giản cho chuyên viên SOC xử lý 11,25% hàng đợi bất định và bấm **1-click Phê duyệt** hồ sơ gỡ bỏ.
- **External Services (`PROPOSED`):** RDAP/WHOIS lookup, OpenPhish/CT Log ingestion, và tùy chọn Google Cloud Web Risk API.
- **Security Controls:** Tải HTML tĩnh trong container cô lập (không chạy JS, chặn SSRF), cấm lưu mẫu HTML độc hại vào Git, bắt buộc cổng duyệt 1-click. Xem [docs/technical/10_SECURITY_AND_PRIVACY.md](docs/technical/10_SECURITY_AND_PRIVACY.md).

---

## 8. Giá trị kinh doanh (Business Value)

- **Economic Buyer:** CISO / Giám đốc An toàn Thông tin hoặc Giám đốc Quản trị Rủi ro Gian lận tại ngân hàng & ví điện tử.
- **Operational User:** Đội SOC Tier-1/Tier-2 và đội Pháp chế/Brand Protection.
- **KPI đo lường giá trị (North Star Metric — `CAT-TVE`):**
  1. Thời gian từ lúc tiếp nhận URL đến khi có gói chứng cứ gỡ bỏ sẵn sàng duyệt: mục tiêu **`<2 phút`** (so với 20–45 phút thủ công).
  2. Chi phí hạ tầng phân tích: **`\$0,93 / 10.000 URL`** (giảm 79,6% so với Full-Crawl).
  3. Tỷ lệ tự động hóa hàng đợi an toàn: **`88,75%`** (chỉ chuyển 11,25% ca mơ hồ cho SOC).
- **Giả thuyết Mô hình Kinh doanh:**
  - *Gói Software-Only cho SOC nội bộ:* Giả định **\$18.000–\$24.000/năm** (COGS ước tính \$10.200/năm → biên lợi nhuận gộp ~57,5%–68%).
  - *Kênh OEM cho MSSP nội địa (VCS/VNPT/CyStack):* Cấp phép động cơ lõi **\$60.000–\$85.000/năm**.
- **Trạng thái kiểm chứng WTP:** Giá đối thủ toàn cầu đã xác thực công khai (\$38k–\$54k/năm), nhưng **chưa có phỏng vấn khách hàng trực tiếp tại Việt Nam** — đây là cổng kiểm chứng bắt buộc trước khi thương mại hóa. Xem [docs/business/06_PRICING_AND_UNIT_ECONOMICS.md](docs/business/06_PRICING_AND_UNIT_ECONOMICS.md).

---

## 9. Nền tảng khoa học (Scientific Foundation)

| Thành phần kỹ thuật | Phương pháp học thuật | Bài báo nền tảng | Tại sao quan trọng | Trạng thái kiểm chứng |
| :--- | :--- | :--- | :--- | :--- |
| **M1+M2 Cascaded Inference** | Cost-Sensitive Cascading & Selective Deferral | Jitkrittum et al. (NeurIPS '23); *C3PO* (NeurIPS '25) | Tránh trả chi phí crawl cho 80% URL dễ phân loại | **Đã chạy thực nghiệm** (`EXP-P2-01`) |
| **M2 Drift Control** | Online Adaptive Conformal Inference (ACI) & Nonconformity | Gibbs & Candès (NeurIPS '21, JMLR '24); *TRANSCENDENT* (IEEE S&P '22) | Giữ ổn định biên lỗi khi chiến dịch phishing thay đổi theo thời gian | **Đã chạy thực nghiệm** (`EXP-01B`, `EXP-P2-01`) |
| **M3 Kit Clustering** | Structural DOM Fingerprinting / SimHash LSH | *PhishFarm* (IEEE S&P '19); *Sunrise to Sunset* (USENIX Sec '20); *MANTIS* (IEEE S&P '25) | Gom cụm tên miền dùng chung Phishing Kit để gỡ bỏ theo lô | **Đã chạy thực nghiệm** (`EXP-02`, `EXP-P2-02`) |
| **M4A Brand Attribution** | Reference-Based Brand Matching (CPU Zero-Shot) | *Phishpedia* (USENIX '21); *PhishIntention* (USENIX '22); *KnowPhish* (USENIX '24) | Xác định thương hiệu mục tiêu mà không cần GPU hay paid LLM | **Đã chạy thực nghiệm** (`EXP-P2-01`) |

> Chi tiết 33+ bài báo và phân tích ranh giới cái cũ vs cái mới xem tại [docs/research/01_LITERATURE_REVIEW.md](docs/research/01_LITERATURE_REVIEW.md) và [docs/research/06_NOVELTY_AUDIT.md](docs/research/06_NOVELTY_AUDIT.md).

---

## 10. Trạng thái dự án hiện tại

| Hạng mục | Trạng thái | Ghi chú trung thực |
| :--- | :--- | :--- |
| Nghiên cứu khách hàng, đối thủ, học thuật (123+ nguồn) | `COMPLETED` | Lưu đầy đủ tại `docs/business/` và `docs/research/`. |
| Kiểm chứng tải thực tế 8 bộ dataset | `COMPLETED` | 5 `VERIFIED`, 3 `BLOCKED` (có log lỗi cụ thể). |
| 6 thực nghiệm PoC tái lập được trên CPU (`$0` LLM) | `COMPLETED` | `EXP-01`, `EXP-01B`, `EXP-02`, `EXP-03`, `EXP-P2-01`, `EXP-P2-02`. |
| Prototype Python lõi ML (`M1`, `M2`, `M3`, `M4A`) | `PROTOTYPED` | Chạy qua CLI scripts trong `scripts/`. |
| Backend FastAPI, PostgreSQL/Redis, Frontend SOC, `M4B` | `PLANNED` | Đã có thiết kế schema & API đề xuất trong `schemas/`, **chưa viết code production**. |
| Phỏng vấn WTP & Shadow Pilot tại ngân hàng Việt Nam | `BLOCKED / PENDING` | Chờ phê duyệt liên hệ khách hàng thực tế. |

---

## 11. Quick Start & Onboarding

### A. Chạy kiểm tra chất lượng tài liệu & bảo mật (Chạy được ngay)
```bash
python --version   # Yêu cầu Python >= 3.10
python scripts/qa_check.py
```

### B. Tái lập thực nghiệm PoC trên dữ liệu thật (Chạy được ngay)
1. Cài thư viện cần thiết:
```bash
pip install pandas numpy pyarrow requests scikit-learn lightgbm scipy datasets pyyaml
```
2. Tải và kiểm chứng mẫu dữ liệu `DS-02-PHRESHPHISH` (lưu cục bộ vào `data/samples/`, đã được `.gitignore` chặn commit):
```bash
python scripts/run_dataset_validation.py
```
3. Chạy thực nghiệm Ablation & Pareto (`EXP-P2-01`):
```bash
python scripts/run_phase2_ablation_pareto.py
```

### C. Lộ trình Onboarding cho Developer mới
1. Đọc [docs/technical/01_SYSTEM_ARCHITECTURE.md](docs/technical/01_SYSTEM_ARCHITECTURE.md) và [docs/technical/03_MODULE_SPECIFICATIONS.md](docs/technical/03_MODULE_SPECIFICATIONS.md).
2. Xem phân tách Schema thực tế vs đề xuất tại [schemas/README.md](schemas/README.md).
3. Xem phạm vi MVP tại [docs/product/03_MVP_SCOPE.md](docs/product/03_MVP_SCOPE.md) và danh sách công việc ưu tiên tại [docs/handoff/IMPLEMENTATION_BACKLOG.md](docs/handoff/IMPLEMENTATION_BACKLOG.md).

---

## 12. Roadmap (Lộ trình triển khai)

| Giai đoạn | Thời gian | Mục tiêu cốt lõi | Tiêu chí nghiệm thu (Acceptance Criteria) |
| :--- | :--- | :--- | :--- |
| **Giai đoạn 1 — Pre-MVP Validation** | Tuần 1–3 | Kiểm chứng tái huấn luyện LightGBM hàng tháng (`EXP-P2-03`) + 10 phỏng vấn CISO/MSSP (`WTP-01`). | `Auto-FNR <= 12%` ở `Auto-FPR <= 2%`; `>= 3/10` cam kết pilot trả phí. |
| **Giai đoạn 2 — MVP Engineering** | Tuần 4–6 | Dựng Backend FastAPI, PostgreSQL/Redis, Static Fetcher cô lập, `M4B` VNNIC Packet & giao diện duyệt 1-click. | Xử lý ổn định 500k URL/tháng trên 2 VM CPU; vượt qua SSRF security test. |
| **Giai đoạn 3 — Bank Shadow Pilot** | Tuần 7–10 | Chạy song song 30 ngày tại 1–2 ngân hàng VN trên luồng URL thực tế (`PILOT-01`). | `Recall@FPR=1% >= 80%` trên dữ liệu ngân hàng VN; thời gian ra gói chứng cứ `<2 phút`. |
| **Giai đoạn 4 — v2 Enterprise** | Tháng 4–9 | Bổ sung Tầng 2.5 Headless render có chọn lọc cho trang JS-cloaking & đồ thị CT-pDNS (khi có dữ liệu). | Mở rộng độ phủ lên trang React/Turnstile cloaking mà giữ chi phí crawl giảm >60%. |

---

## 13. Dành cho Developer
- [Kiến trúc hệ thống (System Architecture)](docs/technical/01_SYSTEM_ARCHITECTURE.md)
- [Đặc tả từng Module (`M1–M4`)](docs/technical/03_MODULE_SPECIFICATIONS.md)
- [Thuật toán & Mô hình (Algorithms & Models)](docs/technical/04_ALGORITHMS_AND_MODELS.md)
- [Đặc tả API đề xuất (API Specification)](docs/technical/05_API_SPECIFICATION.md)
- [Cấu trúc Cơ sở dữ liệu (Database Schema)](docs/technical/06_DATABASE_SCHEMA.md)
- [Từ điển Dữ liệu (Data Dictionary)](docs/data/02_DATA_DICTIONARY.md)
- [Hướng dẫn Testing & Validation](docs/technical/09_TESTING_AND_VALIDATION.md)
- [Danh sách công việc triển khai (Implementation Backlog)](docs/handoff/IMPLEMENTATION_BACKLOG.md)

---

## 14. Dành cho Business Team
- [Tổng quan Sản phẩm (Product Overview)](docs/business/01_PRODUCT_OVERVIEW.md)
- [Bài toán Khách hàng (Customer Problem)](docs/business/02_CUSTOMER_PROBLEM.md)
- [Tuyên bố Giá trị (Value Proposition)](docs/business/03_VALUE_PROPOSITION.md)
- [Phân tích Đối thủ & Bảng giá (Competitor Analysis)](docs/business/04_COMPETITOR_ANALYSIS.md)
- [Mô hình Kinh doanh & Unit Economics](docs/business/06_PRICING_AND_UNIT_ECONOMICS.md)
- [Lộ trình Sản phẩm (Product Roadmap)](docs/business/07_PRODUCT_ROADMAP.md)
- [Hướng dẫn Onboarding cho Business](docs/handoff/BUSINESS_ONBOARDING.md)

---

## 15. Hạn chế & Câu hỏi mở (Limitations & Open Questions)

1. **Mù trước trang JS-Only / Cloaking nặng:** `M2` chỉ phân tích HTML tĩnh để giữ chi phí thấp (`$0,93 / 10k URL`), nên có thể bỏ sót trang chỉ render bằng JavaScript phía trình duyệt hoặc dùng Cloudflare Turnstile.
2. **Tỷ lệ bỏ lọt (`Auto-FNR = 33,33%`) khi không retrain mô hình:** Kết quả `EXP-P2-01` giữ nguyên trọng số LightGBM suốt 8 tháng; cần kiểm chứng `EXP-P2-03` với tái huấn luyện hàng tháng.
3. **Độ chính xác gán nhãn thương hiệu (`69,54%` precision):** Không đủ an toàn để gửi đơn gỡ bỏ tự động hoàn toàn — bắt buộc giữ cổng duyệt 1-click của chuyên viên SOC.
4. **Dữ liệu tiếng Việt & WTP thực địa:** Chưa có bộ dữ liệu phishing ngân hàng tiếng Việt quy mô lớn và chưa hoàn tất phỏng vấn WTP với CISO ngân hàng VN.
5. **Chưa chốt giấy phép mã nguồn (`LICENSE`):** Đang bảo lưu toàn bộ bản quyền chờ chủ sở hữu quyết định.

> Xem danh sách đầy đủ tại [docs/product/05_OPEN_QUESTIONS.md](docs/product/05_OPEN_QUESTIONS.md).

---

## 16. Cộng tác trong nhóm (Team Collaboration)

- Mọi đóng góp (code, tài liệu, thực nghiệm) vui lòng tuân thủ [CONTRIBUTING.md](CONTRIBUTING.md) và chính sách an ninh tại [SECURITY.md](SECURITY.md).
- Sử dụng mẫu [Bug Report](.github/ISSUE_TEMPLATE/bug_report.md) khi báo lỗi và [Pull Request Template](.github/PULL_REQUEST_TEMPLATE.md) khi gửi thay đổi.
- Chạy `python scripts/qa_check.py` trước khi mở Pull Request.

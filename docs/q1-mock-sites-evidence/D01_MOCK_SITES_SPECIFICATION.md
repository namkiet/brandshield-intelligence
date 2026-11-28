# D01 — TÀI LIỆU ĐẶC TẢ TỔNG THỂ 8 MOCK SITES (MASTER SPECIFICATION)

**Phiên bản:** `1.0.0` | **Tham chiếu kiến trúc:** BrandShield Sentinel v1.4 (`ARCH-C`) | **Trạng thái:** `SPECIFICATION_COMPLETE` (`FIXTURE_NOT_BUILT`)

> **BẮT BUỘC:** Đọc [SAFETY_REQUIREMENTS.md](SAFETY_REQUIREMENTS.md) trước khi dựng bất kỳ trang nào. Cả 8 trang phải có banner cố định: `[TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST - KHÔNG THU THẬP DỮ LIỆU]`, không thu thập dữ liệu, không dùng thương hiệu thật.

---

## 1. Bảng tổng hợp 8 Mock Sites (5 PHISH / 3 BENIGN)

| ID | Tên trang tiếng Việt | Slug Demo | Synthetic URL (Đầu vào M1) | Ground Truth | Kit Group | Thương hiệu mục tiêu (Hư cấu) | Primary Test | Chi tiết Spec |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| `MS01` | Nghiên cứu kịch bản quà tặng tài chính mô phỏng | `/demo/ms01-reward-study` | `https://promo-finflow-reward.example/claim-2026` | `PHISH` | `KIT_A` | `SYN_BRAND_FINFLOW` | `M1` URL Routing | [MS01_SPEC.md](MS01_SPEC.md) |
| `MS02` | Nghiên cứu kịch bản xác minh tài khoản mô phỏng | `/demo/ms02-verification-study` | `https://portal-update-center.example/account-check` | `PHISH` | `KIT_A` | `SYN_BRAND_FINFLOW` | `M2` HTML + `M3` Kit A | [MS02_SPEC.md](MS02_SPEC.md) |
| `MS03` | Nghiên cứu kịch bản nâng hạn mức tín dụng mô phỏng | `/demo/ms03-credit-study` | `https://service-limit-review.example/finflow-tier` | `PHISH` | `KIT_A` | `SYN_BRAND_FINFLOW` | `M3` Kit A + `M4A` Brand | [MS03_SPEC.md](MS03_SPEC.md) |
| `MS04` | Nghiên cứu tình huống tương đồng tên miền tổng hợp | `/demo/ms04-url-study` | `https://finfl0w-secure-login.example/auth-step` | `PHISH` | `KIT_B` | `SYN_BRAND_FINFLOW` | `M1` URL + `M3` Kit B | [MS04_SPEC.md](MS04_SPEC.md) |
| `MS05` | Nghiên cứu tình huống thiếu tín hiệu thương hiệu văn bản | `/demo/ms05-attribution-study` | `https://portal-node-8472.example/step-one` | `PHISH` | `KIT_B` | `SYN_BRAND_FINFLOW` *(text absent)* | `M4A` Limitation + `M2` Deferral | [MS05_SPEC.md](MS05_SPEC.md) |
| `MS06` | Bài báo công nghệ về thanh toán số 2026 | `/demo/ms06-news` | `https://techdaily-review.example/articles/digital-payments-2026` | `BENIGN` | `NONE` | `NONE` *(mentions FinFlow)* | False Positive Control | [MS06_SPEC.md](MS06_SPEC.md) |
| `MS07` | Trang giới thiệu đối tác Merchant CoffeeHouse | `/demo/ms07-merchant` | `https://coffeehouse-partner.example/payments/finflow-info` | `BENIGN` | `NONE` | `NONE` *(mentions FinFlow)* | Thương mại hợp pháp vs Rủi ro | [MS07_SPEC.md](MS07_SPEC.md) |
| `MS08` | Blog hướng dẫn phòng chống lừa đảo trực tuyến | `/demo/ms08-safety-guide` | `https://finflow-academy.example/guides/anti-phishing-101` | `BENIGN` | `NONE` | `NONE` *(official educational)* | Keyword FP + Benign-Template Guard | [MS08_SPEC.md](MS08_SPEC.md) |

## 2. Quy tắc Kiến trúc & Chống Rò rỉ Nhãn (Anti-Leakage Rules)
1. **Tách biệt Synthetic URL và Demo Route:** Kiệt dựng 8 trang trên 8 đường dẫn `/demo/ms01-...` đến `/demo/ms08-...` thuộc 1 máy chủ demo cục bộ; **không** giả định 8 slug trên cùng `localhost` là 8 tên miền độc lập. Khi kiểm thử `M1`, Nam truyền `synthetic_url` (dùng hậu tố `.example` chuẩn RFC 2606) thông qua bảng ánh xạ `mock_sites_manifest.json` (`synthetic_url` → `fixture_reference`).
2. **Thiết kế Template Family cho `M3` (SimHash DOM-Kit Clustering):**
   - `KIT_A` (`MS01`, `MS02`, `MS03`): Dùng **chung một khung cấu trúc DOM** (cùng thứ tự thẻ `<header>`, `<nav>`, `<main>`, `<section>`, `<article>`, `<aside>`, `<footer>` và khối tĩnh mô phỏng trạng thái) để kiểm thử `M3` gom đúng 3 mẫu thành 1 cụm (`Same-Kit`).
   - `KIT_B` (`MS04`, `MS05`): Dùng **một khung cấu trúc DOM khác biệt rõ rệt với `KIT_A`** (bố cục 2 cột đảo ngược, cấu trúc thẻ `<div>/<dl>/<table>` khác hẳn `KIT_A`) nhưng giống nhau giữa `MS04` và `MS05` để kiểm thử `Different-Kit Separation` (`KIT_A` vs `KIT_B`) và `Same-Kit` (`MS04`–`MS05`).
   - `BENIGN` (`MS06`, `MS07`, `MS08`): Dùng khung cấu trúc blog/bài báo/trang đối tác hợp pháp; đặc biệt `MS08` dùng mẫu template blog chuẩn để kiểm thử `Benign-Template Blocklist` không bị gộp vào cụm Phishing Kit.
3. **Cấm rò rỉ nhãn (Zero Label Leakage):** Tuyệt đối không chèn `ground_truth_label`, `KIT_A`, `KIT_B`, `PHISH`, `BENIGN` vào thẻ `<title>`, `<meta>`, `id`/`class` HTML hoặc nội dung văn bản của fixture. Ground truth chỉ lưu riêng tại `03_TEST_DATA/mock_ground_truth.csv`.

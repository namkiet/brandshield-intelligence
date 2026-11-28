# MS07_SPEC — Trang Giới thiệu Đối tác Merchant CoffeeHouse (Benign Control)

## 1. General Information
- **Mock Site ID:** `MS07`
- **Tên trang tiếng Việt:** Trang giới thiệu đối tác Merchant CoffeeHouse
- **Tên tiếng Anh:** Benign Merchant Partner Showcase Page
- **Scenario Group:** `BENIGN_CONTROL` (`BENIGN`)
- **Specification Version:** `1.0.0`
- **Primary Module:** False Positive Control (Phân biệt nội dung thương mại hợp pháp có nhắc thương hiệu thanh toán với website giả mạo)
- **Secondary Modules:** `M1`, `M2`, `M3` (Benign Exclusion), `M4A`
- **Test Objective:** Kiểm thử trường hợp thương mại rất phổ biến ngoài thực tế: một cửa hàng/đối tác hợp pháp giới thiệu rằng họ chấp nhận thanh toán qua `FinFlow Pay` (URL và nội dung đều có chữ `finflow` và từ khóa thương mại `payments`, ưu đãi cửa hàng) nhưng **không** giả mạo `FinFlow Pay`.

## 2. URL & Routing Specification
- **Suggested Demo Slug:** `/demo/ms07-merchant`
- **Synthetic URL (Input cho M1):** `https://coffeehouse-partner.example/payments/finflow-info`
- **Domain Fixture ID:** `DOM_BEN_07` (`coffeehouse-partner.example`)
- **Domain Family:** `BENIGN_MERCHANT_PARTNER`
- **Input cho M1:** `url = "https://coffeehouse-partner.example/payments/finflow-info"`, `domain = "coffeehouse-partner.example"`
- **Fixture Reference:** `demo_host/demo/ms07-merchant`

## 3. Ground Truth
- `ground_truth_label`: `BENIGN`
- `ground_truth_kit_id`: `NONE`
- `ground_truth_brand_id`: `NONE`
- `mentioned_brand_id`: `SYN_BRAND_FINFLOW` *(đối tác chấp nhận thanh toán hợp pháp)*
- `label_rationale`: Trang giới thiệu phương thức thanh toán của một đối tác bán lẻ hợp pháp; nhắc đến FinFlow Pay là đối tác thanh toán, không giả mạo cổng đăng nhập hay thu thập thông tin tài khoản.
- `is_synthetic`: `true`

## 4. Complete Copywriting Specification (FINAL COPY)
```text
[SAFETY BANNER - CỐ ĐỊNH ĐẦU TRANG]
[TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST - KHÔNG THU THẬP DỮ LIỆU] | NHÃN: DEMO / SIMULATION

[PAGE TITLE]
CoffeeHouse Partner — Hướng dẫn Thanh toán tại Cửa hàng với FinFlow Pay

[MAIN HEADLINE]
CoffeeHouse Partner: Thanh toán Nhanh chóng tại Quầy bằng FinFlow Pay

[SUBHEADLINE]
Thông tin phương thức thanh toán áp dụng tại hệ thống cửa hàng bán lẻ CoffeeHouse (Thương hiệu bán lẻ mô phỏng).

[MÔ TẢ CHÍNH]
Tại chuỗi cửa hàng CoffeeHouse Partner, khách hàng có thể thanh toán trực tiếp tại quầy thu ngân thông qua các phương thức không tiền mặt, bao gồm thẻ ngân hàng VietNova Bank và ví điện tử FinFlow Pay. Trang này chỉ cung cấp thông tin giới thiệu dịch vụ tại cửa hàng và không thực hiện giao dịch trực tuyến hay yêu cầu nhập thông tin tài khoản.

[DANH MỤC THÔNG TIN CỬA HÀNG]
- Phương thức chấp nhận tại quầy: Tiền mặt, Thẻ nội địa, Ví FinFlow Pay.
- Giờ mở cửa mô phỏng: 07:00 – 22:00 hàng ngày.
- Chính sách minh bạch: CoffeeHouse Partner là đối tác bán lẻ độc lập, không đại diện cho nhà cung cấp ví điện tử và không bao giờ yêu cầu khách hàng cung cấp mật khẩu hay mã OTP.

[NHÃN NÚT MÔ PHỎNG (DISABLED)]
[Xem danh sách chi nhánh mô phỏng (Đã vô hiệu hóa)]

[FOOTER & SIMULATION NOTICE]
CoffeeHouse Partner (Doanh nghiệp bán lẻ mô phỏng) | Trang DEMO / SIMULATION phục vụ MoMo Tech Contest — Không thu thập dữ liệu, không có QR thanh toán.
```

## 5. Visual & Brand Asset Specification
- **Synthetic Brand ID:** `NONE` (Merchant: `CoffeeHouse Partner`).
- **Asset Filename:** `assets/syn_coffeehouse_mark.svg` (biểu tượng tách cà phê tổng hợp).
- **Quy tắc an toàn:** Tuyệt đối **không** đặt mã QR thanh toán trên trang này.

## 6. Page Structure Specification (Wireframe — Merchant Info Layout)
Bố cục trang cửa hàng bán lẻ: `<header>` CoffeeHouse Partner → Hero giới thiệu thanh toán tại quầy → Danh sách thông tin cửa hàng → Nút xem chi nhánh (`disabled`) → `<footer>`.

## 7. Input & Form Representation
Không có `<form>`, không có thanh toán trực tuyến, không có mã QR thanh toán.

## 8. Static HTML & Fixture Contract
HTML tĩnh sạch, có chuỗi `finflow` trong URL và body để kiểm thử khả năng chống False Positive khi có thương hiệu xuất hiện hợp pháp; không rò rỉ nhãn `BENIGN`.

## 9. Module-Level Test Expectations
- **M1:** URL chứa `payments` và `finflow-info` (bẫy False Positive) → ghi nhận xem `M1` có đẩy lên `M2` để xác minh không (không được `AUTO_PHISH`).
- **M2:** Kỳ vọng `AUTO_BENIGN` (hoặc nếu `DEFER_SOC`, chuyên viên SOC bác bỏ ở `M4B` thành `REJECTED_FP`).
- **M3:** Không được gộp vào bất kỳ cụm Phishing Kit nào.
- **M4A/M4B:** Không đủ điều kiện gỡ bỏ (nếu bị gắn cờ nhầm → kiểm thử luồng `REJECTED_FP` tại `examples/rejected_case.json`).

## 10. Failure Cases
`False Positive` do từ khóa `payments`/`finflow` trong URL, `Benign Inclusion`, `Incorrect Approval State`.

## 11. Acceptance Test Cases
| Test ID | Precondition | Input | Action | Expected Result | Actual Result | Status | Evidence Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| `TC-MS07-01` | Fixture `/demo/ms07-merchant` đã dựng | HTML `MS07` | Kiểm tra 13 quy tắc an toàn (đặc biệt: không QR thanh toán) | Đạt 13/13 an toàn | `NOT_RUN` | `NOT_RUN` | `SAFETY_REQUIREMENTS.md` |
| `TC-MS07-02` | Nam chạy pipeline `M1 -> M2` | URL + HTML `MS07` | Chạy phân loại | Không bị gắn `AUTO_PHISH`; không xuất takedown packet | `NOT_RUN` | `NOT_RUN` | `TS05`, `TS06`, `TS15` |

## 12. Developer Handoff
- **Kiệt:** Dựng `/demo/ms07-merchant` theo bố cục cửa hàng bán lẻ, không đặt QR, không đặt form.
- **Nam:** Kiểm thử phân biệt nội dung thương mại hợp pháp vs phishing và luồng `REJECTED_FP`.

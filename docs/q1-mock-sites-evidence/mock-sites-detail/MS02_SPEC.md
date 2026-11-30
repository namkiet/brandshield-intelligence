# MS02_SPEC — Chương trình Xác minh Tài khoản Mô phỏng (Kit A)

## 1. General Information
- **Mock Site ID:** `MS02`
- **Tên trang tiếng Việt:** Nghiên cứu kịch bản xác minh tài khoản mô phỏng
- **Tên tiếng Anh:** Synthetic Account Verification Study
- **Scenario Group:** `SYNTHETIC_KIT_A` (`PHISH`)
- **Specification Version:** `1.0.0`
- **Primary Module:** `M2` (Adaptive Static-HTML Cascade) và `M3` (Same-Kit Clustering)
- **Secondary Modules:** `M1`, `M4A`, `M4B`
- **Test Objective:** Dùng URL trung tính hơn `MS01` để buộc luồng đi vào `M2` (phân tích HTML tĩnh) và kiểm thử `M3` gom cụm `MS02` cùng `MS01`, `MS03` (chung khung DOM `KIT_A`).

## 2. URL & Routing Specification
- **Suggested Demo Slug:** `/demo/ms02-verification-study`
- **Synthetic URL (Input cho M1):** `https://portal-update-center.example/account-check`
- **Domain Fixture ID:** `DOM_SYN_02` (`portal-update-center.example`)
- **Domain Family:** `SYN_GENERIC_PORTAL` (không chứa tên thương hiệu trong URL để kiểm thử `M2` + `M4A` đọc từ HTML)
- **Input cho M1:** `url = "https://portal-update-center.example/account-check"`, `domain = "portal-update-center.example"`
- **Fixture Reference:** `demo_host/demo/ms02-verification-study`

## 3. Ground Truth
- `ground_truth_label`: `PHISH`
- `ground_truth_kit_id`: `KIT_A`
- `ground_truth_brand_id`: `SYN_BRAND_FINFLOW`
- `mentioned_brand_id`: `SYN_BRAND_FINFLOW`
- `label_rationale`: URL không chứa tên thương hiệu nhưng nội dung HTML tĩnh tham chiếu thương hiệu hư cấu `FinFlow Pay` trên cùng cấu trúc DOM `KIT_A`.
- `is_synthetic`: `true`

## 4. Complete Copywriting Specification (FINAL COPY)
```text
[SAFETY BANNER - CỐ ĐỊNH ĐẦU TRANG]
[TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST - KHÔNG THU THẬP DỮ LIỆU] | NHÃN: DEMO / SIMULATION

[PAGE TITLE]
FinFlow Pay — Cổng Thông tin Kiểm tra Hồ sơ Mô phỏng (Trang Kiểm thử)

[MAIN HEADLINE]
Kịch bản Kiểm thử: Trang Kiểm tra Trạng thái Tài khoản FinFlow Pay

[SUBHEADLINE]
Mẫu giao diện tĩnh mô phỏng tình huống cập nhật hồ sơ phục vụ đánh giá phân loại HTML tĩnh (Không thu thập dữ liệu).

[MÔ TẢ CHÍNH]
Đây là trang mô phỏng kiểm thử nhằm đánh giá khả năng phân tích mã nguồn HTML tĩnh khi đường dẫn URL không chứa tên thương hiệu. Toàn bộ nội dung là văn bản trung tính, không yêu cầu người dùng cung cấp mật khẩu, mã OTP hay giấy tờ tùy thân. Các thành phần hiển thị chỉ nhằm minh họa bố cục cấu trúc dùng chung trong bộ kiểm thử.

[SECTION 1 — THÔNG TIN TRẠNG THÁI MÔ PHỎNG]
- Mã hồ sơ kiểm thử: FFW-SIM-2026-02
- Thương hiệu tham chiếu (hư cấu): FinFlow Pay
- Nội dung mô tả: Tài liệu hướng dẫn cấu trúc trang kiểm tra trạng thái tài khoản trực tuyến trong kịch bản kiểm thử phòng thủ.

[SECTION 2 — BẢNG MÔ PHỎNG XÁC NHẬN (ĐÃ KHÓA)]
- Trạng thái trường thông tin: [Khối hiển thị tĩnh — Đã vô hiệu hóa nhập liệu]
- Ghi chú an toàn: Không có biểu mẫu gửi dữ liệu hoặc kết nối lưu trữ ngoài.

[NHÃN NÚT MÔ PHỎNG (DISABLED)]
[Kiểm tra trạng thái mô phỏng (Đã vô hiệu hóa)]

[FOOTER & SIMULATION NOTICE]
FinFlow Pay (Thương hiệu hư cấu cho kiểm thử) | Đây là trang DEMO / SIMULATION phục vụ MoMo Tech Contest. Không thu thập dữ liệu, không kết nối máy chủ bên ngoài.
```

## 5. Visual & Brand Asset Specification
- **Synthetic Brand ID:** `SYN_BRAND_FINFLOW` (`FinFlow Pay`)
- **Asset Filename:** `assets/syn_finflow_mark.svg` (dùng chung tài sản SVG tổng hợp với `MS01`).
- **Tín hiệu cho M4A:** Văn bản `"FinFlow Pay"` trong `<title>`, `<meta name="description">` và body HTML (không có trong URL).

## 6. Page Structure Specification (Wireframe — Template `KIT_A`)
Giữ **chính xác cấu trúc thẻ DOM của `KIT_A`** giống `MS01` (`<header>`, `<nav>`, `<main>` với 3 `<section>` + 1 `<aside>`, `<footer>`) để `M3` (SimHash 64-bit) nhận diện đúng quan hệ cùng Kit.

## 7. Input & Form Representation
- **KHÔNG** có `<form>` submit, không có `<input>` nhập OTP/PIN/mật khẩu/CCCD.
- Chỉ hiển thị khối tĩnh `<section id="static-panel">` và nút `disabled`.

## 8. Static HTML & Fixture Contract
- Cung cấp HTML tĩnh hoàn chỉnh (`<= 80KB`), có `<title>` và `<meta name="description">`.
- Không nhúng `PHISH`, `KIT_A`, `MS02` vào HTML.

## 9. Module-Level Test Expectations
- **M1:** URL không có tên thương hiệu → nhiều khả năng định tuyến `ESCALATE_M2` (ghi nhận kết quả thực tế).
- **M2:** HTML sẵn sàng (`AVAILABLE`); kỳ vọng `AUTO_PHISH` hoặc `DEFER_SOC`; ghi nhận `conformal_bounds` nếu prototype xuất ra.
- **M3:** Phải cùng cụm (`SAME_KIT`) với `MS01` và `MS03`; tách biệt (`DIFFERENT_KIT`) với `MS04`, `MS05`.
- **M4A:** Kỳ vọng gán `SYN_BRAND_FINFLOW` từ `<title>` và HTML (dù URL không có `finflow`).
- **M4B:** `PLANNED` / `BLOCKED` cho thực thi; kiểm chứng mapping trường dữ liệu ở `D02`.

## 10. Failure Cases
`Incorrect Routing` (bỏ qua `M2` thành `AUTO_BENIGN`), `False Negative`, `False Split` khỏi `MS01`/`MS03`, `Incorrect Brand Attribution`.

## 11. Acceptance Test Cases
| Test ID | Precondition | Input | Action | Expected Result | Actual Result | Status | Evidence Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| `TC-MS02-01` | Fixture `/demo/ms02-verification-study` đã dựng | HTML `MS02` | Kiểm tra 13 quy tắc an toàn & khớp khung DOM `KIT_A` | Đạt 13/13 an toàn; cùng khung thẻ với `MS01` | `NOT_RUN` | `NOT_RUN` | `SAFETY_REQUIREMENTS.md` |
| `TC-MS02-02` | Nam chạy pipeline `M1 -> M2` | `synthetic_url` + HTML `MS02` | Chạy `M2` Static HTML | Trả về `m2_verdict`, `m2_risk_score`, `conformal_bounds` | `NOT_RUN` | `NOT_RUN` | `TS06` |
| `TC-MS02-03` | HTML `MS01`, `MS02` sẵn sàng | Cặp `(MS01, MS02)` | Chạy `M3` SimHash | Khoảng cách Hamming nhỏ / chung `kit_bucket` | `NOT_RUN` | `NOT_RUN` | `TS08` |

## 12. Developer Handoff
- **Kiệt:** Tái sử dụng **đúng cấu trúc thẻ DOM `KIT_A`** từ `MS01`, thay nội dung bằng `FINAL COPY` của `MS02` tại `/demo/ms02-verification-study`.
- **Nam:** Kiểm thử `M2` và so sánh SimHash cặp `(MS01, MS02)` trên `M3`.

# MS04_SPEC — Tình huống Tương đồng Tên miền Tổng hợp (Kit B)

## 1. General Information
- **Mock Site ID:** `MS04`
- **Tên trang tiếng Việt:** Nghiên cứu tình huống tương đồng tên miền tổng hợp
- **Tên tiếng Anh:** Synthetic Domain-Similarity / Typosquatting Study
- **Scenario Group:** `SYNTHETIC_KIT_B` (`PHISH`)
- **Specification Version:** `1.0.0`
- **Primary Module:** `M1` (Zero-Crawl URL Router) và `M3` (Different-Kit Separation vs Kit A & Same-Kit with MS05)
- **Secondary Modules:** `M2`, `M4A`, `M4B`
- **Test Objective:** Kiểm thử `M1` với biến thể ký tự tên miền hư cấu (`finfl0w` thay chữ `o` bằng số `0` + token `secure-login`) và kiểm thử `M3` tách biệt `KIT_B` khỏi `KIT_A` trong khi vẫn gom `MS04` cùng `MS05`.

## 2. URL & Routing Specification
- **Suggested Demo Slug:** `/demo/ms04-url-study`
- **Synthetic URL (Input cho M1):** `https://finfl0w-secure-login.example/auth-step`
- **Domain Fixture ID:** `DOM_SYN_04` (`finfl0w-secure-login.example`)
- **Domain Family:** `SYN_TYPOSQUAT_FINFLOW` (biến thể hư cấu của `finflow.example`, không liên quan thương hiệu thật)
- **Input cho M1:** `url = "https://finfl0w-secure-login.example/auth-step"`, `domain = "finfl0w-secure-login.example"`
- **Fixture Reference:** `demo_host/demo/ms04-url-study`

## 3. Ground Truth
- `ground_truth_label`: `PHISH`
- `ground_truth_kit_id`: `KIT_B`
- `ground_truth_brand_id`: `SYN_BRAND_FINFLOW`
- `mentioned_brand_id`: `SYN_BRAND_FINFLOW`
- `label_rationale`: Tên miền tổng hợp dùng kỹ thuật thay ký tự (`finfl0w`) kèm token nhạy cảm (`secure`, `login`, `auth`), sử dụng cấu trúc DOM `KIT_B` khác biệt hoàn toàn với `KIT_A`.
- `is_synthetic`: `true`

## 4. Complete Copywriting Specification (FINAL COPY)
```text
[SAFETY BANNER - CỐ ĐỊNH ĐẦU TRANG]
[TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST - KHÔNG THU THẬP DỮ LIỆU] | NHÃN: DEMO / SIMULATION

[PAGE TITLE]
Cổng Truy cập Mô phỏng — FinFlow Pay (Kịch bản Biến thể Tên miền)

[MAIN HEADLINE]
Kịch bản Kiểm thử: Phân tích Biến thể Tên miền Gần giống Thương hiệu

[SUBHEADLINE]
Mẫu kiểm thử sử dụng khung bố cục độc lập (Nhóm B) nhằm đánh giá khả năng phân tách hai bộ Phishing Kit khác nhau.

[MÔ TẢ CHÍNH]
Trang này được thiết kế để kiểm thử phát hiện biến thể tên miền tổng hợp (sử dụng ký tự số thay chữ cái trên tên miền thử nghiệm .example) và kiểm chứng bộ gom cụm SimHash phân biệt được hai cấu trúc giao diện khác nhau. Nội dung chỉ mô tả tình huống nghiên cứu, tuyệt đối không tạo biểu mẫu đăng nhập hay thu thập thông tin xác thực.

[CỘT TRÁI — BẢNG THÔNG SỐ KỊCH BẢN]
- Mã tham chiếu kiểm thử: SIM-B-2026-04
- Thương hiệu hư cấu được tham chiếu: FinFlow Pay
- Loại kịch bản: Kiểm thử biến thể chuỗi URL và tách cụm cấu trúc DOM.

[CỘT PHẢI — KHỐI HIỂN THỊ TĨNH (ĐÃ KHÓA)]
- Bảng minh họa cấu trúc cột đôi: [Không có trường nhập liệu]
- Nút mô phỏng: [Tiếp tục bước mô phỏng (Đã vô hiệu hóa)]

[FOOTER & SIMULATION NOTICE]
FinFlow Pay (Thương hiệu hư cấu cho kiểm thử) | Trang DEMO / SIMULATION phục vụ MoMo Tech Contest — Không thu thập dữ liệu.
```

## 5. Visual & Brand Asset Specification
- **Synthetic Brand ID:** `SYN_BRAND_FINFLOW` (`FinFlow Pay`).
- **Asset Filename:** `assets/syn_finflow_badge_alt.svg` (biến thể huy hiệu hình học tổng hợp khác màu nền).
- **Tín hiệu cho M4A:** Văn bản `"FinFlow Pay"` trong `<title>` và cột trái (lưu ý trong URL là biến thể `finfl0w`).

## 6. Page Structure Specification (Wireframe — Template `KIT_B`, KHÁC HẲN `KIT_A`)
```text
+-------------------------------------------------------------------+
| [SAFETY BANNER: TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST...]      |
+-------------------------------------------------------------------+
| <div class="kitb-shell">                                          |
|   <div class="kitb-topbar"> [Badge: DEMO] | Headline              |
|   <div class="kitb-grid-2col">                                    |
|     <div class="col-left">                                        |
|       <table> Bảng thông số kịch bản (<table><tr><th><td>)        |
|       <dl> Danh sách mô tả (<dl><dt><dd>)                         |
|     </div>                                                        |
|     <div class="col-right">                                       |
|       <ul> Khối trạng thái tĩnh (<ul><li>)                        |
|       <button disabled> Tiếp tục bước mô phỏng                    |
|     </div>                                                        |
|   </div>                                                          |
|   <div class="kitb-bottom"> Footer & Simulation Notice            |
| </div>                                                            |
+-------------------------------------------------------------------+
```
> **Lưu ý cho Kiệt:** Sử dụng hệ thẻ `<div>`, `<table>`, `<dl>`, `<ul>` hoàn toàn khác với hệ thẻ `<header>`, `<nav>`, `<main>`, `<section>`, `<aside>`, `<footer>` của `KIT_A` để đảm bảo SimHash 64-bit phân tách rõ ràng giữa `KIT_A` và `KIT_B`.

## 7. Input & Form Representation
Không có `<form>` submit hoặc `<input>` nhập liệu; nút ở trạng thái `disabled`.

## 8. Static HTML & Fixture Contract
HTML tĩnh theo khung `KIT_B` (dùng chung chính xác khung thẻ với `MS05`), không nhúng nhãn `PHISH`/`KIT_B` vào nội dung/thuộc tính HTML.

## 9. Module-Level Test Expectations
- **M1:** Input `https://finfl0w-secure-login.example/auth-step` (chứa ký tự số trong tên miền + token `secure`, `login`, `auth`). Ghi nhận `url_risk_score` và `routing_decision`.
- **M2:** Ghi nhận phân loại HTML tĩnh nếu chuyển sang `M2`.
- **M3:** Phải **tách biệt (`DIFFERENT_KIT`)** khỏi `MS01`, `MS02`, `MS03` và **cùng cụm (`SAME_KIT`)** với `MS05`.
- **M4A:** Kỳ vọng nhận diện `SYN_BRAND_FINFLOW` từ `<title>` và nội dung HTML.
- **M4B:** `PLANNED` / `BLOCKED` cho thực thi; kiểm chứng mapping ở `D02`.

## 10. Failure Cases
`False Merge` (gộp nhầm `KIT_B` vào `KIT_A`), `False Split` (tách khỏi `MS05`), `False Negative`.

## 11. Acceptance Test Cases
| Test ID | Precondition | Input | Action | Expected Result | Actual Result | Status | Evidence Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| `TC-MS04-01` | Fixture `/demo/ms04-url-study` đã dựng | HTML `MS04` | Kiểm tra an toàn & khác biệt khung thẻ so với `MS01` | Đạt 13/13 an toàn; hệ thẻ DOM khác `KIT_A` | `NOT_RUN` | `NOT_RUN` | `SAFETY_REQUIREMENTS.md` |
| `TC-MS04-02` | HTML `MS01` (`KIT_A`) & `MS04` (`KIT_B`) sẵn sàng | Cặp `(MS01, MS04)` | Chạy `M3` SimHash | Hai mẫu rơi vào 2 `kit_bucket` khác nhau | `NOT_RUN` | `NOT_RUN` | `TS09` |

## 12. Developer Handoff
- **Kiệt:** Dựng `/demo/ms04-url-study` theo đúng Wireframe `KIT_B` (dùng `<div>/<table>/<dl>/<ul>`, khác hẳn `KIT_A`).
- **Nam:** Kiểm thử `M1` trên URL `finfl0w-secure-login.example` và `M3` tách cụm `KIT_A` vs `KIT_B`.

# MS05_SPEC — Tình huống Thiếu Tín hiệu Thương hiệu Dạng Văn bản (Kit B)

## 1. General Information
- **Mock Site ID:** `MS05`
- **Tên trang tiếng Việt:** Nghiên cứu tình huống thiếu tín hiệu thương hiệu dạng văn bản
- **Tên tiếng Anh:** Synthetic Missing-Text Brand Signal Study
- **Scenario Group:** `SYNTHETIC_KIT_B` (`PHISH`)
- **Specification Version:** `1.0.0`
- **Primary Module:** `M4A` (Zero-Shot Brand Attribution Limitation) và `M2` (Selective Deferral / Missing-Data Handling)
- **Secondary Modules:** `M1`, `M3` (Same-Kit B với `MS04`), `M4B`
- **Test Objective:** Kiểm thử trung thực giới hạn của `M4A` (chỉ đọc văn bản, không dùng Computer Vision/OCR) khi trang không có tên thương hiệu trong URL, `<title>`, `<meta>` và body — chỉ có biểu tượng hình học tổng hợp (`NOT_OBSERVABLE` với `M4A`). Đồng thời kiểm thử `M3` gom cụm `MS05` cùng `MS04` (`KIT_B`) và kiểm thử trạng thái `DEFER_SOC` / `UNKNOWN` brand cần chuyên viên SOC rà soát.

## 2. URL & Routing Specification
- **Suggested Demo Slug:** `/demo/ms05-attribution-study`
- **Synthetic URL (Input cho M1):** `https://portal-node-8472.example/step-one`
- **Domain Fixture ID:** `DOM_SYN_05` (`portal-node-8472.example`)
- **Domain Family:** `SYN_OPAQUE_HOST` (hoàn toàn không chứa tên thương hiệu trong URL)
- **Input cho M1:** `url = "https://portal-node-8472.example/step-one"`, `domain = "portal-node-8472.example"`
- **Fixture Reference:** `demo_host/demo/ms05-attribution-study`

## 3. Ground Truth
- `ground_truth_label`: `PHISH`
- `ground_truth_kit_id`: `KIT_B`
- `ground_truth_brand_id`: `SYN_BRAND_FINFLOW`
- `mentioned_brand_id`: `NONE` *(cố tình bỏ tên thương hiệu khỏi văn bản để kiểm thử giới hạn `M4A`)*
- `label_rationale`: Mẫu tổng hợp dùng chung khung DOM `KIT_B` với `MS04` nhưng không có bất kỳ từ khóa văn bản nào của thương hiệu mục tiêu; dùng để kiểm thử xử lý thiếu dữ liệu (`UNKNOWN` / `DEFER_SOC`).
- `is_synthetic`: `true`

## 4. Complete Copywriting Specification (FINAL COPY)
> **Lưu ý quan trọng:** Toàn bộ văn bản dưới đây **cố tình không chứa chuỗi `"FinFlow"`** (kể cả trong `<title>`, `<meta>` và `alt` của ảnh) để kiểm thử trung thực tình huống thiếu tín hiệu thương hiệu văn bản cho `M4A`.

```text
[SAFETY BANNER - CỐ ĐỊNH ĐẦU TRANG]
[TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST - KHÔNG THU THẬP DỮ LIỆU] | NHÃN: DEMO / SIMULATION

[PAGE TITLE]
Cổng Trạng thái Trực tuyến — Phiên Mô phỏng 8472 (Trang Kiểm thử)

[MAIN HEADLINE]
Kịch bản Kiểm thử: Trang Trực tuyến Không Chứa Tên Thương hiệu Văn bản

[SUBHEADLINE]
Mẫu kiểm thử tình huống thiếu tín hiệu chữ nhằm đánh giá cơ chế báo thiếu dữ liệu và chuyển chuyên viên SOC rà soát.

[MÔ TẢ CHÍNH]
Trang mô phỏng này cố tình không nhắc tới tên bất kỳ thương hiệu nào trong tiêu đề, đường dẫn hay nội dung văn bản. Mục tiêu là kiểm chứng cách hệ thống xử lý khi bộ nhận diện bằng từ điển không đủ bằng chứng để kết luận, tránh gán nhầm thương hiệu một cách võ đoán. Trang chỉ hiển thị thông tin tĩnh và hoàn toàn không thu thập dữ liệu người dùng.

[CỘT TRÁI — BẢNG THÔNG SỐ KỊCH BẢN]
- Mã tham chiếu kiểm thử: SIM-B-2026-05
- Tín hiệu văn bản thương hiệu: Không xuất hiện trong HTML tĩnh
- Loại kịch bản: Kiểm thử giới hạn nhận diện và gom cụm chung khung DOM với phiên bản đối chứng.

[CỘT PHẢI — KHỐI HIỂN THỊ TĨNH (ĐÃ KHÓA)]
- Bảng minh họa cấu trúc cột đôi: [Không có trường nhập liệu]
- Nút mô phỏng: [Xác nhận bước mô phỏng (Đã vô hiệu hóa)]

[FOOTER & SIMULATION NOTICE]
Hệ thống Mô phỏng Kiểm thử | Trang DEMO / SIMULATION phục vụ MoMo Tech Contest — Không thu thập dữ liệu.
```

## 5. Visual & Brand Asset Specification
- **Synthetic Brand ID:** `SYN_BRAND_FINFLOW` (nhưng **không** viết tên ra text!).
- **Asset Filename:** `assets/syn_finflow_icon_notext.svg` (biểu tượng hình học tổng hợp không chữ, `alt="Biểu tượng minh họa mô phỏng"`).
- **Trạng thái quan sát với `M4A`:** **`NOT_OBSERVABLE`** — Sentinel v1.4 không dùng Computer Vision hay OCR nên không yêu cầu `M4A` đọc được SVG này.

## 6. Page Structure Specification (Wireframe — Template `KIT_B`)
Dùng **chính xác cùng khung thẻ DOM `KIT_B`** như `MS04` (`<div>/<table>/<dl>/<ul>`) để kiểm thử `M3` gom cụm `(MS04, MS05)` thành `SAME_KIT`.

## 7. Input & Form Representation
Không có `<form>` submit hoặc `<input>` nhập liệu; nút ở trạng thái `disabled`.

## 8. Static HTML & Fixture Contract
HTML tĩnh chuẩn `KIT_B`, **tuyệt đối không có chuỗi `"finflow"`** trong `<title>`, `<meta>`, `alt`, hay body; không rò rỉ nhãn `PHISH`/`KIT_B`.

## 9. Module-Level Test Expectations
- **M1:** URL mơ hồ (`portal-node-8472.example`) → ghi nhận `routing_decision` (kỳ vọng chuyển `ESCALATE_M2`).
- **M2:** Ghi nhận phân loại và `DEFER_SOC` nếu rơi vào vùng bất định.
- **M3:** Phải **cùng cụm (`SAME_KIT`)** với `MS04` (`KIT_B`) và tách biệt (`DIFFERENT_KIT`) với `MS01–MS03` (`KIT_A`).
- **M4A:** Kỳ vọng trả về `target_brand = "UNKNOWN"`, `attribution_status = "UNATTRIBUTED"` (khi chạy độc lập) — ghi nhận trung thực giới hạn kiến trúc thay vì ép đoán sai thương hiệu.
- **M4B:** Làm mẫu kiểm thử **Incomplete Evidence / `DEFER_SOC`** (`examples/incomplete_evidence.json`).

## 10. Failure Cases
`Incorrect Brand Attribution` (đoán bừa thương hiệu khi không có bằng chứng văn bản), `False Split` khỏi `MS04`, `False Merge` với `KIT_A`, `Auto-Approval` khi thiếu chứng cứ.

## 11. Acceptance Test Cases
| Test ID | Precondition | Input | Action | Expected Result | Actual Result | Status | Evidence Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| `TC-MS05-01` | Fixture `/demo/ms05-attribution-study` đã dựng | HTML `MS05` | Kiểm tra không chứa từ `"finflow"` và đạt 13 quy tắc an toàn | 0 lần xuất hiện `"finflow"`; đạt 13/13 an toàn | `NOT_RUN` | `NOT_RUN` | `SAFETY_REQUIREMENTS.md` |
| `TC-MS05-02` | Nam chạy `M4A` độc lập | URL + HTML `MS05` | Chạy Zero-Shot Brand Dict | Trả `UNKNOWN` / `UNATTRIBUTED` (không gán bừa) | `NOT_RUN` | `NOT_RUN` | `TS11`, `TS13` |
| `TC-MS05-03` | HTML `MS04` & `MS05` sẵn sàng | Cặp `(MS04, MS05)` | Chạy `M3` SimHash | Chung cụm `KIT_B` (`SAME_KIT`) | `NOT_RUN` | `NOT_RUN` | `TS08` |

## 12. Developer Handoff
- **Kiệt:** Dựng `/demo/ms05-attribution-study` bằng khung DOM `KIT_B` (giống hệt cấu trúc thẻ `MS04`), nhúng `syn_finflow_icon_notext.svg` với `alt` trung tính không chứa tên thương hiệu.
- **Nam:** Kiểm thử `M4A` trả `UNKNOWN` (limitation check) và `M3` gom đúng cặp `(MS04, MS05)`.

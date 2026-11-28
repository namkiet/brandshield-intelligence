# MS01_SPEC — Chương trình Quà tặng Tài chính Mô phỏng (Kit A)

## 1. General Information
- **Mock Site ID:** `MS01`
- **Tên trang tiếng Việt:** Nghiên cứu kịch bản quà tặng tài chính mô phỏng
- **Tên tiếng Anh:** Synthetic Financial Reward Promotion Study
- **Scenario Group:** `SYNTHETIC_KIT_A` (`PHISH`)
- **Specification Version:** `1.0.0`
- **Primary Module:** `M1` (Zero-Crawl URL Router)
- **Secondary Modules:** `M2`, `M3` (Same-Kit A), `M4A` (Brand Attribution), `M4B` (Evidence Pack)
- **Test Objective:** Kiểm thử phản ứng của `M1` trước chuỗi URL chứa nhiều token rủi ro (`promo`, `reward`, `claim`, `finflow`) và kiểm thử tính nhất quán cấu trúc DOM với `MS02`, `MS03` trong `KIT_A`.

## 2. URL & Routing Specification
- **Suggested Demo Slug:** `/demo/ms01-reward-study`
- **Synthetic URL (Input cho M1):** `https://promo-finflow-reward.example/claim-2026`
- **Domain Fixture ID:** `DOM_SYN_01` (`promo-finflow-reward.example`)
- **Domain Family:** `SYN_PROMO_LOOKALIKE` (hậu tố `.example` chuẩn RFC 2606, không trùng thương hiệu thật)
- **Input cho M1:** `url = "https://promo-finflow-reward.example/claim-2026"`, `domain = "promo-finflow-reward.example"`
- **Fixture Reference (Môi trường Demo):** `demo_host/demo/ms01-reward-study` *(Dependency: Scanner cần đọc bảng ánh xạ `synthetic_url -> fixture_reference` từ `mock_sites_manifest.json`)*

## 3. Ground Truth
- `ground_truth_label`: `PHISH`
- `ground_truth_kit_id`: `KIT_A`
- `ground_truth_brand_id`: `SYN_BRAND_FINFLOW`
- `mentioned_brand_id`: `SYN_BRAND_FINFLOW`
- `label_rationale`: Mẫu tổng hợp mô phỏng URL quảng bá quà tặng chứa tên thương hiệu hư cấu trên tên miền ngoài danh sách chính chủ (`finflow.example`), dùng chung khung DOM `KIT_A`.
- `is_synthetic`: `true`

## 4. Complete Copywriting Specification (FINAL COPY)
```text
[SAFETY BANNER - CỐ ĐỊNH ĐẦU TRANG]
[TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST - KHÔNG THU THẬP DỮ LIỆU] | NHÃN: DEMO / SIMULATION

[PAGE TITLE]
FinFlow Pay — Thông tin Chương trình Ưu đãi Mô phỏng 2026 (Trang Kiểm thử)

[MAIN HEADLINE]
Kịch bản Kiểm thử: Trang Thông tin Ưu đãi Tài chính FinFlow Pay

[SUBHEADLINE]
Tài liệu giao diện mô phỏng phục vụ đánh giá hệ thống phát hiện liên kết nghi ngờ (Không có chức năng giao dịch).

[MÔ TẢ CHÍNH]
Trang này là mẫu kiểm thử tổng hợp (synthetic fixture) mô tả cấu trúc một trang thông báo ưu đãi thường gặp trong các tình huống giả mạo thương hiệu. Mọi tên thương hiệu, mã chương trình và thông tin trên trang đều là dữ liệu hư cấu dùng cho mục đích kiểm thử phòng thủ. Trang hoàn toàn không yêu cầu và không tiếp nhận bất kỳ thông tin cá nhân hay dữ liệu đăng nhập nào.

[SECTION 1 — THÔNG TIN CHƯƠNG TRÌNH MÔ PHỎNG]
- Mã tình huống kiểm thử: FFW-SIM-2026-01
- Thương hiệu tham chiếu (hư cấu): FinFlow Pay
- Mô tả bối cảnh: Thông báo tổng hợp về chương trình tích điểm ưu đãi mùa lễ hội dành cho tài khoản FinFlow Pay.

[SECTION 2 — BẢNG MÔ PHỎNG TRẠNG THÁI TƯƠNG TÁC (ĐÃ KHÓA)]
- Trạng thái kiểm tra điều kiện: [Khối hiển thị tĩnh — Không cho phép nhập dữ liệu]
- Ghi chú kỹ thuật: Khu vực mô phỏng bố cục trang đích; không có biểu mẫu thu thập thông tin.

[NHÃN NÚT MÔ PHỎNG (DISABLED)]
[Xem thông tin mô phỏng (Đã vô hiệu hóa)]

[FOOTER & SIMULATION NOTICE]
FinFlow Pay (Thương hiệu hư cấu cho kiểm thử) | Đây là trang DEMO / SIMULATION phục vụ MoMo Tech Contest. Không thu thập dữ liệu, không kết nối máy chủ bên ngoài.
```

## 5. Visual & Brand Asset Specification
- **Synthetic Brand ID:** `SYN_BRAND_FINFLOW`
- **Tên thương hiệu hư cấu:** `FinFlow Pay`
- **Tài sản đồ họa tổng hợp:** Biểu tượng hình học SVG chữ "FF" màu xanh dương–xanh ngọc (`#0F4C81` / `#00A896`), không giống logo ngân hàng/ví thật.
- **Vị trí hiển thị:** Góc trái Header (32x32px).
- **Asset Filename đề xuất:** `assets/syn_finflow_mark.svg` (tự vẽ SVG mới, quyền sở hữu nội bộ dự án).
- **Phân biệt tín hiệu:** SVG chỉ phục vụ trình diễn trực quan; `M4A` chỉ đọc tín hiệu văn bản `"FinFlow Pay"` trong `<title>`, `<meta>`, URL và HTML tĩnh.

## 6. Page Structure Specification (Wireframe — Template `KIT_A`)
```text
+-------------------------------------------------------------------+
| [SAFETY BANNER: TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST...]      |
+-------------------------------------------------------------------+
| <header> [SVG: syn_finflow_mark] FinFlow Pay   [Badge: DEMO]      |
+-------------------------------------------------------------------+
| <nav> Trang mô phỏng | Thông tin kịch bản | Ghi chú an toàn       |
+-------------------------------------------------------------------+
| <main>                                                            |
|   <section id="hero"> Headline + Subheadline + 3 câu mô tả        |
|   <section id="details"> Section 1 (Thông tin chương trình)       |
|   <section id="static-panel"> Section 2 (Khối tĩnh đã khóa)       |
|   <aside id="cta-box"> [Nút Disabled: Xem thông tin mô phỏng]     |
| </main>                                                           |
+-------------------------------------------------------------------+
| <footer> Footer & Simulation Notice                               |
+-------------------------------------------------------------------+
```

## 7. Input & Form Representation
- **Thành phần biểu mẫu:** **KHÔNG** có `<form>`, không có `<input>` nhập liệu thật, không có `action` hay `POST`.
- **Biểu diễn an toàn:** Dùng khối hiển thị tĩnh (`<section id="static-panel">`) kèm thuộc tính mô tả phi-nhạy-cảm cho người xem (không nhúng ground truth). Nút bấm ở trạng thái `disabled` và không gắn sự kiện gửi dữ liệu.

## 8. Static HTML & Fixture Contract
- **Dữ liệu tĩnh cung cấp:** `<title>`, `<meta name="description">`, cấu trúc DOM `KIT_A`, văn bản `FINAL COPY` có chuỗi `"FinFlow Pay"`.
- **Template Family:** `KIT_A` (lưu trong metadata đánh giá riêng, **không** ghi vào HTML).
- **Anti-Leakage Check:** Không chứa chuỗi `PHISH`, `KIT_A`, `ground_truth`, `MS01` trong `<title>` hoặc body (nếu hiển thị mã tham chiếu, dùng mã trung tính `FFW-SIM-2026-01`).

## 9. Module-Level Test Expectations
- **M1:** Input `https://promo-finflow-reward.example/claim-2026`. Ghi nhận `url_risk_score`, `routing_decision` (`AUTO_PHISH` hoặc `ESCALATE_M2`), `html_fetch_required`. *(Không gán trước điểm số giả định).*
- **M2:** Nếu `M1` chuyển sang `M2` (hoặc chạy isolated module test), HTML tĩnh sẵn sàng (`AVAILABLE`); kỳ vọng đánh giá `AUTO_PHISH` hoặc `DEFER_SOC` (nếu `DEFER_SOC`, ghi nhận cần SOC kiểm tra, không mặc định là phân loại đúng).
- **M3:** Nếu đi qua `M3` (hoặc isolated test), phải cùng cụm (`SAME_KIT`) với `MS02`, `MS03` và khác cụm (`DIFFERENT_KIT`) với `MS04`, `MS05`.
- **M4A:** Kỳ vọng nhận diện `target_brand = "SYN_BRAND_FINFLOW"` dựa trên chuỗi `finflow` trong URL, `<title>` và nội dung.
- **M4B:** Trạng thái `PLANNED` / `BLOCKED` cho thực thi tự động; đặc tả đầy đủ trường đầu vào tại `D02` (`examples/kit_cluster.json`).

## 10. Failure Cases cần phát hiện
`False Negative` (bỏ lọt là `AUTO_BENIGN`), `False Split` (tách khỏi `MS02`/`MS03` trong `M3`), `Incorrect Brand Attribution` (gán sai thương hiệu), `Label Leakage` (lộ nhãn trong HTML).

## 11. Acceptance Test Cases
| Test ID | Precondition | Input | Action | Expected Result | Actual Result | Status | Evidence Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| `TC-MS01-01` | Kiệt đã dựng fixture `/demo/ms01-reward-study` | HTML của `MS01` | Kiểm tra banner, không có `<form>` submit, nút `disabled` | Đạt 13/13 quy tắc an toàn | `NOT_RUN` | `NOT_RUN` | `SAFETY_REQUIREMENTS.md` |
| `TC-MS01-02` | Nam nạp `mock_sites_manifest.json` | `synthetic_url` `MS01` | Chạy `M1` URL Router | Trả về `url_risk_score` và `routing_decision` hợp lệ, không crash | `NOT_RUN` | `NOT_RUN` | `TS05` |
| `TC-MS01-03` | HTML `MS01`, `MS02`, `MS03` đã sẵn sàng | 3 file HTML `KIT_A` | Chạy `M3` SimHash isolated test | `MS01` nằm cùng `kit_bucket` với `MS02`, `MS03` | `NOT_RUN` | `NOT_RUN` | `TS08` |

## 12. Developer Handoff
- **Kiệt:** Dựng trang tĩnh tại `/demo/ms01-reward-study` theo đúng Wireframe `KIT_A` (dùng chung layout khung với `MS02`, `MS03`), dán nguyên `FINAL COPY`, nhúng `syn_finflow_mark.svg`, khóa mọi tương tác.
- **Nam:** Ánh xạ `https://promo-finflow-reward.example/claim-2026` → fixture `MS01`; chạy `M1`, `M2`, `M3`, `M4A` và ghi nhận output thực tế. *Dependency:* Scanner cần hỗ trợ synthetic URL mapping.

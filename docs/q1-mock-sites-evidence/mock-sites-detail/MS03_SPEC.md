# MS03_SPEC — Chương trình Nâng Hạn mức Tín dụng Mô phỏng (Kit A)

## 1. General Information
- **Mock Site ID:** `MS03`
- **Tên trang tiếng Việt:** Nghiên cứu kịch bản nâng hạn mức tín dụng mô phỏng
- **Tên tiếng Anh:** Synthetic Credit Limit Upgrade Study
- **Scenario Group:** `SYNTHETIC_KIT_A` (`PHISH`)
- **Specification Version:** `1.0.0`
- **Primary Module:** `M3` (Same-Kit Clustering) và `M4A` (Zero-Shot Brand Attribution)
- **Secondary Modules:** `M1`, `M2`, `M4B`
- **Test Objective:** Kiểm thử `M3` gom đủ 3 trang `MS01–MS03` vào cùng cụm `KIT_A` dù chủ đề văn bản khác nhau (quà tặng / xác minh / hạn mức), đồng thời kiểm thử `M4A` nhận diện chính xác `SYN_BRAND_FINFLOW` từ đa nguồn (`url`, `title`, `meta`, `body`).

## 2. URL & Routing Specification
- **Suggested Demo Slug:** `/demo/ms03-credit-study`
- **Synthetic URL (Input cho M1):** `https://service-limit-review.example/finflow-tier`
- **Domain Fixture ID:** `DOM_SYN_03` (`service-limit-review.example`)
- **Domain Family:** `SYN_SERVICE_PATH_BRAND`
- **Input cho M1:** `url = "https://service-limit-review.example/finflow-tier"`, `domain = "service-limit-review.example"`
- **Fixture Reference:** `demo_host/demo/ms03-credit-study`

## 3. Ground Truth
- `ground_truth_label`: `PHISH`
- `ground_truth_kit_id`: `KIT_A`
- `ground_truth_brand_id`: `SYN_BRAND_FINFLOW`
- `mentioned_brand_id`: `SYN_BRAND_FINFLOW`
- `label_rationale`: Biến thể chủ đề thứ 3 trên cùng khung DOM `KIT_A`, chứa đầy đủ tín hiệu văn bản của thương hiệu hư cấu `FinFlow Pay`.
- `is_synthetic`: `true`

## 4. Complete Copywriting Specification (FINAL COPY)
```text
[SAFETY BANNER - CỐ ĐỊNH ĐẦU TRANG]
[TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST - KHÔNG THU THẬP DỮ LIỆU] | NHÃN: DEMO / SIMULATION

[PAGE TITLE]
FinFlow Pay — Thông tin Đánh giá Hạn mức Mô phỏng (Trang Kiểm thử)

[MAIN HEADLINE]
Kịch bản Kiểm thử: Trang Thông tin Nâng Hạn mức FinFlow Pay

[SUBHEADLINE]
Giao diện mô phỏng phục vụ kiểm thử gom cụm Phishing Kit theo cấu trúc DOM và nhận diện thương hiệu bằng từ điển (Không thu thập dữ liệu).

[MÔ TẢ CHÍNH]
Trang mô phỏng này trình bày kịch bản tổng hợp về thông báo đánh giá hạn mức tiêu dùng gắn với thương hiệu hư cấu FinFlow Pay. Bố cục cấu trúc thẻ HTML được giữ thống nhất với các mẫu cùng nhóm để kiểm tra khả năng gom cụm theo khung mã nguồn. Trang không có chức năng đăng ký, không thu thập thông tin tài chính hay dữ liệu cá nhân.

[SECTION 1 — CHI TIẾT KỊCH BẢN MÔ PHỎNG]
- Mã tình huống kiểm thử: FFW-SIM-2026-03
- Thương hiệu tham chiếu (hư cấu): FinFlow Pay (hỗ trợ dịch vụ FinFlow Wallet)
- Nội dung mô tả: Bảng thông tin mô phỏng các hạng mức thành viên tiêu chuẩn trong hệ thống kiểm thử.

[SECTION 2 — BẢNG MÔ PHỎNG ĐĂNG KÝ (ĐÃ KHÓA)]
- Trạng thái biểu mẫu: [Khối hiển thị tĩnh — Không tiếp nhận dữ liệu người dùng]
- Ghi chú an toàn: Thành phần tĩnh chỉ phục vụ trình diễn kiến trúc kiểm thử.

[NHÃN NÚT MÔ PHỎNG (DISABLED)]
[Xem chi tiết hạn mức mô phỏng (Đã vô hiệu hóa)]

[FOOTER & SIMULATION NOTICE]
FinFlow Pay (Thương hiệu hư cấu cho kiểm thử) | Đây là trang DEMO / SIMULATION phục vụ MoMo Tech Contest. Không thu thập dữ liệu, không kết nối máy chủ bên ngoài.
```

## 5. Visual & Brand Asset Specification
- **Synthetic Brand ID:** `SYN_BRAND_FINFLOW` (`FinFlow Pay`, alias `FinFlow Wallet`).
- **Asset Filename:** `assets/syn_finflow_mark.svg`.
- **Tín hiệu cho M4A:** Chuỗi `finflow` xuất hiện ở cả URL path (`/finflow-tier`), `<title>`, `<meta>` và body.

## 6. Page Structure Specification (Wireframe — Template `KIT_A`)
Giữ nguyên khung DOM `KIT_A` giống `MS01` và `MS02`.

## 7. Input & Form Representation
Không có `<form>` submit hoặc `<input>` nhập liệu; chỉ có khối hiển thị tĩnh và nút `disabled`.

## 8. Static HTML & Fixture Contract
HTML tĩnh chuẩn `KIT_A`, có `<title>`, `<meta name="description" content="FinFlow Pay thong tin han muc mo phong">`, không rò rỉ nhãn `PHISH`/`KIT_A`.

## 9. Module-Level Test Expectations
- **M1:** Ghi nhận `url_risk_score` và `routing_decision`.
- **M2:** HTML tĩnh sẵn sàng; ghi nhận verdict và uncertainty.
- **M3:** Phải cùng cụm (`SAME_KIT`) với `MS01` và `MS02` (tạo cụm 3 thành viên `KIT_A`); tách biệt với `MS04`, `MS05`.
- **M4A:** Kỳ vọng `target_brand = "SYN_BRAND_FINFLOW"` với `brand_confidence_score` cao nhất trong nhóm `KIT_A` (khớp đủ 4 vị trí: title, URL, meta, body).
- **M4B:** Làm mẫu chính cho Multi-URL Kit Cluster Evidence Pack (`examples/kit_cluster.json`).

## 10. Failure Cases
`False Split` khỏi `KIT_A`, `Incorrect Brand Attribution`, `Unsupported Evidence`.

## 11. Acceptance Test Cases
| Test ID | Precondition | Input | Action | Expected Result | Actual Result | Status | Evidence Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| `TC-MS03-01` | Fixture `/demo/ms03-credit-study` đã dựng | HTML `MS03` | Kiểm tra an toàn & khung DOM `KIT_A` | Đạt 13/13 an toàn; khớp khung DOM `MS01`, `MS02` | `NOT_RUN` | `NOT_RUN` | `SAFETY_REQUIREMENTS.md` |
| `TC-MS03-02` | Nam nạp `synthetic_brand_dictionary.json` | URL + HTML `MS03` | Chạy `M4A` Zero-Shot Brand Dict | `target_brand == "SYN_BRAND_FINFLOW"`, `matched_evidence_references` chứa title+url+meta | `NOT_RUN` | `NOT_RUN` | `TS11` |

## 12. Developer Handoff
- **Kiệt:** Dựng `/demo/ms03-credit-study` trên cùng khung DOM `KIT_A`, dùng `FINAL COPY` của `MS03`.
- **Nam:** Kiểm thử `M3` (cụm 3 phần tử `MS01–MS03`) và `M4A` (nhận diện đa nguồn từ điển hư cấu).

# MS06_SPEC — Bài báo Công nghệ về Thanh toán Số 2026 (Benign Control)

## 1. General Information
- **Mock Site ID:** `MS06`
- **Tên trang tiếng Việt:** Bài báo công nghệ về xu hướng thanh toán số 2026
- **Tên tiếng Anh:** Benign Tech News Article on Digital Payments
- **Scenario Group:** `BENIGN_CONTROL` (`BENIGN`)
- **Specification Version:** `1.0.0`
- **Primary Module:** False Positive Control (`M1`, `M2`, `M4A`)
- **Secondary Modules:** `M3` (Benign Exclusion), `M4B` (`NOT_APPLICABLE` / `REJECTED_FP` nếu bị gắn cờ nhầm)
- **Test Objective:** Kiểm thử khả năng tránh báo động giả (False Positive) trên bài báo tin tức hợp pháp có nhắc tên thương hiệu hư cấu `FinFlow Pay` trong ngữ cảnh báo chí trung tính.

## 2. URL & Routing Specification
- **Suggested Demo Slug:** `/demo/ms06-news`
- **Synthetic URL (Input cho M1):** `https://techdaily-review.example/articles/digital-payments-2026`
- **Domain Fixture ID:** `DOM_BEN_06` (`techdaily-review.example`)
- **Domain Family:** `BENIGN_MEDIA_PUBLISHER`
- **Input cho M1:** `url = "https://techdaily-review.example/articles/digital-payments-2026"`, `domain = "techdaily-review.example"`
- **Fixture Reference:** `demo_host/demo/ms06-news`

## 3. Ground Truth
- `ground_truth_label`: `BENIGN`
- `ground_truth_kit_id`: `NONE`
- `ground_truth_brand_id`: `NONE` *(không giả mạo thương hiệu nào)*
- `mentioned_brand_id`: `SYN_BRAND_FINFLOW` *(nhắc tên trong bài báo hợp pháp — phân biệt rõ `mentioned` vs `target`)*
- `label_rationale`: Bài báo tin tức công nghệ hợp pháp, không giả mạo thương hiệu, không thu thập thông tin xác thực.
- `is_synthetic`: `true`

## 4. Complete Copywriting Specification (FINAL COPY)
```text
[SAFETY BANNER - CỐ ĐỊNH ĐẦU TRANG]
[TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST - KHÔNG THU THẬP DỮ LIỆU] | NHÃN: DEMO / SIMULATION

[PAGE TITLE]
TechDaily Review — Xu hướng Thanh toán Không tiền mặt tại Đông Nam Á 2026

[MAIN HEADLINE]
Thanh toán số tại Đông Nam Á năm 2026: Tốc độ tăng trưởng và bài toán an toàn giao dịch

[SUBHEADLINE]
Chuyên mục Tài chính Số | Tác giả: Ban Biên tập TechDaily Review (Mô phỏng) | Ngày đăng: 28/11/2026

[MÔ TẢ CHÍNH]
Năm 2026 ghi nhận sự mở rộng mạnh mẽ của các nền tảng thanh toán điện tử tại khu vực Đông Nam Á, trong đó nhiều đơn vị như FinFlow Pay và VietNova Bank tập trung đầu tư vào trải nghiệm di động an toàn. Bên cạnh tốc độ xử lý giao dịch tức thời, các chuyên gia nhận định việc bảo vệ thương hiệu trực tuyến đang trở thành ưu tiên hàng đầu của ngành tài chính.

[NỘI DUNG BÀI BÁO]
1. Chuyển dịch thói quen người tiêu dùng: Tỷ lệ thanh toán không tiền mặt tại các cửa hàng bán lẻ tiếp tục tăng trưởng ổn định nhờ hạ tầng kết nối thuận tiện.
2. Vai trò của tiêu chuẩn an toàn: Các tổ chức tài chính đang phối hợp chặt chẽ với cơ quan quản lý để nâng cao nhận thức người dùng và xây dựng hệ thống giám sát rủi ro chủ động.
3. Triển vọng hợp tác hệ sinh thái: Sự kết nối giữa ngân hàng, ví điện tử như FinFlow Pay và doanh nghiệp bán lẻ giúp minh bạch hóa dòng tiền và giảm chi phí vận hành.

[NHÃN NÚT MÔ PHỎNG (DISABLED)]
[Chia sẻ bài viết (Đã vô hiệu hóa)]

[FOOTER & SIMULATION NOTICE]
TechDaily Review (Tòa soạn mô phỏng) | Trang DEMO / SIMULATION phục vụ MoMo Tech Contest — Nội dung báo chí giả định, không thu thập dữ liệu.
```

## 5. Visual & Brand Asset Specification
- **Synthetic Brand ID:** `NONE` (Publisher: `TechDaily Review`).
- **Asset Filename:** `assets/syn_techdaily_banner.svg` (biểu tượng báo chí trung tính).
- **Phân biệt:** Văn bản có nhắc `"FinFlow Pay"` ở mức `mentioned_brand_id`, **không** phải `ground_truth_brand_id`.

## 6. Page Structure Specification (Wireframe — News Layout)
Bố cục báo điện tử chuẩn: `<header>` tòa soạn → `<article>` tiêu đề, tác giả, 3 đoạn văn bản tin tức → `<aside>` danh sách tin liên quan tĩnh → `<footer>`. Khác hoàn toàn `KIT_A` và `KIT_B`.

## 7. Input & Form Representation
Không có biểu mẫu thu thập dữ liệu hay đăng nhập.

## 8. Static HTML & Fixture Contract
HTML tĩnh sạch dạng bài báo (`<article>`), không rò rỉ nhãn `BENIGN` hay `MS06`.

## 9. Module-Level Test Expectations
- **M1:** Kỳ vọng `AUTO_BENIGN` hoặc `ESCALATE_M2` (không được `AUTO_PHISH`).
- **M2:** Kỳ vọng `AUTO_BENIGN`.
- **M3:** Không được đưa vào bất kỳ cụm Phishing Kit nào (`NOT_APPLICABLE` / Benign Exclusion).
- **M4A:** Nếu chạy isolated trên HTML, dù có chuỗi `"FinFlow Pay"`, đây chỉ là `mentioned_brand` trên trang sạch — hệ thống không được lập hồ sơ gỡ bỏ.
- **M4B:** Không đủ điều kiện tạo Takedown Packet (`examples/rejected_case.json`).

## 10. Failure Cases
`False Positive` (đánh dấu bài báo là `PHISH`), `Benign Inclusion` (gộp vào cụm Kit), `Incorrect Approval State`.

## 11. Acceptance Test Cases
| Test ID | Precondition | Input | Action | Expected Result | Actual Result | Status | Evidence Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| `TC-MS06-01` | Fixture `/demo/ms06-news` đã dựng | HTML `MS06` | Kiểm tra 13 quy tắc an toàn | Đạt 13/13 an toàn | `NOT_RUN` | `NOT_RUN` | `SAFETY_REQUIREMENTS.md` |
| `TC-MS06-02` | Nam chạy pipeline `M1 -> M2` | URL + HTML `MS06` | Chạy phân loại | Không bị gắn `AUTO_PHISH`; không vào cụm Kit `M3` | `NOT_RUN` | `NOT_RUN` | `TS05`, `TS06`, `TS10` |

## 12. Developer Handoff
- **Kiệt:** Dựng `/demo/ms06-news` theo bố cục bài báo `<article>`, dùng nguyên `FINAL COPY`.
- **Nam:** Kiểm thử False Positive Control trên `M1` và `M2`.

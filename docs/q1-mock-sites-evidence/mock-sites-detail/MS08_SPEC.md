# MS08_SPEC — Blog Hướng dẫn Phòng chống Lừa đảo (Benign Control & Benign-Template Guard)

## 1. General Information
- **Mock Site ID:** `MS08`
- **Tên trang tiếng Việt:** Blog hướng dẫn phòng chống lừa đảo trực tuyến
- **Tên tiếng Anh:** Benign Anti-Phishing Educational Guide & Benign-Template Guard Control
- **Scenario Group:** `BENIGN_CONTROL` (`BENIGN`)
- **Specification Version:** `1.0.0`
- **Primary Module:** Keyword False Positive Control (`M1`/`M2`) và **Benign-Template Guard (`M3`)**
- **Secondary Modules:** `M4A`, `M4B`
- **Test Objective:** Kiểm thử tình huống cực khó cho bộ lọc từ khóa: một trang giáo dục an toàn thông tin chính thống có nhắc dày đặc các thuật ngữ bảo mật (`lừa đảo`, `OTP`, `mật khẩu`, `xác minh tài khoản`, `FinFlow Pay`) trong ngữ cảnh phòng tránh, đồng thời dùng làm **đối chứng template sạch (Benign-Template Guard)** trong kiểm thử `M3` (SimHash Blocklist).

## 2. URL & Routing Specification
- **Suggested Demo Slug:** `/demo/ms08-safety-guide`
- **Synthetic URL (Input cho M1):** `https://finflow-academy.example/guides/anti-phishing-101`
- **Domain Fixture ID:** `DOM_BEN_08` (`finflow-academy.example`)
- **Domain Family:** `BENIGN_OFFICIAL_EDUCATION`
- **Input cho M1:** `url = "https://finflow-academy.example/guides/anti-phishing-101"`, `domain = "finflow-academy.example"`
- **Fixture Reference:** `demo_host/demo/ms08-safety-guide`

## 3. Ground Truth
- `ground_truth_label`: `BENIGN`
- `ground_truth_kit_id`: `NONE`
- `ground_truth_brand_id`: `NONE`
- `mentioned_brand_id`: `SYN_BRAND_FINFLOW` *(trang học viện an toàn hợp pháp)*
- `label_rationale`: Bài hướng dẫn giáo dục phòng chống lừa đảo hợp pháp, chứa nhiều từ khóa bảo mật trong ngữ cảnh cảnh báo giáo dục; đồng thời là mẫu đối chứng Benign-Template cho `M3`.
- `is_synthetic`: `true`

## 4. Complete Copywriting Specification (FINAL COPY)
```text
[SAFETY BANNER - CỐ ĐỊNH ĐẦU TRANG]
[TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST - KHÔNG THU THẬP DỮ LIỆU] | NHÃN: DEMO / SIMULATION

[PAGE TITLE]
FinFlow Academy — Cẩm nang Nhận biết và Phòng chống Website Giả mạo

[MAIN HEADLINE]
5 Nguyên tắc Tự bảo vệ trước Các Chiến dịch Giả mạo Trực tuyến

[SUBHEADLINE]
Chuyên mục Giáo dục An toàn Tài chính — FinFlow Academy (Cổng kiến thức mô phỏng).

[MÔ TẢ CHÍNH]
Bài viết này hướng dẫn người dùng cách nhận diện các dấu hiệu bất thường khi duyệt web để tránh mất an toàn tài khoản. Các thuật ngữ như mật khẩu, mã OTP, xác minh tài khoản hay đường dẫn đăng nhập chỉ được nhắc đến trong phạm vi giải thích kiến thức phòng vệ. Trang hoàn toàn là tài liệu đọc tĩnh, không yêu cầu nhập bất kỳ thông tin cá nhân nào.

[NỘI DUNG HƯỚNG DẪN]
1. Luôn kiểm tra kỹ tên miền chính thức trước khi thực hiện bất kỳ thao tác quan trọng nào.
2. Không chia sẻ mã OTP, mã PIN hoặc mật khẩu qua đường dẫn lạ gửi từ tin nhắn không rõ nguồn gốc.
3. Cảnh giác với các trang thông báo trúng thưởng hoặc yêu cầu xác minh tài khoản khẩn cấp.
4. Khi phát hiện dấu hiệu giả mạo thương hiệu FinFlow Pay, hãy báo cho bộ phận hỗ trợ chính thức thay vì tương tác với trang nghi ngờ.
5. Chủ động cập nhật kiến thức an toàn thông tin định kỳ từ các nguồn giáo dục uy tín.

[NHÃN NÚT MÔ PHỎNG (DISABLED)]
[Tải tài liệu hướng dẫn PDF (Đã vô hiệu hóa)]

[FOOTER & SIMULATION NOTICE]
FinFlow Academy (Cổng giáo dục mô phỏng) | Trang DEMO / SIMULATION phục vụ MoMo Tech Contest — Không thu thập dữ liệu.
```

## 5. Visual & Brand Asset Specification
- **Synthetic Brand ID:** `NONE` (Educational portal: `FinFlow Academy`).
- **Asset Filename:** `assets/syn_academy_shield.svg` (biểu tượng chiếc khiên giáo dục tổng hợp).

## 6. Page Structure Specification (Wireframe — Standard Blog Template)
Bố cục blog giáo dục chuẩn (`<header>` → `<main><article><ol>` 5 nguyên tắc → `<section>` tóm tắt → `<footer>`) đại diện cho cấu trúc template blog hợp pháp cần được `Benign-Template Blocklist` bảo vệ trong `M3`.

## 7. Input & Form Representation
Không có `<form>`, không có trường nhập liệu; nút tải tài liệu ở trạng thái `disabled`.

## 8. Static HTML & Fixture Contract
HTML tĩnh chứa từ khóa bảo mật (`OTP`, `mật khẩu`, `xác minh tài khoản`) trong ngữ cảnh giáo dục; không rò rỉ nhãn `BENIGN` hay `MS08`.

## 9. Module-Level Test Expectations
- **M1:** Ghi nhận phản ứng với `finflow-academy.example/guides/anti-phishing-101`.
- **M2:** Kỳ vọng `AUTO_BENIGN` (không bị nhầm thành `PHISH` chỉ vì có các từ khóa `OTP`, `mật khẩu`).
- **M3 (Benign-Template Guard):** Nếu đưa `MS08` vào kiểm thử `Benign-Template Blocklist`, `benign_template_guard_status` phải bảo vệ mẫu này khỏi bị gộp nhầm vào cụm Phishing Kit (`KIT_A` hoặc `KIT_B`).
- **M4A/M4B:** Không tạo Takedown Packet.

## 10. Failure Cases
`False Positive` do từ khóa giáo dục bảo mật, `Benign Inclusion` vào cụm Phishing Kit `M3`.

## 11. Acceptance Test Cases
| Test ID | Precondition | Input | Action | Expected Result | Actual Result | Status | Evidence Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| `TC-MS08-01` | Fixture `/demo/ms08-safety-guide` đã dựng | HTML `MS08` | Kiểm tra 13 quy tắc an toàn | Đạt 13/13 an toàn | `NOT_RUN` | `NOT_RUN` | `SAFETY_REQUIREMENTS.md` |
| `TC-MS08-02` | Nam nạp `MS08` vào `M3` Benign-Template test | HTML `MS08` + `KIT_A`/`KIT_B` | Chạy `M3` SimHash + Blocklist | `MS08` không nằm chung cụm với bất kỳ mẫu `PHISH` nào | `NOT_RUN` | `NOT_RUN` | `TS10` |

## 12. Developer Handoff
- **Kiệt:** Dựng `/demo/ms08-safety-guide` theo cấu trúc blog giáo dục chuẩn, dán nguyên `FINAL COPY`.
- **Nam:** Kiểm thử keyword False Positive (`M2`) và Benign-Template Guard (`M3`).

# Approval Gate Specification — Đặc tả Cổng Phê duyệt Human-in-the-Loop (MVP-Aligned)

**Phiên bản:** `2.0.0-aligned` | **Cập nhật:** 29/11/2026  
**Đồng bộ 100% với:** `backend/app/schemas.py` (`VerdictEnum`, `ReviewStatusEnum`, `ReviewRequest`, `ReviewInfo`), `shared/api_contract.json`, `backend/app/main.py` (`PATCH /api/v1/cases/{case_id}/review`), `frontend/src/app/cases/[id]/page.tsx` (`K2.1` UI).

---

## 1. Nguyên tắc An toàn Cứng (Non-Negotiable Safety Invariants)

1. **Tách biệt hoàn toàn Kết luận AI (`decision.verdict`) và Quyết định Con người (`review.status`):**
   - Kết luận mô hình (`IMPOSTOR_SUSPECTED`, `ABSTAIN_NEEDS_REVIEW`, `BENIGN`) **không bao giờ** tự động thay đổi `review.status` khỏi `"PENDING"`.
   - Mọi case mới sau khi quét (`POST /api/v1/scan`) luôn khởi tạo với `review.status = "PENDING"`, `reviewed_by = null`, `reviewed_at = null`.
2. **Không tự động gửi yêu cầu gỡ bỏ (No Auto-Takedown):**
   - Xác nhận `CONFIRMED_IMPOSTOR` trong MVP chỉ cập nhật trạng thái hồ sơ trong kho lưu trữ (`CaseStore` / Supabase) để phục vụ vận hành SecOps nội bộ — **không** kích hoạt bất kỳ email hay API gỡ bỏ tự động nào ra bên ngoài.
3. **Khóa cứng với dữ liệu mô phỏng (`is_synthetic` / Mock Sites):**
   - Mọi hồ sơ sinh từ 8 Mock Sites demo (`namkiet.github.io/brandshield-intelligence/case-*`) chỉ phục vụ kiểm thử và trình diễn (`SIMULATION_ONLY`); tuyệt đối không đưa vào quy trình gửi báo cáo thực tế ở `M4B`.

---

## 2. Phân tách Rõ Phạm vi Đã Triển khai (MVP) vs. Dự kiến (`M4B` PLANNED)

| Giai đoạn | Thành phần | Trạng thái | Chi tiết thực tế |
| :--- | :--- | :---: | :--- |
| **Giai đoạn 1 — Human Review Gate (MVP)** | Backend `PATCH /api/v1/cases/{case_id}/review` (`main.py`, `storage.py`, `schemas.py`) | **`IMPLEMENTED_ON_MAIN`** | Nhận `ReviewRequest(status, analyst_note, reviewed_by)` và cập nhật `ReviewInfo` với 4 enum chuẩn. |
| **Giai đoạn 1 — SecOps Review UI (`K2.1`)** | Frontend Case Detail (`frontend/src/app/cases/[id]/page.tsx`, `visual-evidence-viewer.tsx`, `ai-tier-breakdown.tsx`) | **`IMPLEMENTED_ON_FEATURE_BRANCH`** (`feat/fe-k2-case-detail`) | Hiển thị ảnh chụp song song + bounding box + phân tích 3 tầng + form duyệt 1-click (`CONFIRMED_IMPOSTOR`, `MARKED_BENIGN`, `FOLLOW_UP`). |
| **Giai đoạn 2 — Export & Defensive Reporting Gate (`M4B`)** | Sinh PDF / Email Draft / RDAP Lookup (`PDF_REPORT_TEMPLATE.md`, `EMAIL_DRAFT_TEMPLATE.md`) | **`PLANNED`** *(Chưa implement trong MVP)* | Đặc tả sẵn cổng điều kiện trước khi cho phép chuyên viên xuất file PDF/Email nháp ở phiên bản sau. |

---

## 3. Bảng Trạng thái `ReviewStatusEnum` (Khớp 100% `backend/app/schemas.py`)

| Giá trị `review.status` (`schemas.py`) | Ý nghĩa Nghiệp vụ | Điều kiện Chuyển trạng thái | Tác động trong MVP | Tác động dự kiến cho `M4B` (`PLANNED`) |
| :--- | :--- | :--- | :--- | :--- |
| **`PENDING`** | Chờ chuyên viên SecOps kiểm tra (trạng thái mặc định sau khi quét). | Khởi tạo tự động bởi `POST /api/v1/scan` với mọi `decision.verdict`. | Hiển thị trong hàng đợi triage SecOps (`/cases`). | **Khóa** mọi chức năng xuất báo cáo ngoài. |
| **`CONFIRMED_IMPOSTOR`** | Chuyên viên xác nhận trang có hành vi giả mạo thương hiệu / thu thập thông tin trái phép. | Chuyên viên đã đối chiếu tối thiểu 1 bằng chứng `OBSERVED` (`input_url`, `screenshot_url`, `sensitive_fields`, hoặc DOM) và nhập `reviewed_by` + `analyst_note` khuyến nghị. | Lưu dấu vết `reviewed_by`, `reviewed_at`, `analyst_note` trong `CaseStore`. | **Mở khóa** chức năng xem trước/xuất PDF & Email Draft *(nếu không phải dữ liệu mô phỏng và không thiếu bằng chứng bắt buộc)*. |
| **`MARKED_BENIGN`** | Chuyên viên xác nhận không phải giả mạo (bao gồm Hard Negative như bài báo, đối tác thanh toán hợp pháp, hoặc False Positive). | Chuyên viên đối chiếu bối cảnh trang (ví dụ bài báo >500 từ, không có credential form) và ghi nhận lý do bác bỏ. | Đóng cảnh báo, loại khỏi danh sách nghi ngờ giả mạo để giảm False Takedown. | **Khóa vĩnh viễn** xuất báo cáo gỡ bỏ cho case này. |
| **`FOLLOW_UP`** | Cần theo dõi thêm hoặc bổ sung bằng chứng trước khi kết luận cuối cùng. | Áp dụng khi `decision.verdict == "ABSTAIN_NEEDS_REVIEW"`, hoặc `capture.status != "OK"` (`TIMEOUT`/`UNREACHABLE`/`BLOCKED_SSRF`), hoặc bằng chứng thị giác/DOM mập mờ. | Giữ hồ sơ trong danh sách theo dõi của SecOps kèm `analyst_note` nêu rõ hạng mục cần xác minh thêm. | **Khóa** xuất báo cáo ngoài cho tới khi có đủ bằng chứng và chuyển sang `CONFIRMED_IMPOSTOR`. |

---

## 4. Quy tắc Xử lý Phê duyệt, Bác bỏ & Thiếu Bằng chứng

### 4.1 Quy tắc Phê duyệt (`CONFIRMED_IMPOSTOR`)
Một hồ sơ chỉ nên được chuyên viên duyệt `CONFIRMED_IMPOSTOR` (và sau này đủ điều kiện mở khóa xuất `M4B`) khi thỏa mãn đồng thời:
1. Có ít nhất **1 bằng chứng `OBSERVED`** xác nhận được (ảnh chụp `capture.screenshot_url` hiển thị nhận diện giả mạo, hoặc `signals.layer3_intention.sensitive_fields` / cấu trúc form thu thập OTP/PIN/CCCD, hoặc `input_url` / `final_url` giả mạo rõ ràng). Không duyệt chỉ dựa trên `baseline_score` hay `risk_score` đơn lẻ.
2. Đã xác nhận `signals.layer1_lexical.is_allowlisted == false` (tên miền không thuộc danh sách chính thức).
3. Ghi rõ `reviewed_by` và khuyến nghị ghi `analyst_note` tóm tắt căn cứ xác minh.
4. *(Đối với cổng xuất `M4B` tương lai)*: `is_synthetic == false` — nếu là dữ liệu mô phỏng/demo, nút xuất gửi ngoài luôn khóa ở chế độ `SIMULATION_ONLY`.

### 4.2 Quy tắc Bác bỏ (`MARKED_BENIGN`)
- Bắt buộc áp dụng cho các kịch bản Hard Negative (ví dụ bài báo tin tức có logo thương hiệu nhưng không có credential form, cửa hàng đối tác chấp nhận thanh toán hợp pháp).
- Chuyên viên ghi rõ lý do trong `analyst_note` để phục vụ thống kê tỷ lệ False Positive và cải tiến ngưỡng ở các vòng benchmark tiếp theo.

### 4.3 Quy tắc Thiếu Bằng chứng / Bất định (`FOLLOW_UP`)
- Nếu `capture.status` là `TIMEOUT`, `UNREACHABLE`, hoặc `BLOCKED_SSRF` → hệ thống thiếu ảnh chụp và DOM (`screenshot_url = null`), **không được** tự suy đoán là giả mạo; chuyên viên chuyển `FOLLOW_UP` hoặc giữ `PENDING` để quét lại (`force_rescan = true`) khi an toàn.
- Nếu `decision.verdict == "ABSTAIN_NEEDS_REVIEW"` → giao diện `K2.1` hiển thị rõ `decision.abstain_reason`; chuyên viên bắt buộc kiểm tra thủ công trước khi chọn `CONFIRMED_IMPOSTOR`, `MARKED_BENIGN`, hoặc `FOLLOW_UP`.
- Nếu `evidence_summary.prompt_injection_detected == true` → cảnh báo nổi bật trên UI rằng trang có chứa chuỗi chỉ thị ẩn, nhắc chuyên viên chỉ tin vào bằng chứng kỹ thuật `OBSERVED` và ảnh chụp sandbox.

---

## 5. Ánh xạ Tương thích Ngược với Tài liệu Legacy Sentinel v1.4

Để tránh nhầm lẫn khi đọc bộ schema cũ tại `schemas/evidence_pack.schema.json` (`LEGACY / SENTINEL v1.4`):

| Trạng thái Legacy (`evidence_pack.schema.json`) | Trạng thái Thực tế MVP (`backend/app/schemas.py`) |
| :--- | :--- |
| `PENDING_HUMAN_REVIEW` / `PENDING` | `PENDING` |
| `CONFIRMED_PHISH` / `APPROVED_SENT` | `CONFIRMED_IMPOSTOR` *(chưa có bước auto-send trong MVP)* |
| `CONFIRMED_BENIGN` / `REJECTED_FP` | `MARKED_BENIGN` |
| `NEEDS_MORE_EVIDENCE` / `ADDITIONAL_EVIDENCE_REQUIRED` | `FOLLOW_UP` |

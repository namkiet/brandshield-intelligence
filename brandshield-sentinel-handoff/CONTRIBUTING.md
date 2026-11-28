# Hướng dẫn Đóng góp (Contributing Guide)

Repository này là **Single Source of Truth** cho toàn bộ đội ngũ Business, Research và Engineering của **BrandShield**.

## 1. Quy trình Git Branching & Pull Request
- Nhánh chính: `main` (luôn ở trạng thái sạch, đã qua kiểm tra QA).
- Tạo nhánh mới cho mỗi thay đổi nhỏ, dễ review:
  - Tính năng/code: `feat/<ten-ngan>`
  - Tài liệu: `docs/<ten-ngan>`
  - Thực nghiệm/nghiên cứu: `exp/<ten-ngan>`
  - Sửa lỗi: `fix/<ten-ngan>`
- Không `force-push` lên `main`.

## 2. Quy tắc cập nhật Tài liệu bắt buộc
Mọi thay đổi liên quan đến **Architecture**, **API**, **Database Schema**, **Algorithm**, **Dataset** hoặc **Business Logic** bắt buộc phải cập nhật tài liệu tương ứng trong cùng một Pull Request:
- Thay đổi kiến trúc lớn → Tạo mục mới trong `docs/technical/11_ENGINEERING_DECISIONS.md` (ADR).
- Thay đổi giả định/quyết định sản phẩm → Cập nhật `docs/handoff/PROJECT_STATUS.md` và `CHANGELOG.md`.
- Không bao giờ ghi đè hoặc xóa lịch sử thực nghiệm cũ khi bằng chứng mới chưa được kiểm chứng tái lập.

## 3. Kiểm tra tự động trước khi tạo PR
Chạy script kiểm tra chất lượng tài liệu và quét khóa bí mật:
```bash
python scripts/qa_check.py
```
PR chỉ được merge khi `qa_check.py` trả về `PASS (0 errors)`.

# 03. Phương pháp luận (Methodology)

Phương pháp thiết kế hệ thống **BrandShield Sentinel v1.4** tuân thủ 4 nguyên tắc khoa học nghiêm ngặt:
1. **Problem-First & Data-First:** Mọi thành phần đều gắn với nỗi đau khách hàng đã xác thực và bộ dữ liệu đã tải kiểm tra schema thật (`DS-02-PHRESHPHISH`).
2. **Zero Paid LLM in Production:** Ưu tiên Classical ML (`LightGBM`), LSH (`SimHash 64-bit`), và từ điển Zero-Shot chạy trên CPU.
3. **Ablation & Pareto Discipline:** Không giữ bất kỳ module nào không chứng minh được giá trị tăng thêm trên biên Pareto (ví dụ: đã loại bỏ `ID-28` sau khi `EXP-P2-01` cho thấy giảm `Recall@FPR=1%`).
4. **Falsifiable Hypotheses:** Mọi tuyên bố cải tiến đều có tiêu chí bác bỏ định lượng rõ ràng.

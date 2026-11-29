# Assumptions & Blockers — Giả định, Điểm chưa Xác minh & Điểm Nghẽn (Reconciled)

## 1. Các quyết định nghiệp vụ & đối chiếu kiến trúc (Q1)
- Bộ 8 mock sites thực tế là `case-1-momo-otp-impostor` .. `case-8-ambiguous-abstain` (`mock_1`..`mock_8`) của Kiệt trên GitHub Pages, thay thế cho `MS01–MS08` (`.example`) trong thiết kế Sentinel v1.4 ban đầu.
- Ground truth của `mock_8` (`case-8-ambiguous-abstain`) được gán `AMBIGUOUS` / `ABSTAIN_NEEDS_REVIEW` theo `shared/api_contract.json`, kèm trạng thái `NEEDS_LABEL_CONFIRMATION` để Kiệt/Nam xác nhận thêm nếu cần phân loại nhị phân cuối cùng.
- Các trường takedown/evidence mở rộng ngoài `backend/app/schemas.py` (như `evidence_hash`, `rdap_abuse_email`, `submission_status`) được giữ trong `evidence_fields.csv` dưới trạng thái `ROADMAP_V2` để không gây breaking change cho MVP.

## 2. Những điểm chưa xác minh & Giới hạn của bộ 8 Mock Sites
- Bộ 8 mock sites chỉ dùng cho kiểm thử chức năng, demo UI và smoke test hợp đồng API; **không** dùng để chứng minh độ chính xác thống kê (F1/FPR/Recall) của mô hình AI. Đánh giá định lượng được chuyển sang bộ dữ liệu Q2 tại `benchmark/` (123 mẫu).

## 3. Điểm nghẽn hiện tại trên `main` (thuộc phạm vi tích hợp của Nam & Kiệt)
1. **Nhánh `feat/be-ai-tiers` và `feat/fe-k2-case-detail` chưa merge vào `main`:** Do đó trên `main` chưa có endpoint `/api/scan` live và chưa có ảnh chụp màn hình 1280x720 cho `mock_1`..`mock_8`.
2. **Độ phủ Modality Q2 (đã cập nhật):** Primary dataset (`benchmark/ground_truth.csv`, `132` mẫu) hiện có `128/132` screenshot PIL-verified (`99` LNU-Phish archived + `21/25` VN benign live capture + `8/8` mock sites), `107/132` multimodal complete (`tier1=132`, `tier2=128`, `tier3=107`), nhưng `99` mẫu LNU-Phish cần offline replay adapter của Nam (`full_pipeline_runtime_ready = 8`) và chưa có nhãn `target_brand` độc lập (`brand_impersonation_label = UNKNOWN`).

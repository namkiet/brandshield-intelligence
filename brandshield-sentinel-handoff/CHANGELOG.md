# Changelog — BrandShield

Tất cả các mốc thay đổi quan trọng của dự án BrandShield được ghi nhận theo trình tự thời gian.

## [0.3.0-handoff] - 2026-11-28 (Phase III — GitHub Knowledge Transfer)
- Tạo cấu trúc repository chuẩn Single Source of Truth cho Business, Research và Engineering.
- Hoàn thiện `README.md` 17 mục bằng tiếng Việt tự nhiên kết hợp thuật ngữ kỹ thuật tiếng Anh chuẩn.
- Hệ thống hóa đầy đủ tài liệu `docs/business/`, `docs/technical/`, `docs/data/`, `docs/research/`, `docs/product/`, `docs/handoff/` và `schemas/`.
- Đóng gói các script prototype thực nghiệm có thể chạy thật (`scripts/`) và script kiểm tra tự động QA/Secret Scan (`scripts/qa_check.py`).

## [0.2.0-synthesis] - 2026-11-28 (Phase II — Product Synthesis & Optimization)
- Chốt kiến trúc hợp nhất **BrandShield Sentinel v1.4 (`ARCH-C`)** từ 5 kiến trúc ứng viên (`ARCH-A`..`ARCH-E`).
- Thực nghiệm `EXP-P2-01` (Delayed-Feedback Online ACI): đạt `Auto-Acc = 86.68%`, tránh crawl `80.34%` URL (`$0.93` vs `$4.55 / 10k URLs`).
- Loại bỏ `ID-28` (regex de-obfuscation) sau khi Ablation cho thấy `Recall@FPR=1%` giảm từ `0.5102` xuống `0.4857`.
- Thực nghiệm `EXP-P2-02` (SimHash Benign-Template Guardrail): giảm va chạm web sạch 31 lần (`26.02% -> 0.84%`).
- Thực nghiệm Zero-Shot Brand-Asset Dictionary (`M4A`): tăng Top-1 Accuracy từ `16.13%` (supervised) lên `67.74%` (`97.42%` coverage, `$0` LLM).
- Kiểm toán 34 bản ghi giá đối thủ (UK G-Cloud Netcraft, Fortinet FortiRecon SKUs, Google Cloud Web Risk) và mô hình Unit Economics.
- Quyết định Hội đồng: **`CONDITIONAL GO` (86.0/100)** cho MVP Shadow Pilot 10 tuần.

## [0.1.0-discovery] - 2026-11-28 (Phase I — Autonomous Discovery Lab)
- Thu thập 123 nguồn xác thực: 15 vấn đề khách hàng, 10 đối thủ, 33 bài báo học thuật.
- Kiểm chứng tải thực tế 8 bộ dữ liệu: 5 `VERIFIED`, 3 `BLOCKED`.
- Sinh 30 ý tưởng đổi mới, đánh giá sâu Top 10, chạy 4 thực nghiệm PoC (`EXP-01`, `EXP-01B`, `EXP-02`, `EXP-03`).
- Phát hiện thiên lệch nghiêm trọng của UCI PhiUSIIL (`URLSimilarityIndex=100`, `IsHTTPS=1.0` cho 100% trang sạch) và chuyển sang chuẩn `DS-02-PHRESHPHISH`.

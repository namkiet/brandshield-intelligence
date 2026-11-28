# Knowledge Inventory — Kiểm toán Toàn bộ Tài sản Nghiên cứu (Phase I & Phase II)

Tài liệu này ghi nhận toàn bộ tài liệu gốc từ Giai đoạn I và Giai đoạn II đã được tổng hợp vào repository này, đảm bảo khả năng truy xuất nguồn gốc (provenance) và giải quyết mâu thuẫn bằng quyết định mới nhất có bằng chứng.

| File gốc (Archive Lab) | Loại tài liệu | Phạm vi | Cập nhật | Mức tin cậy | Quan hệ với sản phẩm chốt | Đã thay thế? | Loại nội dung |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `research/customer/customer_problem_register.csv` | CSV Register | 15 vấn đề khách hàng B2B (`BP-01`..`BP-15`) | 2026-11-28 | HIGH | Định hình khách hàng chính (Ngân hàng VN/SEA) | Không | Verified Market Evidence |
| `research/competitors/competitor_matrix.csv` | CSV Matrix | 10 đối thủ toàn cầu & VN + 4 khoảng trống (`GAP-01`..`04`) | 2026-11-28 | HIGH | Bổ sung bởi Phase II pricing audit | Một phần | Verified + Vendor Claims |
| `research/academic/literature_database.csv` | CSV Database | 33 bài báo học thuật (2017–2025) | 2026-11-28 | HIGH | Nền tảng khoa học cho `M1–M4` | Không | Verified Citations |
| `research/datasets/dataset_registry.csv` | CSV Registry | 8 bộ dữ liệu kiểm thử tải thực tế (5 `VERIFIED`, 3 `BLOCKED`) | 2026-11-28 | VERIFIED | Khóa tính khả thi dữ liệu MVP | Không | Observed Download Results |
| `research/ideas/innovation_ideas.csv` | CSV Register | 30 ý tưởng đổi mới Giai đoạn I | 2026-11-28 | MEDIUM | Đã tổng hợp thành 5 kiến trúc ở Giai đoạn II | Đã tổng hợp | Hypotheses -> Filtered |
| `experiments/experiment_registry.csv` | CSV Results | 4 thực nghiệm Giai đoạn I (`EXP-01`, `01B`, `02`, `03`) | 2026-11-28 | VERIFIED | Phát hiện drift tĩnh, bias PhiUSIIL, thất bại supervised brand | Mở rộng bởi P2 | Measured PoC Results |
| `phase2_product_synthesis/concepts/product_architecture_candidates.md` | Architecture | 5 kiến trúc tích hợp (`ARCH-A`..`E`) | 2026-11-28 | HIGH | Chọn `ARCH-C` (BrandShield Sentinel) | Không | Synthesized Design |
| `phase2_product_synthesis/competitive/competitor_price_register.csv` | CSV Pricing | 34 bản ghi giá đối thủ (UK G-Cloud, FortiRecon, GCP, CyStack) | 2026-11-28 | VERIFIED | Cơ sở định giá & so sánh TCO | Không | Public Verified + Unknown |
| `phase2_product_synthesis/scientific/technical_novelty_audit.md` | Audit Report | Kiểm toán 25 trích dẫn 2021–2026 & ranh giới tính mới | 2026-11-28 | HIGH | Xác nhận tính mới cấp hệ thống | Không | Verified Prior-Art Audit |
| `phase2_product_synthesis/experiments/experimental_comparison_results.csv` | CSV Benchmark | Ablation & Pareto Giai đoạn II (`EXP-P2-01`, `EXP-P2-02`) | 2026-11-28 | VERIFIED | Loại `ID-28`, thêm Benign Blocklist, chốt Zero-Shot `M4A` | Không | Measured PoC Results |
| `phase2_product_synthesis/economics/unit_economics_model.csv` | CSV Economics | Mô hình COGS từ dưới lên theo 4 quy mô | 2026-11-28 | MEDIUM | Cơ sở biên lợi nhuận gộp & hòa vốn | Không | Modeled Assumptions |
| `phase2_product_synthesis/red_team/red_team_review.md` | Red Team | 6 điểm yếu, 3 kịch bản thất bại, 3 bài test bác bỏ | 2026-11-28 | HIGH | Xác định 3 cổng trước `FINAL GO` | Không | Independent Critique |
| `phase2_product_synthesis/final/product_decision_record.md` | Decision Record | Scorecard 86.0/100 + 9/9 Hard Gates (`CONDITIONAL GO`) | 2026-11-28 | HIGH | Quyết định sản phẩm chính thức mới nhất | Không | Official Decision |

## Giải quyết mâu thuẫn giữa Phase I và Phase II
1. **Phân loại thương hiệu có giám sát vs Zero-Shot:** Giai đoạn I đề xuất mô hình có giám sát (`ID-05`), nhưng `EXP-02` chứng minh thất bại (`16,13%`). Giai đoạn II chuyển sang Zero-Shot Brand-Asset Dictionary (`67,74%`) và giữ nguyên quyết định này.
2. **Giải mã regex HTML (`ID-28`):** Giai đoạn I kỳ vọng `ID-28` cải thiện recall, nhưng `EXP-P2-01` cho thấy `Recall@FPR=1%` giảm (`0,5102 -> 0,4857`). Giai đoạn II đã chính thức **loại bỏ `ID-28` khỏi MVP**.
3. **Điểm số tổng (88,35 ở P1 vs 86,0 ở P2):** Giai đoạn II áp dụng bộ đánh giá toàn sản phẩm khắt khe hơn (trừ điểm trung thực vì chưa phỏng vấn WTP và thiếu mạng chặn trình duyệt toàn cầu). Điểm chính thức hiện hành là **86,0/100 (`CONDITIONAL GO`)**.

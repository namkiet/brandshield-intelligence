# Benchmark — Đánh Giá Thực Nghiệm (Quang & Nam)

Thư mục chứa dữ liệu kiểm thử hợp pháp trong phạm vi **hệ sinh thái MoMo** (MoMo, PayLater và ngân hàng/đối tác liên kết thanh toán trực tiếp) và script đánh giá đối sánh công bằng giữa **Tầng 1 (Lexical Baseline)** và **BrandShield Multi-modal AI**:

- `reference_brands/`: Logo gốc thương hiệu hệ sinh thái MoMo + danh sách `allowlist` chính chủ & đối tác.
- `ground_truth.csv`: Tập 100–150 mẫu có `domain_group` để chia `GroupKFold` không rò rỉ dữ liệu, hỗ trợ tách 2 lát cắt (*Cross-Domain Public Split* và *VN Fintech Hard-Negative Stress-Test*).
- `DATA_COMPLIANCE.md`: Khai báo nguồn gốc, giấy phép và sự khác biệt giữa dữ liệu demo vs. production.
- `evaluate.py`: Script sinh `benchmark_results.json` khớp schema `endpoints.benchmark` trong `../shared/api_contract.json`.

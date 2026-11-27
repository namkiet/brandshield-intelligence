# Benchmark — Đánh Giá Thực Nghiệm (Quang & Nam)

Thư mục chứa dữ liệu kiểm thử hợp pháp và script đánh giá đối sánh công bằng giữa **Tầng 1 (Lexical Baseline)** và **BrandShield Multi-modal AI**:

- `reference_brands/`: Logo gốc các thương hiệu mẫu + danh sách `allowlist` chính chủ.
- `ground_truth.csv`: Tập 100–150 mẫu có `domain_group` để chia `GroupKFold` không rò rỉ dữ liệu.
- `DATA_COMPLIANCE.md`: Khai báo nguồn gốc, giấy phép và sự khác biệt giữa dữ liệu demo vs. production.
- `evaluate.py`: Script sinh `benchmark_results.json` khớp schema `endpoints.benchmark` trong `../shared/api_contract.json`.

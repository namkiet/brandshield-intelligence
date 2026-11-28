# 03. Hướng dẫn Truy cập & Tải Dữ liệu (Data Access Guide)

Vì lý do bảo mật và dung lượng, repository này **không commit dữ liệu thô** (`.parquet`, `.zip`, HTML phishing). Developer tải mẫu cục bộ hợp pháp bằng script đi kèm:

```bash
# Cài đặt thư viện
pip install pandas numpy pyarrow requests datasets

# Chạy validator để tải và kiểm tra mẫu cục bộ (tự lưu vào data/samples/, bị .gitignore chặn commit)
python scripts/run_dataset_validation.py
```

- **Giấy phép tuân thủ:** `DS-02-PHRESHPHISH` và `DS-01-PHIUSIIL` dùng giấy phép `CC-BY-4.0` (ghi nhận nguồn gốc tác giả khi công bố); `DS-07-TRANCO-TOP1M` dùng cho nghiên cứu mở.
- **Cấm tuyệt đối:** Không truy cập trực tiếp các URL phishing sống trong danh sách để crawl lại trên máy cá nhân khi không có container cô lập.

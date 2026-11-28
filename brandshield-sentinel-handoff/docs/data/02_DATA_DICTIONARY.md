# 02. Từ điển Dữ liệu (Data Dictionary)

## A. Observed Source Schema — `DS-02-PHRESHPHISH` (Đã kiểm tra trực tiếp trên 5.000 bản ghi thật)
*(File JSON chuẩn hóa nằm tại [schemas/datasets/observed_phreshphish_schema.json](../../schemas/datasets/observed_phreshphish_schema.json).)*

| Tên cột (Field) | Kiểu dữ liệu | Ý nghĩa | Nullability | Biến đổi (Transformation) | Module tiêu thụ | Lưu ý chất lượng |
| :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| `sha256` | `string` | Mã băm định danh nội dung trang | `NOT NULL` (0%) | Giữ nguyên làm khóa chống trùng | `M2`, `M3` | 0% trùng lặp trong mẫu 5k |
| `url` | `string` | Đường dẫn đầy đủ của trang web | `NOT NULL` (0%) | Tách `eTLD+1` (`apex`), lowercase | `M1`, `M2`, `M4A` | Không được làm rò rỉ `apex` giữa train/test |
| `label` | `string` | Nhãn thật (`benign` / `phish`) | `NOT NULL` (0%) | Map `phish -> 1`, `benign -> 0` | `M1`, `M2`, `M3` | 2.811 benign (56,2%) / 2.189 phish (43,8%) |
| `target` | `string` | Thương hiệu bị giả mạo | `NULLABLE` (56,2%) | `html.unescape().lower()` (`at&amp;t -> at&t`) | `M4A` | Null đúng bằng số dòng benign; 1.316 dòng phish mang nhãn `other` |
| `date` | `string` | Ngày thu thập (`YYYY-MM-DD`) | `NOT NULL` (0%) | `pd.to_datetime()` | Pipeline Split | Phạm vi `2024-07-02` đến `2025-09-08` |
| `lang` | `string` | Mã ngôn ngữ ISO (`en`, `ja`, `fr`...) | `NULLABLE` | Dùng để kiểm tra phân bổ ngôn ngữ | QA / Eval | 83,7% tiếng Anh; rất ít mẫu tiếng Việt |
| `lang_score` | `float64` | Độ tin cậy nhận diện ngôn ngữ | `NULLABLE` | Giữ nguyên | QA / Eval | — |
| `html` | `string` | Mã nguồn HTML tĩnh nguyên bản | `NOT NULL` (0%) | Cắt an toàn `<= 80KB`, parse tĩnh | `M2`, `M3`, `M4A` | **Untrusted content — tuyệt đối không chạy JS** |

## B. Proposed Application Schema — PostgreSQL MVP
Xem định nghĩa chi tiết các bảng `brand_profiles`, `kit_clusters`, `url_alerts`, `takedown_packets`, `soc_decision_logs` tại [docs/technical/06_DATABASE_SCHEMA.md](../technical/06_DATABASE_SCHEMA.md) và [schemas/database/proposed_schema.sql](../../schemas/database/proposed_schema.sql).

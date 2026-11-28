# 01. Danh mục Dữ liệu (Dataset Catalog)

Toàn bộ 8 bộ dữ liệu dưới đây đã được Agent 04 kiểm thử tải và phân tích schema thực tế bằng [scripts/dataset_validator.py](../../scripts/dataset_validator.py). Không có bộ nào được đánh `VERIFIED` chỉ từ tài liệu mô tả.

| Dataset ID | Tên & Nguồn | Trạng thái | Số dòng kiểm tra | Số cột | License | Ghi chú sử dụng |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| `DS-02-PHRESHPHISH` | PhreshPhish (`huggingface.co/datasets/phreshphish/phreshphish`) | `VERIFIED` | 5.000 | 8 | CC-BY-4.0 | **Benchmark chính cho MVP** (`url, html, label, target, date, lang`, 2024–2025). |
| `DS-07-TRANCO-TOP1M` | Tranco Top 1M (`tranco-list.eu/top-1m.csv.zip`) | `VERIFIED` | 50.000 | 2 | Open Research Data (NDSS '19) | Whitelist & negative baseline tên miền sạch. |
| `DS-06-OPENPHISH-FEED` | OpenPhish Community (`openphish.com/feed.txt`) | `VERIFIED` | 299 | 1 | Community Free Feed | Nguồn URL phishing tươi (chỉ nhãn dương). |
| `DS-01-PHIUSIIL` | UCI PhiUSIIL #967 (`archive.ics.uci.edu`) | `VERIFIED (BIASED)` | 50.000 | 56 | CC BY 4.0 | **Cấm làm benchmark chính** do bias `IsHTTPS=1.0` & `URLSimilarityIndex=100` ở 100% web sạch. |
| `DS-03-HF-PHISHING-URL` | HF URL Classification (`imanoop7/phishing_url_classification`) | `VERIFIED (DUPLICATES)` | 5.000 | 2 | MIT | Phát hiện **49,68% trùng lặp** — bắt buộc deduplicate trước khi dùng. |
| `DS-04-UCI-PHISHING-327` | UCI Phishing Websites #327 | `BLOCKED` | 0 | 0 | CC BY 4.0 | Lỗi `TimeoutError` vượt 25s khi tải từ UCI. |
| `DS-05-URLHAUS-RECENT` | abuse.ch URLhaus (`/downloads/csv/`) | `BLOCKED` | 0 | 0 | CC0 1.0 | Lỗi `HTTP 410 Gone` tại endpoint cũ (cần đổi sang `/csv_recent/`). |
| `DS-08-PHISHPEDIA-GDRIVE` | PhishPedia 30k Google Drive | `BLOCKED` | 0 | 0 | Academic | Google Drive trả về trang HTML cảnh báo thay vì file zip (`BadZipFile`). |

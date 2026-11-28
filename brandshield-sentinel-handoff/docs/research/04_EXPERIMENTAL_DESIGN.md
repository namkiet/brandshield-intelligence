# 04. Thiết kế Thực nghiệm (Experimental Design)

## Giao thức chống Data Leakage bắt buộc
- **Dataset chính:** `DS-02-PHRESHPHISH` (5.000 mẫu thực 2024–2025, CC-BY-4.0).
- **Chia tách theo thời gian (Chronological Split):** Train (60% cũ nhất: `2024-07-02` → `2024-11-08`) → Calibration (20% giữa) → Test (20% mới nhất: `2025-07-11` → `2025-09-08`).
- **Tách biệt tên miền gốc (`eTLD+1` Disjoint):** Loại bỏ 100% dòng trong Calibration/Test có cùng apex domain với Train.
- **Môi trường tái lập:** Python 3.13.5, `lightgbm 4.6.0`, `scikit-learn 1.6.1`, `pandas 2.2.3`, `random_state=42`, CPU cục bộ, 0 cuộc gọi mạng ngoài (100% offline static parsing).
- **Baselines bắt buộc:** `B1` (Solo URL-Only LightGBM), `B2` (100% Full-Crawl HTML+URL LightGBM), `B3` (URL Keyword Brand Matching `52,90%`).

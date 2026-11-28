# 11. Quyết định Kiến trúc Kỹ thuật (Architecture Decision Records — ADRs)

| ADR | Ngày | Quyết định | Lý do & Bằng chứng |
| :--- | :--- | :--- | :--- |
| **ADR-001** | 2026-11-28 | **Cấm dùng paid LLM API trong luồng Production** | Giữ chi phí vận hành cực thấp (`$0,93 / 10k URL`), dễ triển khai On-Premise cho ngân hàng, không rò rỉ dữ liệu ra ngoài. |
| **ADR-002** | 2026-11-28 | **Chuyển chuẩn benchmark chính từ UCI PhiUSIIL sang `DS-02-PHRESHPHISH`** | `EXP-03` chứng minh PhiUSIIL có thiên lệch nặng (`URLSimilarityIndex=100` và `IsHTTPS=1.0` ở 100% web sạch). PhreshPhish (2024–2025) cho phép chia tách thời gian và `eTLD+1` trung thực. |
| **ADR-003** | 2026-11-28 | **Nâng cấp Conformal tĩnh lên Delayed-Feedback Online ACI** | `EXP-01` phát hiện hiệu chuẩn tĩnh bị trôi nặng (`Auto-FNR = 29,15%`). `EXP-01B` & `EXP-P2-01` chứng minh Online ACI (kể cả khi nhãn SOC trễ 24–48h + 2% audit) vượt Full-Crawl về `Auto-Acc` (`86,68%` vs `84,33%`) và cắt 79,6% chi phí crawl. |
| **ADR-004** | 2026-11-28 | **Loại bỏ module giải mã regex HTML (`ID-28`) khỏi MVP** | Ablation `EXP-P2-01` cho thấy `ID-28` làm giảm `Recall@FPR=1%` từ `0,5102` xuống `0,4857`. Loại bỏ để giữ hệ thống đơn giản và mạnh hơn. |
| **ADR-005** | 2026-11-28 | **Bắt buộc Benign-Template Blocklist & Chạy `M3` sau `M2`** | `EXP-P2-02` chứng minh SimHash không rào chắn gây `26,02%` va chạm web sạch. Thêm Blocklist giảm va chạm **31 lần** xuống `0,84%`. |
| **ADR-006** | 2026-11-28 | **Thay thế phân loại thương hiệu có giám sát bằng Zero-Shot Dictionary + 1-Click Gate** | `EXP-02` chứng minh mô hình giám sát sụp đổ (`16,13%`). Zero-Shot (`M4A`) đạt `67,74%` (`69,54%` precision) → bắt buộc giữ cổng duyệt 1-click trước khi gửi đơn gỡ bỏ. |

# 03. Phạm vi MVP (MVP Scope)

## 1. BẮT BUỘC CÓ TRONG MVP (10 tuần)
- `M1`: Zero-Crawl URL Router + Cloud-Host Override.
- `M2`: Static HTML Fetcher cô lập (SSRF-safe) + DOM/TF-IDF LightGBM + Delayed-Feedback Online ACI + Pipeline tái huấn luyện hàng tháng.
- `M3`: Guarded SimHash DOM-Kit Clustering (cửa sổ 30 ngày + Benign-Template Blocklist).
- `M4A`: Zero-Shot Brand-Asset Dictionary Attribution.
- `M4B`: Deterministic Evidence Packet Compiler (mẫu VNNIC/Registrar + RDAP) + **Cổng duyệt 1-click SOC**.
- Giao diện web SOC tối giản (hàng đợi cảnh báo, xem bằng chứng an toàn, nút Phê duyệt / Từ chối / Gán nhãn).

## 2. CỐ TÌNH LOẠI BỎ KHỎI MVP (Out of Scope)
| Tính năng loại bỏ | Lý do dựa trên bằng chứng |
| :--- | :--- |
| Bộ giải mã regex HTML (`ID-28`) | Thực nghiệm Ablation `EXP-P2-01` chứng minh làm giảm `Recall@FPR=1%` (`0,5102 -> 0,4857`). |
| Gửi đơn gỡ bỏ tự động không qua người | `M4A` precision đạt `69,54%` — gửi tự động có rủi ro kiện tụng do False Positive. |
| Đồ thị Passive DNS & CT-Log (`M5`) | Dataset pDNS lịch sử phải mua thương mại (`BLOCKED`). |
| Sandbox giải CAPTCHA / Cloaking (`M6`) | Chưa có dataset cặp cloaked HTML (`BLOCKED`) và tăng chi phí hạ tầng 5–10x. |
| Contextual Bandit Re-Crawl (`M7`) | Thiếu dữ liệu snapshot 90 ngày (`BLOCKED`); đưa vào v2 sau khi có telemetry thật. |
| Giám sát mạng xã hội / APK di động / Hàng giả TMĐT | Ngoài phạm vi cốt lõi website giả mạo; dữ liệu `BLOCKED`. |

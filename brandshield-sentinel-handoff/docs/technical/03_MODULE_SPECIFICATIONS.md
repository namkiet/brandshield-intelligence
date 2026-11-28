# 03. Đặc tả Chi tiết Từng Module (Module Specifications)

Tài liệu đặc tả đủ chi tiết để Developer triển khai 4 module lõi của **BrandShield Sentinel v1.4**.

---

## Module M1 — Zero-Crawl URL Router & Cloud-Host Override (`PROTOTYPED`)
- **Purpose:** Chấm điểm siêu nhanh ở tầng URL để loại bỏ ~80% ca rõ ràng mà không cần tải trang web; đồng thời nhận diện 20+ nền tảng cloud/hosting miễn phí (`pages.dev`, `firebaseapp.com`, `s3.amazonaws.com`...) để không tin tưởng mù quáng vào tên miền gốc.
- **Inputs:** `url` (string), `brand_whitelist` (set of apex domains).
- **Outputs:** `{"p1_score": float, "is_cloud_host": bool, "route": "AUTO_BENIGN" | "AUTO_PHISH" | "ESCALATE_M2"}`.
- **Algorithm:** 16 đặc trưng hình vị URL (length, entropy, digit ratio, punycode, suspicious tokens) + `TfidfVectorizer(analyzer="char_wb", ngram_range=(3,5), max_features=3000)` + `LGBMClassifier(n_estimators=250, num_leaves=31)`.
- **Performance:** Đã đo `0,322 ms/URL` trên CPU; `PR-AUC = 0,8299` trên `DS-02-PHRESHPHISH` (2025 test).
- **Error Handling:** URL malformed → trả về `INVALID_URL` và ghi log, không crash pipeline.

---

## Module M2 — Adaptive Static-HTML Cascade & Online ACI (`PROTOTYPED`)
- **Purpose:** Phân tích sâu hơn các URL mơ hồ bằng HTML tĩnh (không chạy JS) và tự động điều chỉnh ngưỡng quyết định dưới dịch chuyển phân phối theo thời gian thực.
- **Inputs:** `url`, `raw_html` (bounded <= 80KB), `p1_score`, `delayed_soc_feedback_stream`.
- **Outputs:** `{"p2_score": float, "verdict": "AUTO_PHISH" | "AUTO_BENIGN" | "DEFER_SOC", "conformal_bounds": [q_low, q_high]}`.
- **Algorithm:** 15 đặc trưng cấu trúc DOM (số form, input password/hidden, iframe, external form action, meta refresh, base64 img) + TF-IDF (4.000 features, 1–2 gram) + `LGBMClassifier(n_estimators=300)` + **Delayed-Feedback Class-Conditional Online ACI** (`alpha_s1=0.03`, `alpha_s2=0.035`, `gamma=0.025`, rolling window 200, 2% random audit).
- **Security:** Chạy fetcher trong container cô lập không quyền mạng nội bộ; tuyệt đối không dùng `eval()` hay headless browser không kiểm soát.
- **Performance:** Đã đo `1,519 ms/URL` CPU; `Auto-Acc = 86,68%`, `Crawl Avoidance = 80,34%`, `Escalation = 11,25%`.

---

## Module M3 — Guarded SimHash DOM-Kit Clustering (`PROTOTYPED`)
- **Purpose:** Gom nhóm các trang lừa đảo dùng chung Phishing Kit trong cửa sổ 30 ngày để xử lý gỡ bỏ theo lô, đồng thời chặn gộp nhầm mẫu web sạch (WordPress, Wix, Cloudflare challenge).
- **Inputs:** `raw_html` của các trang đã được `M2` hoặc SOC gắn cờ nguy hiểm.
- **Outputs:** `{"simhash64": uint64, "kit_bucket": uint64, "is_benign_template": bool, "cluster_size_30d": int}`.
- **Algorithm:** Trích 120 thẻ DOM đầu tiên → tag-trigrams + trọng số `type="password"` / `<form>` → `SimHash 64-bit` (dùng `blake2b`) → lấy 48-bit prefix làm LSH bucket → lọc qua **Benign-Template Exclusion Blocklist** (học từ tập web sạch Tranco/calibration).
- **Performance:** Đã đo `1,332 ms/trang` CPU; gom **55,28%** trang phishing vào 261 cụm; giảm va chạm web sạch 31x xuống **`0,84%`**.

---

## Module M4 — Zero-Shot Brand Attribution & Evidence Packet Compiler (`M4A PROTOTYPED` / `M4B PLANNED`)
- **Purpose:** Xác định thương hiệu bị giả mạo không cần LLM (`M4A`) và đóng gói hồ sơ chứng cứ chuẩn VNNIC/Registrar (`M4B`) chờ chuyên viên bấm 1-click duyệt.
- **Inputs:** `url`, `raw_html`, `brand_dictionary` (JSON cấu hình khách hàng), `kit_cluster_id`, `rdap_record`.
- **Outputs:** `{"target_brand": str, "confidence": float, "evidence_packet": {...}, "requires_human_approval": true}`.
- **Algorithm (`M4A`):** Chấm điểm trọng số từ điển thương hiệu (`+4.0` trong `<title>`, `+3.0` trong URL, `+2.0` trong `<meta>`, `+1.0` trong 15KB HTML đầu). Đã đo **67,74%** Top-1 Accuracy (**97,42%** coverage, **69,54%** precision, `$0` LLM).
- **Mandatory Guardrail (`M4B`):** `requires_human_approval` luôn là `true` — cấm gửi đơn tự động hoàn toàn.

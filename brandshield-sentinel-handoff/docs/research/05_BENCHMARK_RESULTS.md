# 05. Kết quả Thực nghiệm & Benchmark (Benchmark Results)

> Toàn bộ kết quả dưới đây là **BrandShield Measured Experiments** chạy thật trên CPU cục bộ (tái lập bằng `scripts/run_phase2_ablation_pareto.py`), **tách biệt hoàn toàn** với kết quả công bố trong bài báo gốc.

## 1. So sánh Biên Pareto (`EXP-P2-01` trên `DS-02-PHRESHPHISH`, Test 2025 domain-disjoint)

| Cấu hình | PR-AUC | Recall @ FPR=1% | Crawl Avoidance (%) | SOC Escalation (%) | Auto-Acc (%) | Auto-FPR (%) | Auto-FNR (%) | Infra Cost / 10k URL |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `CFG-1` Solo URL-Only LightGBM | 0,8299 | 0,4857 | 100,0% | 0,0% | 84,62% | 3,72% | 37,14% | \$0,05 |
| `CFG-2` 100% Full-Crawl HTML+URL | 0,8267 | 0,5265 | 0,0% | 0,0% | 84,33% | 2,41% | 40,41% | \$4,55 |
| **`CFG-3` BrandShield Core (Delayed ACI, 24h lag + 2% audit)** ★ | **0,8240** | **0,5102** | **80,34%** | **11,25%** | **86,68%** | **2,70%** | **33,33%** | **\$0,93** |
| `CFG-4` + Regex De-Obfuscation `ID-28` *(LOẠI BỎ)* | 0,8271 | 0,4857 | 80,48% | 11,68% | 86,61% | 2,71% | 33,64% | \$0,93 |

## 2. Kiểm chứng Gom cụm Kit & Rào chắn Mẫu Web Sạch (`EXP-P2-01` & `EXP-P2-02`)
- **Trong cùng cửa sổ chiến dịch (`2.189` trang phishing):** SimHash LSH (`1,332 ms/trang`) gom được **1.210/2.189 trang = 55,28%** vào **261 cụm Kit** (239 cụm thuần phishing 100%).
- **Out-of-sample Benign Collision (`EXP-P2-02`, `711` trang sạch tương lai):**
  - Không rào chắn: **26,02%** trang sạch bị va chạm nhầm!
  - Có **Benign-Template Blocklist** (học từ Train benign): giảm **31 lần** xuống còn **0,84%**!

## 3. Nhận diện Thương hiệu Zero-Shot (`M4A` trên `155` trang Test 2025, 9 thương hiệu)
- Phase I Supervised LogisticRegression (`EXP-02`): **16,13%** *(THẤT BẠI → ĐÃ BỎ)*.
- Baseline URL Keyword Matching: **52,90%** (coverage `53,55%`).
- **BrandShield `M4A` Zero-Shot Brand-Asset Dictionary:** **67,74%** Top-1 Accuracy (**97,42%** coverage, **69,54%** precision khi dự đoán, **\$0 LLM**).

## 4. Kiểm toán Rò rỉ UCI PhiUSIIL (`EXP-03`)
- Phát hiện `URLSimilarityIndex = 100,0` và `IsHTTPS = 1,0` ở **100%** trang sạch PhiUSIIL → loại bỏ PhiUSIIL khỏi chuẩn đánh giá chính.

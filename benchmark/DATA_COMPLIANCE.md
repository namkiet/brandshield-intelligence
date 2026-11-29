# DATA COMPLIANCE — KHAI BÁO TUÂN THỦ DỮ LIỆU, PHÁP LÝ & CHỐNG RÒ RỈ (Q2 v2.1)

**Phiên bản:** `q2-v2.1.0` (tuân thủ `AGENT_SHARED_CONTRACT.json` v2.0.0 — 35 cột chuẩn hóa)  
**Ngày lập:** 29/11/2026 | **Phạm vi:** Bộ dữ liệu đánh giá chính (`proposed_primary_ground_truth.csv`), bộ thứ cấp (`corrected_secondary_manifest.csv`), và bộ thương hiệu chuẩn (`brands.verified.json` + 12 logo tham chiếu) cho **MoMo Tech Contest 2026**.

---

## 1. Tổng quan Bộ dữ liệu Đánh giá Chính Đa phương thức (`proposed_primary_ground_truth.csv`)

Nguồn số liệu trích xuất tự động từ `dataset_summary.json` và xác thực `PASS` (`0` lỗi, `19/19` bài kiểm thử PSL đạt) qua `validate_dataset.py`:

- **Tổng số mẫu bộ chính:** **132 mẫu** (124 mẫu dữ liệu thật + 8 fixture tổng hợp `K1.2_MOCK_SITES`):
  - `archived_multimodal_lnu_phish` (`LNU-Phish-Snippet`, `CC-BY-NC-ND-4.0`): **99 mẫu** (40 `PHISHING` + 59 `BENIGN`, đủ cả URL + Screenshot + HTML; gồm **3 mẫu IPv4 literal** được ẩn danh bằng `ip_literal:sha256/<12-hex>`).
    - **Trung thực nhãn thương hiệu:** Toàn bộ **40 mẫu `PHISHING`** từ `LNU-Phish` không có nhãn thương hiệu mục tiêu trong tập gốc nên giữ nguyên `brand_impersonation_label = UNKNOWN`, `ground_truth_label = UNKNOWN`, `label_status = NEEDS_LABEL_CONFIRMATION` (tuyệt đối không tự bịa nhãn `IMPOSTOR`).
  - `vn_official_control` (`VN_BENIGN_LIVE_CAPTURE`, đối chiếu `brands.verified.json`): **12 mẫu** `BENIGN` (`hard_negative_type = OFFICIAL_DOMAIN_CONTROL`, `brand_mapping_status = IN_DICTIONARY`), trong đó **9/12** chụp màn hình thành công 1280x720 (3 domain lỗi capture/WAF: `vietcombank.com.vn`, `tpbank.vn`, `shinhan.com.vn`).
  - `vn_hard_negative_candidate` (`VN_BENIGN_LIVE_CAPTURE`): **13 mẫu** `BENIGN` (`hard_negative_type = UNVERIFIED_CANDIDATE`), trong đó **12/13** chụp màn hình thành công (1 domain lỗi capture: `sbv.gov.vn`). Tổng cộng **21/25** ảnh chụp VN benign hợp lệ (đã kiểm PIL + SHA-256).
  - `synthetic_mock_sites` (`K1.2_MOCK_SITES`): **8 mẫu** với **8/8** ảnh chụp màn hình 1280x720 + HTML tĩnh (5 `PHISHING`/`IMPOSTOR` trong đó `MOCK-004` gắn `brand_mapping_status = NEEDS_MAPPING` & `label_status = NEEDS_LABEL_CONFIRMATION`, 2 `CONTENT_HARD_NEGATIVE`, 1 `AMBIGUOUS` tách biệt khỏi model verdict `ABSTAIN_NEEDS_REVIEW`).
- **Phân tách Mức độ Đủ điều kiện (Modality & Runtime Eligibility — Bộ Chính 132 mẫu):**
  - `tier1_eligible`: **132 / 132**
  - `tier2_eligible`: **128 / 132** (99 LNU-Phish + 21/25 VN live captures + 8/8 mock screenshots; tất cả 128 ảnh đã qua kiểm định PIL + SHA-256)
  - `tier3_eligible`: **107 / 132** (99 LNU-Phish HTML + 8 Mock Sites HTML)
  - `multimodal_complete`: **107 / 132** (99 LNU-Phish + 8 Mocks)
  - `offline_adapter_required`: **99 / 132** (99 mẫu lưu trữ LNU-Phish bắt buộc chạy offline adapter)
  - `full_pipeline_runtime_ready`: **8 / 132** (8 fixture tĩnh an toàn `MOCK-001..008`; các mẫu `LNU-Phish` giữ `false` do yêu cầu offline adapter)

---

## 2. Bộ dữ liệu Đánh giá Thứ cấp (`corrected_secondary_manifest.csv`)

Giữ nguyên vẹn bộ thứ cấp độc lập **123 mẫu** (xác thực `PASS`, `0` lỗi):
- `cross_domain_public` (`DS-02-PHRESHPHISH`, `CC-BY-4.0`, cửa sổ `2025-05..2025-09`): **90 mẫu** (45 `PHISHING` gồm 41 `IMPOSTOR` có thương hiệu `OUT_OF_DICTIONARY` + 4 `UNKNOWN` có mục tiêu `other`/`unknown`; 45 `BENIGN`). `tier1_eligible=90`, `tier2_eligible=0`, `tier3_eligible=90`, `offline_adapter_required=90`.
- `vn_official_control`: **12 mẫu**; `vn_hard_negative_candidate`: **13 mẫu**; `synthetic_mock_sites`: **8 mẫu**.
- Tổng eligibility thứ cấp: `tier1_eligible=123`, `tier2_eligible=0`, `tier3_eligible=98`, `multimodal_complete=0`, `full_pipeline_runtime_ready=0`, `offline_adapter_required=90`.

---

## 3. Bộ Thương hiệu & Logo Tham chiếu (Agent 02 Brand Kit)

- **Từ điển chuẩn hóa:** `brands.verified.json` (12 Brand ID chính thức, **26 tên miền chính chủ đã xác minh DNS**, 100% tương thích schema `backend/app/data/brands.json`) + `brand_mapping.csv` (**42 ánh xạ** bí danh/sản phẩm tiếng Việt & tiếng Anh, bao gồm `partner_bank -> NEEDS_MAPPING`).
- **Ảnh logo tham chiếu (12/12 ảnh độ phân giải cao đã kiểm định PIL + SHA-256):**
  - Toàn bộ logo doanh nghiệp là tài sản sở hữu trí tuệ của từng ngân hàng/MoMo: **`redistribution_allowed = false` (chỉ lưu cục bộ — local-only)**.
  - Tuyệt đối không tái phân phối file ảnh logo bản quyền lên Git công khai khi chưa có sự cho phép bằng văn bản; repo công khai chỉ lưu metadata (`logo_manifest.csv`, `brands.verified.json`, `brand_id_mapping.csv`).

---

## 4. Nguồn gốc, Giấy phép & Chuẩn hóa Tên miền (PSL)

| Nguồn | Đơn vị phát hành | Giấy phép | Modalities | Giới hạn tái phân phối |
| :--- | :--- | :--- | :--- | :--- |
| `LNU-Phish-Snippet` | LNU-Phish Authors (IEEE TDSC 2022) | `CC-BY-NC-ND-4.0` | URL, Screenshot, Static HTML | Chỉ dùng nghiên cứu phi thương mại, không chỉnh sửa phân phối lại; lưu bằng `lnu-phish://<class>/<hash>`, **không** commit raw phishing URL/HTML lên Git. |
| `VN_BENIGN_LIVE_CAPTURE` | Ảnh chụp trang chính chủ/công khai VN (Agent 01) | Local Research Only | URL, Screenshot (1280x720) | Không tái phân phối ảnh chụp website bên thứ ba lên Git công khai (`redistribution_allowed = false`). |
| `DS-02-PHRESHPHISH` | PhreshPhish Authors (Hugging Face) | `CC-BY-4.0` | URL, Static HTML, Date, Lang, Target | Không commit raw phishing HTML/URL sống; lưu bằng `phreshphish://sha256/<hash>`. |
| `DS-07-TRANCO-TOP1M` | Tranco (NDSS 2019) | Open Research Data | Domain ranking | Tuân thủ trích dẫn học thuật. |
| `K1.2_MOCK_SITES` | Nhóm BrandShield | Internal Contest Fixture | URL, Screenshot (1280x720), Static HTML/CSS/SVG | Chỉ dùng cho demo/kiểm thử MoMo Tech Contest; gắn disclaimer & `noindex`. |

- **Chuẩn hóa Public Suffix List:** `tldextract==5.1.2`, snapshot `.tld_set_snapshot` (SHA-256 prefix `4d5c9ad1b09c9912`, `include_psl_private_domains=True`, `suffix_list_urls=()`). Đã sửa triệt để 6 lỗi PSL trong dữ liệu thô (`donald.od.ua`, `verifikasiakhun11.wixsite.com`, `razdacha-stykerov7.blogspot.com` và 3 IPv4 literal ẩn danh hóa).

---

## 5. Kiểm toán Chống Rò rỉ Dữ liệu (Leakage Audit) & Giới hạn Phạm vi

- **Kiểm tra nội bộ (`validate_dataset.py` trên cả bộ Chính 132 mẫu và bộ Thứ cấp 123 mẫu):**
  - Trùng `sample_id`: **0** | Trùng `source_record_id`: **0** | Trùng `url_reference`: **0**
  - Trùng `registered_domain` / `domain_group` (dữ liệu thật): **0** | Trùng SHA-256: **0**
  - Raw phishing `http(s)://` URL hoặc secrets lộ trong CSV: **0**
- **Kiểm tra chéo `origin/feat/be-ai-tiers`:** Read-only `git ls-tree` xác nhận không có training manifest trên nhánh backend; toàn bộ mẫu công khai giữ trung thực `leakage_check_status = INDEPENDENCE_UNVERIFIED`.
- **Giới hạn Demo vs Production:** Tập đánh giá có quy mô nhỏ, tỷ lệ lớp cân bằng nhân tạo, chưa có nhãn thương hiệu VN cho 40 mẫu phishing LNU-Phish, nên **chỉ phản ánh kết quả kiểm thử nghiên cứu trong phạm vi demo cuộc thi — không chứng minh hiệu năng production hay hệ thống nội bộ MoMo**.

# DATA COMPLIANCE — KHAI BÁO TUÂN THỦ DỮ LIỆU & PHÁP LÝ (Q2)

**Ngày lập:** 29/11/2026 | **Phạm vi:** `benchmark/` (`ground_truth.csv`, `reference_brands/`) phục vụ **MoMo Tech Contest 2026**.

## 1. Tổng quan Dữ liệu Đánh giá (`benchmark/ground_truth.csv`)
- **Tổng số mẫu:** **123 mẫu** (trích từ `benchmark/dataset_summary.json`):
  - `cross_domain_public`: **90 mẫu** từ `DS-02-PHRESHPHISH` (45 `IMPOSTOR` + 45 `BENIGN`, cắt từ cửa sổ `2025-05`..`2025-09`, mỗi mẫu 1 `registered_domain` độc lập).
  - `vn_fintech_hard_negative`: **25 mẫu** `BENIGN` (12 domain chính chủ ngân hàng/ví VN + 13 trang thanh toán/báo chí/cơ quan nhà nước VN xác minh qua `DS-07-TRANCO-TOP1M`).
  - `synthetic_mock_sites`: **8 mẫu** từ `mock-sites/` (`K1.2`: 5 `IMPOSTOR`, 2 `BENIGN`, 1 `AMBIGUOUS` / `NEEDS_LABEL_CONFIRMATION`).
- **Mức độ đủ điều kiện theo Tầng (Modality Eligibility):**
  - `tier1_eligible`: **123 / 123** mẫu.
  - `tier3_eligible`: **98 / 123** mẫu (90 PhreshPhish HTML + 8 Mock Sites HTML).
  - `tier2_eligible` & `full_pipeline_eligible`: **0 / 123** *(do PhreshPhish chỉ cung cấp URL+HTML, không có archived screenshot; và nhóm Q2 tuyệt đối không crawl lại URL phishing sống để chụp ảnh)*.

## 2. Nguồn gốc & Giấy phép Dữ liệu Công khai
| Nguồn | Đơn vị phát hành | Giấy phép | Modalities | Giới hạn tái phân phối |
| :--- | :--- | :--- | :--- | :--- |
| `DS-02-PHRESHPHISH` | PhreshPhish Authors (Hugging Face) | `CC-BY-4.0` | URL, Static HTML, Date, Lang, Target | Không commit raw phishing HTML/URL sống lên Git; lưu bằng `sha256` record ID để tái lập cục bộ. |
| `DS-07-TRANCO-TOP1M` | Tranco (NDSS 2019) | Open Research Data | Domain ranking | Tuân thủ trích dẫn học thuật. |
| `K1.2_MOCK_SITES` | Nhóm BrandShield (Kiệt) | Internal Contest Fixture | URL, Static HTML/CSS/SVG | Chỉ dùng cho demo/kiểm thử MoMo Tech Contest; gắn disclaimer & `noindex`. |

## 3. Tuân thủ Quyền riêng tư, Bảo mật & Thể lệ Cuộc thi (`docs/the-le-cuoc-thi.pdf`)
- **Không thu thập dữ liệu người dùng thật:** Không đọc SMS/Zalo/trình duyệt ngoài; không sử dụng dữ liệu giao dịch nội bộ MoMo; không lưu PII hay mật khẩu.
- **Không lưu HTML độc hại hay URL phishing sống trên Git:** `benchmark/ground_truth.csv` thay URL sống của PhreshPhish bằng định danh `phreshphish://sha256/<hash>`.
- **Logo thương hiệu (`reference_brands/`):** Logo doanh nghiệp là tài sản sở hữu trí tuệ của từng ngân hàng/MoMo (`redistribution_allowed = false`); repo chỉ lưu `logo_manifest.csv` và `brands.verified.json`, không tự ý tái phân phối file ảnh logo doanh nghiệp mới lên Git công khai.
- **Phụ thuộc Runtime cần Developer xác nhận:** Việc gửi `TEXT_TRANG` tới Gemini/Groq API (`summary.py`) và lưu screenshot 15 phút trên Supabase (`storage.py`) thuộc trách nhiệm kiểm soát của runtime implementation (tuân thủ `sanitize_url()` theo NĐ 13/2023/NĐ-CP).

## 4. Giới hạn Đánh giá (Demo vs Production)
- Bộ 123 mẫu có quy mô nhỏ, tỷ lệ `IMPOSTOR`/`BENIGN` cân bằng nhân tạo (không đại diện tỷ lệ thực tế ngoài Internet), thiếu screenshot thực địa cho Tier 2 nên **không chứng minh hiệu năng production hay hiệu quả trên hệ thống nội bộ MoMo**.
- **Đoạn khai báo sẵn sàng dán vào README (cho Nam & Kiệt):**
  > *"Bộ benchmark của BrandShield Intelligence sử dụng các tập dữ liệu nghiên cứu mở (`PhreshPhish` CC-BY-4.0, `Tranco` NDSS '19) kết hợp 8 fixture tĩnh an toàn (`noindex`, `preventDefault`). Dữ liệu không chứa PII, không chứa dữ liệu giao dịch MoMo nội bộ, và chỉ phản ánh kết quả kiểm thử trong phạm vi demo cuộc thi."*

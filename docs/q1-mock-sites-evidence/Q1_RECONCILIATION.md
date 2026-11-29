# Q1 Reconciliation — Đối chiếu Q1 (Sentinel v1.4) với Implementation Thực tế (Multi-Modal 3-Tier MVP)

**Ngày đối chiếu:** 29/11/2026 | **Base Commit:** `f983e8a` (`main`) | **Feature Refs:** `feat/be-ai-tiers` (`43e28db`), `feat/fe-k2-case-detail` (`3204486`)

## 1. Tổng quan Chuyển đổi Kiến trúc
Tài liệu Q1 ban đầu được viết theo kiến trúc nghiên cứu `BrandShield Sentinel v1.4 (ARCH-C)` (CPU-only, Static HTML, SimHash Kit Clustering, Zero-Shot Text Dict, thương hiệu hư cấu `FinFlow Pay`). Tuy nhiên, implementation thực tế mà **Nam** và **Kiệt** đã dựng trong `namkiet/brandshield-intelligence` là **MoMo Brand Protection Workspace (Multi-Modal 3-Tier)** sử dụng Playwright (`1280x720`), SigLIP 2 Visual Matcher, DOM Intention, 3-tier decision + `ABSTAIN`, và Gemini/Groq Grounded Summary.

Theo nguyên tắc **"Không thay đổi sản phẩm để khớp kế hoạch cũ"**, toàn bộ tài liệu Q1 được điều chỉnh để phản ánh đúng implementation thực tế của đội, đồng thời bảo tồn bộ `MS01–MS08` cũ dưới dạng `LEGACY / SUPERSEDED FOR MVP` trong `mock-sites-detail/`.

## 2. Bảng Đối chiếu Chi tiết

| Hạng mục | Yêu cầu Q1 Cũ (Sentinel v1.4) | Implementation Thực tế (Nam & Kiệt) | Quyết định | Ghi chú Tương thích |
| :--- | :--- | :--- | :---: | :--- |
| **8 Mock Sites** | `MS01–MS08` (`FinFlow Pay`, chưa dựng HTML) | `mock-sites/case-1-momo-otp-impostor` .. `case-8-ambiguous-abstain` (đã dựng & deploy `gh-pages`, 5/5 tests PASS) | `REPLACED (FOR MVP)` | `D01` lấy 8 site thực tế làm chính; `MS01–MS08` gắn nhãn `LEGACY / ARCHIVED`. |
| **Verdict Enums** | `AUTO_PHISH` / `DEFER_SOC` / `AUTO_BENIGN` | `IMPOSTOR_SUSPECTED` / `ABSTAIN_NEEDS_REVIEW` / `BENIGN` (`schemas.py` & `api_contract.json`) | `REPLACED` | Bắt buộc dùng enum thực tế của `shared/api_contract.json`. |
| **Review Statuses** | `PENDING_HUMAN_REVIEW` / `APPROVED_SENT` / `REJECTED_FP` | `PENDING` / `CONFIRMED_IMPOSTOR` / `MARKED_BENIGN` / `FOLLOW_UP` (`schemas.py`) | `REPLACED` | Đã map lại trong `D02` và `evidence_fields.csv`. |
| **Tier 1** | `M1` URL LightGBM (`AUTO` / `ESCALATE_M2`) | `Tier1Analyzer` (`baseline.py` + `brands.json` + RapidFuzz + allowlist) | `REPLACED` | Dùng `signals.layer1_lexical.*`. |
| **Tier 2** | `M2` Static HTML + Online ACI | Playwright `1280x720` + **SigLIP 2 Visual Matcher** (`visual_matcher.py` trên `feat/be-ai-tiers`) + `logo_bbox` | `REPLACED` | Q2 phải chuẩn bị bộ ảnh `reference_brands/*.png` cho SigLIP 2. |
| **Tier 3** | `M4A` Zero-Shot Text Dict | `IntentionAnalyzer` (`intention.py` trên `feat/be-ai-tiers`: regex tiếng Việt + optional LightGBM) + `form_bbox` | `REPLACED` | Dùng `signals.layer3_intention.*`. |
| **Grounded Summary** | Deterministic template (`$0` LLM) | `SummaryGenerator` (`summary.py`: Gemini + Groq fallback + template fallback) | `MODIFIED` | Đánh dấu nguồn `summary` từ `feat/be-ai-tiers`. |
| **Kit Clustering (`M3`) & PDF/Email (`M4B`)** | `simhash_64`, `kit_cluster_id`, PDF/Email Takedown Packet | **Chưa triển khai** trong `backend/` và `frontend/` | `MOVED TO ROADMAP` | Đánh dấu `RESEARCH_ROADMAP` / `PLANNED` trong `evidence_fields.csv`; không bắt Nam/Kiệt code thêm. |

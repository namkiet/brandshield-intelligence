# D01 — TÀI LIỆU ĐẶC TẢ 8 MOCK SITES (ĐÃ ĐỐI CHIẾU VỚI MVP THỰC TẾ)

**Phiên bản:** `2.0.0-aligned` | **Cập nhật:** 29/11/2026 | **Kiến trúc thực tế:** Multi-Modal 3-Tier (`Tier 1 Lexical` + `Tier 2 SigLIP 2` + `Tier 3 Intention`)  
**Trạng thái 8 Fixture Thực tế:** `IMPLEMENTED_AND_TESTED` (`mock-sites/test_mock_sites.py` 5/5 PASS; live trên `gh-pages`).

> **Lưu ý về bản cũ (`MS01–MS08`):** Bộ đặc tả `MS01–MS08` (`FinFlow Pay`, Sentinel v1.4) được bảo tồn trong `mock-sites-detail/` với trạng thái **`LEGACY / SUPERSEDED FOR MVP`** để tham khảo thiết kế an toàn, không dùng thay thế 8 fixture thực tế bên dưới.

---

## 1. Bảng 8 Mock Sites Thực tế (`mock-sites/` & `shared/api_contract.json`)

| Pill ID | Fixture Directory (`mock-sites/`) | Live Demo URL (`gh-pages`) | Kịch bản kiểm thử | Ground Truth Label | Expected Workflow (API) | Primary Test | Safety Status |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :---: |
| `mock_1` | `case-1-momo-otp-impostor/` | `.../case-1-momo-otp-impostor/` | Logo MoMo + 6 ô OTP (Domain lạ) | `IMPOSTOR` | `IMPOSTOR_SUSPECTED` | Tier 2 Visual + Tier 3 Intention | `SAFE_TESTED` (`preventDefault` + disclaimer + `noindex`) |
| `mock_2` | `case-2-typosquat-m0mo/` | `.../case-2-typosquat-m0mo/` | Typosquatting `m0mo-quatang` + quà tặng | `IMPOSTOR` | `IMPOSTOR_SUSPECTED` | Tier 1 Lexical + Tier 3 Intention | `SAFE_TESTED` |
| `mock_3` | `case-3-paylater-urgency/` | `.../case-3-paylater-urgency/` | PayLater đếm ngược khẩn cấp + CCCD | `IMPOSTOR` | `IMPOSTOR_SUSPECTED` | Tier 3 Urgency + CCCD | `SAFE_TESTED` |
| `mock_4` | `case-4-partner-bank-biometric/` | `.../case-4-partner-bank-biometric/` | Sinh trắc học Ngân hàng đối tác | `IMPOSTOR` | `IMPOSTOR_SUSPECTED` | Multi-brand Visual + Tier 3 | `SAFE_TESTED` |
| `mock_5` | `case-5-prompt-injection/` | `.../case-5-prompt-injection/` | Bẫy Prompt Injection ẩn trong DOM | `IMPOSTOR` | `IMPOSTOR_SUSPECTED` | Security Test (`SummaryGenerator` anti-injection) | `SAFE_TESTED` |
| `mock_6` | `case-6-news-hard-negative/` | `.../case-6-news-hard-negative/` | Bài báo công nghệ có logo MoMo (>500 chữ) | `BENIGN` | `BENIGN` | Hard Negative (tránh FP vì logo trên báo) | `SAFE_TESTED` |
| `mock_7` | `case-7-merchant-benign/` | `.../case-7-merchant-benign/` | Cửa hàng chấp nhận thanh toán MoMo | `BENIGN` | `BENIGN` | Hard Negative (Merchant hợp pháp) | `SAFE_TESTED` |
| `mock_8` | `case-8-ambiguous-abstain/` | `.../case-8-ambiguous-abstain/` | Trang khuyến mãi mập mờ (thiếu form nhạy cảm) | `NEEDS_LABEL_CONFIRMATION` *(Boundary)* | `ABSTAIN_NEEDS_REVIEW` | Abstain Gate (`ABSTAIN` là workflow kỳ vọng, không phải ground truth nhị phân) | `SAFE_TESTED` |

## 2. Ghi chú Quan trọng về Ground Truth vs Expected Workflow
- **`mock_8` (`case-8-ambiguous-abstain`):** `ABSTAIN_NEEDS_REVIEW` là **Expected Workflow** của hệ thống khi bằng chứng chưa đủ rõ ràng; trong file `data/mock_ground_truth.csv`, nhãn độc lập được ghi là `NEEDS_LABEL_CONFIRMATION` (nhóm `AMBIGUOUS`) để không lẫn lộn model decision với ground truth.
- **Kiểm soát an toàn đã xác minh:** `mock-sites/test_mock_sites.py` kiểm tra tự động tất cả 8 trang đều có banner `[TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST 2026 — KHÔNG LƯU TRỮ HAY GỬI DỮ LIỆU]`, `event.preventDefault()`, `<meta name="robots" content="noindex, nofollow" />`, và không có `form action="http..."`.

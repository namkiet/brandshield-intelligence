# 📄 Đặc Tả Hợp Đồng API (`API_CONTRACT.md`)

**Phiên bản:** `1.0.0` • **Single Source of Truth:** [`api_contract.json`](./api_contract.json)
**Áp dụng cho:** Frontend Next.js (Kiệt — Vercel) ↔ Backend FastAPI (Nam — Hugging Face Spaces)

---

## 1. Quy Ước Chung & Kiểu Dữ Liệu Cốt Lõi

### 1.1. Các Enum Chuẩn Hóa

| Trường | Giá trị hợp lệ | Ý nghĩa |
| :--- | :--- | :--- |
| `decision.verdict` | `IMPOSTOR_SUSPECTED` \| `ABSTAIN_NEEDS_REVIEW` \| `BENIGN` | Kết luận cuối cùng từ cổng Abstain (P5). LLM **không** được phép ghi đè trường này. Lưu ý hiển thị UI/PDF: `BENIGN` luôn hiển thị là **"Chưa phát hiện dấu hiệu giả mạo thương hiệu"**, không khẳng định *"An toàn tuyệt đối"*. |
| `capture.status` | `OK` \| `BLOCKED_SSRF` \| `TIMEOUT` \| `UNREACHABLE` | Trạng thái thu thập của Playwright Safe Sandbox (P1). |
| `review.status` | `PENDING` \| `CONFIRMED_IMPOSTOR` \| `MARKED_BENIGN` \| `FOLLOW_UP` | Trạng thái phê duyệt thủ công (*Human-in-the-Loop*) của chuyên viên SecOps. Nhãn nút cho `MARKED_BENIGN` trên UI là **"Không phải mạo danh"**. |
| `source` | `QUICK_CHECK` \| `CT_LOGS` \| `CSKH_REPORT` \| `QR_GATEWAY` \| `THREAT_INTEL` | Nguồn phát hiện URL đầu vào (`CT_LOGS`: SSL/Watchlist chủ động; `CSKH_REPORT`: Báo cáo lừa đảo / CSKH; `QR_GATEWAY`: QR Camera / Partner Redirect; `THREAT_INTEL`: Nguồn tình báo mở; `QUICK_CHECK`: On-Demand Scan / test BGK). |

### 1.2. Hệ Tọa Độ `BoundingBox` (Chuẩn Hóa `0.0 .. 1.0`)

Mọi ảnh chụp từ Playwright được cố định kích thước viewport **`1280 x 720` (`16:9`)**. Để không bị lệch tọa độ khi co giãn màn hình trên Frontend, Backend chỉ trả về **1 định dạng object chuẩn hóa duy nhất** và tách riêng `confidence` khỏi `label`:

```json
{
  "x": 0.42,
  "y": 0.08,
  "w": 0.16,
  "h": 0.11,
  "label": "BRAND MISMATCH",
  "confidence": 0.92
}
```

- **Backend (Nam):** Tính từ `getBoundingClientRect()` hoặc vùng crop chia cho `(1280, 720)` và kẹp trong `[0.0, 1.0]`.
- **Frontend (Kiệt):** Đặt ảnh trong container `aspect-video relative w-full overflow-hidden`, vẽ box bằng CSS phần trăm:
  - `left: ${bbox.x * 100}%`, `top: ${bbox.y * 100}%`, `width: ${bbox.w * 100}%`, `height: ${bbox.h * 100}%`.
  - Nếu `bbox.y < 0.06`, tự động đẩy badge nhãn `bbox.label` + `Math.round(bbox.confidence * 100)%` xuống cạnh dưới của box.

---

## 2. Đặc Tả 5 Endpoints REST API

### 2.1. `GET /health`
Dùng cho **Silent Pre-warm** (Frontend gọi ngầm ngay khi mở trang để đánh thức Hugging Face Spaces nếu container vừa ngủ sau 48h).

**Response `200 OK`:**
```json
{
  "status": "ok",
  "service": "brandshield-backend",
  "version": "1.0.0",
  "chromium_ready": true,
  "onnx_ready": true,
  "uptime_sec": 124.5
}
```

---

### 2.2. `POST /api/v1/scan`
Quét trực tiếp một URL qua Safe Sandbox (P1), chạy đủ 3 tầng AI (P2–P4), cổng Abstain (P5), tóm tắt bằng chứng (P6) và lưu Supabase (cache 15 phút nếu `force_rescan = false`).

**Request Body:**
| Trường | Kiểu | Bắt buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `url` | `string` | Có | URL bắt đầu bằng `http://` hoặc `https://`, độ dài tối đa `2048` ký tự. |
| `source` | `string` | Không | Mặc định `"QUICK_CHECK"`. |
| `force_rescan` | `boolean` | Không | Mặc định `false`. Đặt `true` để bỏ qua cache 15 phút. |

**Response `200 OK` (`ScanResult`):**
- **Metadata:** `case_id`, `scanned_at` (ISO-8601 `UTC+7`), `input_url`, `source`.
- **`capture` (Tầng thu thập P1):**
  - `status`: Trạng thái Sandbox (`OK`, `BLOCKED_SSRF`, `TIMEOUT`, `UNREACHABLE`).
  - `final_url`, `redirect_chain` (`string[]`), `http_status` (`int | null`), `tls_valid` (`bool`), `tls_issuer` (`string | null`), `screenshot_url` (`string | null`), `official_reference_url` (`string | null`), `capture_ms` (`int`).
- **`signals.layer1_lexical` (Tầng 1 — P2):**
  - `registered_domain`, `is_allowlisted` (`bool`), `matched_brand_lexical` (`string | null`), `typosquat_similarity` (`0..1`), `homograph_detected` (`bool`), `suspicious_keywords` (`string[]`), `suspicious_tld` (`bool`), `baseline_score` (`0..1`), `baseline_verdict`.
- **`signals.layer2_visual` (Tầng 2 — P3):**
  - `detected_brand` (`string | null`), `visual_similarity` (`0..1`), `brand_domain_mismatch` (`bool`), `matched_reference` (`string | null`), `logo_bbox` (`BoundingBox | null`), `visual_latency_ms` (`int`).
- **`signals.layer3_intention` (Tầng 3 — P4):**
  - `has_credential_form` (`bool`), `sensitive_fields` (`string[]`, ví dụ `["phone", "otp_6_digits", "pin_6_digits", "password", "cccd", "card"]`), `external_form_action` (`bool`), `urgency_cues` (`string[]`), `intention_score` (`0..1`), `form_bbox` (`BoundingBox | null`).
  - *Lưu ý False-Positive Guard (P4/P5):* Phân biệt form thu thập tài chính rủi ro cao (`OTP/PIN 6 số`, `CCCD`, `card`, `PayLater`) với form đăng nhập shop thông thường (`generic_login_form`) để không gắn nhầm `IMPOSTOR_SUSPECTED` lên merchant hợp pháp.
- **`decision` (Cổng hợp nhất & Abstain — P5):**
  - `verdict`, `risk_score` (`0..100`), `calibrated_prob` (`0..1`), `confidence` (`0..1`), `abstain_reason` (`string | null`), `triggered_rules` (`string[]`).
- **`evidence_summary` (Tóm tắt có dẫn chứng & Toàn vẹn — P6):**
  - `summary_vi`, `evidence_bullets` (`string[]`), `recommended_action`, `sha256_hash`, `prompt_injection_detected` (`bool`).
  - *URL Query Sanitization (NĐ 13/2023/NĐ-CP):* Backend tự động che/hash query parameters và fragment nhạy cảm (`?phone=`, `?token=`, `?otp=`) trước khi lưu Supabase và đưa vào prompt Gemini.
- **`review` (Human-in-the-Loop — K4):**
  - `status`, `analyst_note`, `reviewed_by`, `reviewed_at`.

**Mã lỗi cần xử lý trên Frontend:**
- `400 Bad Request`: URL sai định dạng hoặc bị chặn bởi **SSRF Guard** (ví dụ `127.0.0.1`, `169.254.169.254`, `10.x`).
- `422 Unprocessable Entity`: Sai kiểu payload request.
- `429 Too Many Requests`: Vượt giới hạn rate limit (`10 req/phút/IP`).
- `503 Service Unavailable`: Container HF Spaces đang wake-up -> Frontend hiển thị stepper chờ và tự động retry 1 lần.

---

### 2.3. `GET /api/v1/cases`
Lấy danh sách hồ sơ cho **SecOps Triage Dashboard**, sắp xếp mặc định theo `scanned_at DESC`.

**Query Parameters:**
- `verdict` *(optional)*: Lọc theo `IMPOSTOR_SUSPECTED` | `ABSTAIN_NEEDS_REVIEW` | `BENIGN`.
- `review_status` *(optional)*: Lọc theo `PENDING` | `CONFIRMED_IMPOSTOR` | `MARKED_BENIGN` | `FOLLOW_UP`.
- `limit` *(optional, default `50`, max `100`)* & `offset` *(optional, default `0`)*.

**Response `200 OK`:**
```json
{
  "total": 4,
  "limit": 50,
  "offset": 0,
  "summary_counts": {
    "IMPOSTOR_SUSPECTED": 2,
    "ABSTAIN_NEEDS_REVIEW": 1,
    "BENIGN": 1
  },
  "items": [ ...ScanResult[] ]
}
```

---

### 2.4. `PATCH /api/v1/cases/{case_id}/review`
Cập nhật quyết định phê duyệt của chuyên viên SecOps lên hồ sơ.

**Request Body:**
```json
{
  "status": "CONFIRMED_IMPOSTOR",
  "analyst_note": "Xác nhận giả mạo logo MoMo kèm form thu thập SĐT + OTP 6 số.",
  "reviewed_by": "secops-demo@brandshield.local"
}
```

**Response `200 OK`:** Trả lại `case_id` cùng object `review` đã cập nhật `reviewed_at`.

---

### 2.5. `GET /api/v1/benchmark`
Trả về nội dung `benchmark_results.json` phục vụ trang **Benchmark Lab** (`/benchmark`) và đối chiếu số liệu Slide Trang 7.

**Response `200 OK`:**
- `generated_at`, `is_mock_preview` (`boolean`)
- `dataset_summary`: `total_samples`, `impostor_count`, `benign_count`, `ambiguous_count`, `split_strategy` *(tách theo `domain_group` chống leakage; khuyến nghị báo cáo cả lát cắt Cross-Domain Public Split lẫn VN Fintech Hard-Negative Stress-Test)*
- `metrics_comparison`: `baseline_lexical` vs. `brandshield_multimodal` (gồm `precision_at_k`, `recall`, `false_takedown_risk`, `abstain_rate`, `median_latency_ms`)
- `failure_cases`: Danh sách 3–4 ca phân tích lỗi thực tế (`sample_id`, `scenario`, `true_label`, `predicted_verdict`, `root_cause`, `mitigation`).

---

## 3. Quy Tắc Tính Mã Toàn Vẹn `SHA-256`

Để bản tải về `Evidence_<case_id>.json` và `Evidence_<case_id>.pdf` khớp mã băm với Backend:
- Backend tính `sha256_hash` (hex 64 ký tự) ngay khi hoàn tất quét trên chuỗi chuẩn hóa:
  `SHA256(final_url + "|" + scanned_at + "|" + screenshot_sha256 + "|" + json.dumps(signals, sort_keys=True))`
- Frontend **hiển thị và nhúng nguyên giá trị `evidence_summary.sha256_hash`** này vào cả file JSON và PDF xuất ra (không tự hash lại khác cấu trúc).

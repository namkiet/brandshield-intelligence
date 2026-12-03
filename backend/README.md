# Backend — BrandShield Intelligence (Nam)

Dịch vụ REST API bằng **Python 3.12 + FastAPI + Playwright Chromium + PyTorch + Transformers (SigLIP 2, CPU) + LightGBM + Gemini 2.5 Flash**, triển khai miễn phí trên **Hugging Face Spaces (SDK Gradio · ZeroGPU Free — 2 vCPU, 16GB RAM, port 7860)** tại `https://namkiett-brandshield-backend.hf.space`.

*(Lưu ý: SDK Docker trên HF Spaces hiện yêu cầu gói trả phí, nên Backend sử dụng `app.py` gắn FastAPI qua `gr.mount_gradio_app(app, demo, path="/")` kèm `packages.txt` để cài thư viện Linux cho Playwright Chromium và `requirements.txt`).*

## 5 Endpoints bắt buộc
Tuân thủ tuyệt đối schema trong `../shared/api_contract.json` và tài liệu [../shared/API_CONTRACT.md](../shared/API_CONTRACT.md):
- `GET /health`
- `POST /api/v1/scan`
- `GET /api/v1/cases`
- `PATCH /api/v1/cases/{case_id}/review`
- `GET /api/v1/benchmark`

## Lưu ý bảo mật & Chống cảnh báo sai
- **SSRF Guard:** Kiểm tra DNS/IP trước và trong khi mở Playwright, chặn mọi IP private/loopback/link-local (`127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.169.254`, `::1`). Sandbox chạy stateless, không cookie, tắt download.
- **URL Query Sanitization (NĐ 13/2023/NĐ-CP):** Loại bỏ hoặc hash giá trị query parameters/fragment nhạy cảm (`?phone=`, `?token=`, `?otp=`) trước khi lưu Supabase và gửi sang Gemini 2.5 Flash.
- **Prompt Injection Defense:** Không bao giờ để LLM quyết định `verdict`; LLM chỉ tóm tắt JSON tín hiệu đã kiểm chứng với `<untrusted_page_text>`.
- **False-Positive Guard (P4/P5):** Tách riêng form thu thập tài chính rủi ro cao (`OTP/PIN 6 số`, `CCCD`, `card`) khỏi form đăng nhập thông thường (`generic_login_form`) và ưu tiên logo vùng nhận diện chính (`y < 0.55`) để không gắn nhầm `IMPOSTOR_SUSPECTED` lên merchant hợp pháp.
- **Reference logos (Tier 2):** Logo doanh nghiệp có `redistribution_allowed=false`, không commit bản high-res lên Git public. Đặt bộ logo đã xác minh trong private volume/artifact và trỏ `BRANDSHIELD_REFERENCE_DIR` tới đó; loader nhận flat `<brand>.png` hoặc `local_logos/`, tự dedupe file trùng byte. Mặc định chỉ nạp 12 logo gốc; variant `<brand>__*.png` là opt-in qua `BRANDSHIELD_REFERENCE_INCLUDE_VARIANTS=true`.

## Build & chạy bằng Docker
Build từ **thư mục gốc của repo** (để đóng gói kèm `benchmark/benchmark_results.json` và `shared/api_contract.json`):

```bash
docker build -f backend/Dockerfile -t brandshield-backend .
docker run --rm -p 7860:7860 \
  -e BRANDSHIELD_TRUST_PROXY=true \
  -e BRANDSHIELD_TRUSTED_PROXY_HOPS=1 \
  -e BRANDSHIELD_REFERENCE_DIR=/data/reference_brands \
  -v /private/brandshield-reference:/data/reference_brands:ro \
  brandshield-backend
```

*(Khi chạy trực tiếp không qua reverse proxy, giữ mặc định `BRANDSHIELD_TRUST_PROXY=false` để tránh giả mạo `X-Forwarded-For`.)*

# Backend — BrandShield Intelligence (Nam)

Dịch vụ REST API bằng **Python 3.11 + FastAPI + Playwright Chromium + ONNX Runtime (CPU) + LightGBM + Gemini 2.5 Flash**, đóng gói Docker chạy trên **Hugging Face Spaces (2 vCPU, 16GB RAM, port 7860)**.

## 5 Endpoints bắt buộc
Tuân thủ tuyệt đối schema trong `../shared/api_contract.json` và tài liệu [../shared/API_CONTRACT.md](../shared/API_CONTRACT.md):
- `GET /health`
- `POST /api/v1/scan`
- `GET /api/v1/cases`
- `PATCH /api/v1/cases/{case_id}/review`
- `GET /api/v1/benchmark`

## Lưu ý bảo mật
- Kiểm tra DNS/IP trước và trong khi mở Playwright (`SSRF Guard`), chặn mọi IP private/loopback/link-local (`127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.169.254`, `::1`).
- Không bao giờ để LLM quyết định `verdict`; LLM chỉ tóm tắt JSON tín hiệu đã kiểm chứng với `<untrusted_page_text>`.

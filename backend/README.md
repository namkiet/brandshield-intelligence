# Backend — BrandShield Intelligence (Nam)

Dịch vụ REST API bằng **Python 3.12 + FastAPI + Playwright Chromium + ONNX Runtime (CPU) + LightGBM + Gemini 2.5 Flash**, triển khai miễn phí trên **Hugging Face Spaces (SDK Gradio · ZeroGPU Free — 2 vCPU, 16GB RAM, port 7860)** tại `https://namkiett-brandshield-backend.hf.space`.

*(Lưu ý: SDK Docker trên HF Spaces hiện yêu cầu gói trả phí, nên Backend sử dụng `app.py` gắn FastAPI qua `gr.mount_gradio_app(app, demo, path="/")` kèm `packages.txt` để cài thư viện Linux cho Playwright Chromium và `requirements.txt`).*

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

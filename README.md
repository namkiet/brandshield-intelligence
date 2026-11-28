# 🛡️ BrandShield Intelligence — MoMo Tech Contest 2026

**AI Brand Protection & SecOps Workspace** bảo vệ mặt tiền thương hiệu số trong **hệ sinh thái MoMo** (MoMo, PayLater và các ngân hàng/đối tác liên kết thanh toán trực tiếp) ở tầng trước giao dịch (*Upstream Pre-Transaction*), sử dụng AI đa phương thức (Lexical Baseline + Visual Brand Matching ONNX + DOM Credential Intention LightGBM) kèm cổng **Abstain** giảm *False Takedown Risk* và gói bằng chứng chuẩn hóa có mã toàn vẹn `SHA-256`.

- **Định vị & Phạm vi chi tiết:** Xem [`docs/BRANDSHIELD_POSITIONING.md`](docs/BRANDSHIELD_POSITIONING.md) *(In-Scope / Out-of-Scope, 4 hành động sau khi phát hiện domain xấu, và giải đáp 12 câu hỏi phản biện)*.
- **Vai trò 3 màn hình:**
  1. **SecOps Triage Workspace (`/cases`, `/cases/[id]`) — Primary:** Tiếp nhận URL từ `CT_LOGS`, `CSKH_REPORT`, `QR_GATEWAY`, `THREAT_INTEL`, duyệt *Human-in-the-Loop* (`Không phải mạo danh` / `Xác nhận giả mạo`) và xuất Evidence Pack `SHA-256` để chặn trong hệ sinh thái MoMo, nạp IOC cho Anti-Fraud, gửi Takedown/Safe Browsing và kích hoạt truyền thông cảnh báo sớm.
  2. **On-Demand Scan / Report (`/`) — Secondary:** Công cụ tra cứu nhanh cho chuyên viên SecOps/CSKH & cổng test 8 mẫu 1-Click cho Ban Giám Khảo *(không định vị là app B2C bắt người dùng cuối copy-paste link)*.
  3. **Benchmark Lab (`/benchmark`) — Validation:** Đối sánh Baseline vs. BrandShield AI trên `GroupKFold` + VN Fintech Hard Negatives kèm `Failure Cases`.
- **An toàn & Quyền riêng tư:** Không đọc SMS/Zalo/trình duyệt ngoài; áp dụng **URL Query Sanitization** (NĐ 13/2023/NĐ-CP) trước khi lưu DB/gửi LLM; nhãn `BENIGN` hiển thị là *"Chưa phát hiện dấu hiệu giả mạo thương hiệu"*.

---

## 1. Cấu Trúc Monorepo

```text
Momo-Tech-Contest/
├── shared/
│   ├── api_contract.json        # Hợp đồng dữ liệu JSON chuẩn + Mock data (Single Source of Truth)
│   └── API_CONTRACT.md          # Tài liệu đặc tả chi tiết 5 endpoints & 3 tầng AI
├── frontend/                    # Next.js 15 + Tailwind + shadcn/ui (Vercel Free) — Kiệt
├── backend/                     # FastAPI + Playwright + ONNX + LightGBM (HF Spaces Gradio 16GB) — Nam
├── mock-sites/                  # 8 trang Mock Phishing & Benign tĩnh (GitHub Pages) — Kiệt & Quang
├── benchmark/                   # ground_truth.csv, reference_brands/, evaluate.py — Quang & Nam
└── docs/                        # Đề xuất dự án & Thể lệ cuộc thi
```

---

## 2. Quy Trình Làm Việc Song Song (Mock-First)

1. **Hợp đồng dữ liệu chung**: Cả Frontend (`Kiệt`) và Backend (`Nam`) bám sát [`shared/api_contract.json`](shared/api_contract.json) và [`shared/API_CONTRACT.md`](shared/API_CONTRACT.md).
2. **Frontend chạy trước không chờ AI**: Đặt `NEXT_PUBLIC_USE_MOCK=true` trong `frontend/.env.local` để đọc trực tiếp `mock_data` từ `shared/api_contract.json`.
3. **Quy ước nhánh Git**:
   - `main`: Nhánh ổn định, sẵn sàng deploy.
   - `feat/fe-*`: Nhánh phát triển Frontend & Mock Sites (Kiệt).
   - `feat/be-*`: Nhánh phát triển Sandbox, AI & FastAPI (Nam).
   - `docs/*`: Cập nhật tài liệu, benchmark dataset & compliance (Quang).

---

## 3. Checklist Kích Hoạt 4 Dịch Vụ Miễn Phí (0 USD)

| Dịch vụ | Mục đích | Hướng dẫn thiết lập nhanh |
| :--- | :--- | :--- |
| **1. Vercel (Hobby Free)** | Host Next.js Frontend | `https://brandshield-intelligence.vercel.app` — Kết nối repo GitHub `namkiet/brandshield-intelligence`, Root Directory = `frontend`, thêm biến môi trường từ `frontend/.env.example`. *(Nhớ tắt Auto-Deploy trước khi nộp bài `03/12`)* |
| **2. Hugging Face Spaces** | Host Backend (2 vCPU, 16GB RAM) | Space `namkiett/brandshield-backend` (`https://namkiett-brandshield-backend.hf.space`) — SDK **Gradio** -> Template **Blank** -> Hardware **ZeroGPU Free** (vẫn cấp 2 vCPU, 16GB RAM; do SDK Docker hiện yêu cầu gói trả phí). Gắn FastAPI qua `gr.mount_gradio_app`, cài thư viện Chromium qua `packages.txt`, port `7860`. |
| **3. Supabase (Free Tier)** | PostgreSQL + Storage (`1GB`) | Project URL: `https://ltnjtmlfrdyaalutrvyn.supabase.co` — Bật **RLS**, chạy script SQL tạo bảng `scan_cases`, tạo Storage Bucket **Public** tên `scan-screenshots`. |
| **4. Google AI Studio** | Gemini 2.5 Flash Free (`P6`) | Lấy `GEMINI_API_KEY` tại `aistudio.google.com` -> lưu vào HF Space Secrets (tuyệt đối không đặt ở Frontend). |

---

## 4. Script Khởi Tạo Supabase (SQL Editor)

Chạy đoạn SQL sau trong **Supabase Dashboard -> SQL Editor** để tạo bảng lưu kết quả quét và phê duyệt SecOps:

```sql
CREATE TABLE IF NOT EXISTS public.scan_cases (
    case_id TEXT PRIMARY KEY,
    input_url TEXT NOT NULL,
    final_url TEXT,
    source TEXT NOT NULL DEFAULT 'QUICK_CHECK',
    verdict TEXT NOT NULL CHECK (verdict IN ('IMPOSTOR_SUSPECTED', 'ABSTAIN_NEEDS_REVIEW', 'BENIGN')),
    risk_score DOUBLE PRECISION NOT NULL,
    calibrated_prob DOUBLE PRECISION NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'PENDING' CHECK (review_status IN ('PENDING', 'CONFIRMED_IMPOSTOR', 'MARKED_BENIGN', 'FOLLOW_UP')),
    analyst_note TEXT DEFAULT '',
    reviewed_by TEXT,
    reviewed_at TIMESTAMPTZ,
    sha256_hash TEXT NOT NULL,
    payload JSONB NOT NULL,
    scanned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '15 minutes')
);

CREATE INDEX IF NOT EXISTS idx_scan_cases_input_url ON public.scan_cases (input_url);
CREATE INDEX IF NOT EXISTS idx_scan_cases_verdict_scanned_at ON public.scan_cases (verdict, scanned_at DESC);
```

Sau đó vào **Storage -> New Bucket** tạo bucket tên **`scan-screenshots`** với chế độ **Public bucket = ON** để Frontend hiển thị được ảnh chụp màn hình `1280x720` kèm Bounding Box.

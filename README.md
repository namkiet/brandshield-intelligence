# 🛡️ BrandShield Intelligence — MoMo Tech Contest 2026

Hệ thống **Chống giả mạo thương hiệu & lừa đảo trực tuyến trước giao dịch (Pre-transaction Anti-Phishing & Brand Impersonation)** sử dụng AI đa phương thức (Lexical Baseline + Visual Brand Matching ONNX + DOM Credential Intention LightGBM) kèm cơ chế **Abstain** giảm *False Takedown Risk* và gói bằng chứng chuẩn hóa có mã toàn vẹn `SHA-256`.

---

## 1. Cấu Trúc Monorepo

```text
Momo-Tech-Contest/
├── shared/
│   ├── api_contract.json        # Hợp đồng dữ liệu JSON chuẩn + Mock data (Single Source of Truth)
│   └── API_CONTRACT.md          # Tài liệu đặc tả chi tiết 5 endpoints & 3 tầng AI
├── frontend/                    # Next.js 15 + Tailwind + shadcn/ui (Vercel Free) — Kiệt
├── backend/                     # FastAPI + Playwright + ONNX + LightGBM (HF Spaces 16GB) — Nam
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
| **1. Vercel (Hobby Free)** | Host Next.js Frontend | Kết nối repo GitHub `namkiet/brandshield-intelligence`, chọn **Root Directory** = `frontend`, thêm biến môi trường từ `frontend/.env.example`. *(Nhớ tắt Auto-Deploy trước khi nộp bài `03/12`)* |
| **2. Hugging Face Spaces** | Host Backend Docker (2 vCPU, 16GB RAM) | Tạo Space mới -> SDK **Docker** -> Template **Blank** -> Port `7860` -> Thêm Secrets (`GEMINI_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `ALLOWED_ORIGINS`). |
| **3. Supabase (Free Tier)** | PostgreSQL + Storage ảnh chụp (`1GB`) | Tạo Project mới -> Chạy script SQL bên dưới trong **SQL Editor** -> Tạo Storage Bucket **Public** tên `scan-screenshots` -> Lấy `URL`, `ANON_KEY`, `SERVICE_ROLE_KEY`. |
| **4. Google AI Studio** | Gemini 2.5 Flash Free (`P6`) | Truy cập `aistudio.google.com` -> Tạo API Key -> Lưu vào `GEMINI_API_KEY` ở Backend Secrets (tuyệt đối không đặt ở Frontend). |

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

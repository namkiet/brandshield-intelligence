# Frontend — BrandShield Intelligence (Kiệt)

Web Application bằng **Next.js 15 (App Router) + TypeScript + Tailwind CSS + shadcn/ui + Recharts**, triển khai trên **Vercel (Hobby Free)**.

## 3 Màn hình chính
1. **Quick Check** (`/`): Cổng kiểm tra nhanh URL + 8 nút *Quick Sample Pills* (1-Click Demo).
2. **SecOps Triage Dashboard** (`/cases`, `/cases/[id]`): Hàng đợi cảnh báo, so sánh **Side-by-Side** với lớp phủ **Bounding Box** (`logo_bbox`, `form_bbox`), phê duyệt *Human-in-the-Loop* và xuất **Evidence Pack (PDF/JSON)**.
3. **Benchmark Lab** (`/benchmark`): Trực quan hóa đối sánh Baseline vs. BrandShield AI và danh sách Failure Cases.

## Chế độ Mock-First
Đặt `NEXT_PUBLIC_USE_MOCK=true` trong `.env.local` để sử dụng trực tiếp dữ liệu mẫu trong `../shared/api_contract.json`.
Xem chi tiết đặc tả API tại [../shared/API_CONTRACT.md](../shared/API_CONTRACT.md).

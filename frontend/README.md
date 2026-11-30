# Frontend — BrandShield Intelligence (Kiệt)

Web Application bằng **Next.js 15 (App Router) + TypeScript + Tailwind CSS + shadcn/ui + Recharts**, triển khai trên **Vercel (Hobby Free)**, định vị là **AI Brand Protection & SecOps Workspace** cho hệ sinh thái MoMo.

## 3 Màn hình theo thứ tự ưu tiên
1. **SecOps Triage Workspace (`/cases`, `/cases/[id]`) — Primary Workspace:** Hàng đợi cảnh báo ưu tiên từ các nguồn (`CT_LOGS`, `CSKH_REPORT`, `QR_GATEWAY`, `THREAT_INTEL`, `QUICK_CHECK`), nút **Simulate CT Logs / CSKH Feed**, so sánh **Side-by-Side** với lớp phủ **Bounding Box** (`logo_bbox`, `form_bbox`), phê duyệt *Human-in-the-Loop* (`Xác nhận giả mạo` / `Không phải mạo danh` / `Theo dõi thêm`) và xuất **Evidence Pack (PDF/JSON + SHA-256)** phục vụ chặn nội bộ, nạp IOC cho Anti-Fraud & gửi Takedown.
2. **On-Demand Scan / Report (`/`) — Secondary Tool:** Cổng tra cứu đơn lẻ cho chuyên viên SecOps/CSKH & 8 nút *Quick Sample Pills* cho Ban Giám Khảo dùng thử trong 90 giây. Kết quả `BENIGN` hiển thị là *"Chưa phát hiện dấu hiệu giả mạo thương hiệu"* kèm disclaimer ngắn.
3. **Benchmark Lab (`/benchmark`) — Validation:** Trực quan hóa đối sánh Baseline vs. BrandShield AI trên `GroupKFold` + lát cắt VN Fintech Hard Negatives và danh sách Failure Cases.

## Chế độ Mock-First
Đặt `NEXT_PUBLIC_USE_MOCK=true` trong `.env.local` để sử dụng trực tiếp dữ liệu mẫu trong `../shared/api_contract.json`.
Xem chi tiết đặc tả API tại [../shared/API_CONTRACT.md](../shared/API_CONTRACT.md).

## Live API mode

The live `/cases` queue requests 50 cases per page and uses the response's
`total`, `limit`, and `offset` for navigation. Verdict and review-status filters
run on the API and reset to the first page. Source and text filters apply only
to the current API page. The verdict chart uses global `summary_counts`; source
and review charts describe the current API page before local filtering. Errors
do not display zero-valued summary charts as if the queue had loaded.

The backend declares `GET /api/v1/cases` (default limit 50, maximum 100) and
`PATCH /api/v1/cases/{case_id}/review`, but no GET-by-ID endpoint. A direct
`/cases/[id]` link missing from the loaded cache walks unfiltered API pages until
the case is found or the API total is exhausted. Failed requests display a
retryable load error rather than a missing-case result. The detail switcher
counts only loaded cases; the navigation badge is hidden in live mode because
the provider cache is not a global total. Offset pagination follows the backend's newest-first
order; concurrent inserts/deletes can shift results between requests.

Run `node --test tests/*.test.mjs`, `npm run typecheck`, and `npm run build` to check the frontend.
Pagination regressions exercise the actual API module and component state,
including cases beyond the first 100, filter changes, retries, and cancellation.

Đặt `NEXT_PUBLIC_USE_MOCK=false` và cấu hình `NEXT_PUBLIC_API_BASE_URL` để tải hàng đợi hồ sơ, quét URL và lấy báo cáo Benchmark Lab từ backend. Nếu API hoặc benchmark artifact chưa sẵn sàng, giao diện hiển thị lỗi/trạng thái chưa sẵn sàng thay vì dùng dữ liệu mẫu như số liệu đã đo.

# Developer Onboarding Guide — Hướng dẫn Bắt đầu cho Kỹ sư

Chào mừng bạn tham gia xây dựng **BrandShield Sentinel MVP**. Bạn **không cần đọc lại lịch sử nghiên cứu cũ** — toàn bộ quyết định đã được chốt trong repository này.

## 5 Bước đầu tiên trong ngày 1 (60 phút)
1. **Hiểu kiến trúc & ranh giới trạng thái:** Đọc [docs/technical/01_SYSTEM_ARCHITECTURE.md](../technical/01_SYSTEM_ARCHITECTURE.md) và [docs/technical/03_MODULE_SPECIFICATIONS.md](../technical/03_MODULE_SPECIFICATIONS.md).
2. **Hiểu các quyết định không được làm lại (ADRs):** Đọc [docs/technical/11_ENGINEERING_DECISIONS.md](../technical/11_ENGINEERING_DECISIONS.md) (đặc biệt ADR-002 về bias PhiUSIIL, ADR-004 loại bỏ `ID-28`, ADR-005 bắt buộc Benign Blocklist).
3. **Xem Schema thực tế vs đề xuất:** Đọc [schemas/README.md](../../schemas/README.md), [schemas/database/proposed_schema.sql](../../schemas/database/proposed_schema.sql) và [schemas/api/proposed_openapi.yaml](../../schemas/api/proposed_openapi.yaml).
4. **Chạy thử prototype & QA cục bộ:**
   ```bash
   python scripts/qa_check.py
   python scripts/run_dataset_validation.py
   python scripts/run_phase2_ablation_pareto.py
   ```
5. **Nhận Task ưu tiên #1:** Mở [docs/handoff/IMPLEMENTATION_BACKLOG.md](IMPLEMENTATION_BACKLOG.md) và bắt đầu từ `BS-01` (`EXP-P2-03`: Monthly Retrain + Delayed ACI verification) và `BS-02` (FastAPI + PostgreSQL scaffold).

# 10. Bảo mật & Quyền riêng tư (Security and Privacy)

## Nguyên tắc cốt lõi: Mọi URL & HTML bên ngoài đều là Untrusted Content
1. **Phân tích tĩnh hoàn toàn (Zero JS Execution):** Module `M2`, `M3`, `M4A` chỉ đọc chuỗi HTML bằng bộ phân tích tĩnh có giới hạn kích thước (`<= 80KB`). Không chạy JavaScript hay nhị phân từ trang phishing.
2. **Chống SSRF khi tải HTML (`M2` Fetcher):** Chặn mọi dải IP nội bộ (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `127.0.0.0/8`, `169.254.0.0/16`), kiểm tra lại IP đích sau mỗi bước HTTP redirect, giới hạn tối đa 3 lần redirect.
3. **Không dùng paid LLM API bên ngoài:** Loại bỏ hoàn toàn rủi ro rò rỉ dữ liệu khách hàng/URL nhạy cảm sang máy chủ LLM bên thứ ba (rất quan trọng với ngân hàng Việt Nam).
4. **Cổng phê duyệt con người (Human 1-Click Gate):** Tránh trách nhiệm pháp lý do gửi nhầm yêu cầu gỡ bỏ tới website hợp pháp khi có False Positive.
5. **Quyền riêng tư (GDPR / Nghị định 13/2023/NĐ-CP):** Không thu thập thông tin cá nhân (PII) của người dùng cuối; không điền form hay gửi thông tin đăng nhập giả lên trang lừa đảo.

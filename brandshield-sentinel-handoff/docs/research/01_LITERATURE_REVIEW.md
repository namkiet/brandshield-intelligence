# 01. Tổng quan Tài liệu Học thuật (Literature Review)

Dự án đã khảo sát **33 bài báo peer-reviewed** trong Giai đoạn I và **25 trích dẫn kiểm toán chuyên sâu** trong Giai đoạn II (tập trung USENIX Security, IEEE S&P, ACM CCS, NDSS, NeurIPS, ICML, SIGKDD từ 2019–2026).

| Trụ cột nghiên cứu | Các công trình tiêu biểu | Phát hiện cốt lõi | Liên hệ với BrandShield |
| :--- | :--- | :--- | :--- |
| **1. Cascading & Selective Deferral** | Jitkrittum et al. (NeurIPS '23); *C3PO* (NeurIPS '25); *MIDAS* (Computers & Security '25) | Phân tầng mô hình nhẹ → nặng giúp giảm mạnh chi phí inference mà vẫn giữ chất lượng tương đương. | Nền tảng cho kiến trúc 2 tầng `M1 -> M2`. |
| **2. Drift & Adaptive Conformal Inference** | Gibbs & Candès (NeurIPS '21, JMLR '24); Zaffran et al. (ICML '22); *TRANSCENDENT* (IEEE S&P '22); *CADE* (USENIX Sec '21) | Conformal tĩnh sụp đổ khi phân phối trôi; Online ACI tự thích nghi ngưỡng lỗi `alpha_t` theo thời gian. | Giải quyết trực tiếp độ trôi 2024→2025 đã thấy ở `EXP-01` & `EXP-P2-01`. |
| **3. Kit Clustering & Takedown** | *PhishFarm* (IEEE S&P '19); *Sunrise to Sunset* (USENIX Sec '20); *MANTIS* (IEEE S&P '25); *SCAMMAGNIFIER* (NDSS '25) | Tội phạm tái sử dụng mạnh bộ công cụ Phishing Kit trên nhiều tên miền xoay vòng. | Nền tảng cho `M3` SimHash Kit Clustering & batch takedown. |
| **4. Reference-Based Brand Attribution** | *Phishpedia* (USENIX '21); *PhishIntention* (USENIX '22); *KnowPhish* (USENIX '24); *PhishLLM* (USENIX '24); *PhishLang* (NDSS '26) | So khớp thương hiệu giúp phát hiện 0-day nhưng các phương pháp gốc đòi hỏi GPU hoặc paid VLM/LLM đắt đỏ. | BrandShield chuyển thể sang CPU Zero-Shot (`M4A`) không dùng LLM. |
| **5. Cloaking & Evasion** | *CrawlPhish* (IEEE S&P '21); *PhishDecloaker* (USENIX '24); *Doubly Dangerous* (USENIX '25) | Trang cloaking bằng JS/CAPTCHA đánh lừa crawler tĩnh. | Xác định rõ giới hạn của `M2` HTML tĩnh và định hướng Tầng 2.5 ở v2. |

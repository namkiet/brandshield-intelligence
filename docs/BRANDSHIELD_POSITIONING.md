# 🛡️ BrandShield Intelligence — Bản Định Vị Thương Hiệu, Phạm Vi & Giải Đáp 12 Phản Biện

> **Tuyên ngôn định vị cốt lõi (1 câu):**
> **BrandShield Intelligence** là **Không gian làm việc AI Bảo vệ Thương hiệu (AI Brand Protection & SecOps Workspace)** dành cho đội ngũ An ninh mạng / Chống gian lận của MoMo — giúp chủ động phát hiện sớm website mạo danh trong hệ sinh thái MoMo, đóng gói bằng chứng toàn vẹn `SHA-256` kèm cơ chế `Abstain` tránh chặn nhầm, và chuyển hóa kết quả AI thành hành động gỡ trang (Takedown) & bổ trợ dữ liệu cho lớp Anti-Fraud hiện có.

---

## 1. Giới Thiệu — Chống Hiểu Lầm Ngay Từ Đầu

Để tránh mọi hiểu nhầm rằng đây là một ứng dụng B2C bắt người dùng copy-paste URL hay một công cụ theo dõi trình duyệt ngoài, BrandShield Intelligence khóa chặt 4 ranh giới sau:

| Trục định vị | ✅ KHẲNG ĐỊNH (Chúng tôi LÀM / NHẮM ĐẾN) | ❌ LOẠI TRỪ (Chúng tôi KHÔNG LÀM / KHÔNG NHẮM ĐẾN) |
| :--- | :--- | :--- |
| **Nhắm đến ai?** | **Primary (Chính):** Đội ngũ **SecOps, Brand Protection, Fraud Analyst và CSKH tuyến 2** tại MoMo (đúng chủ đề *"Imagine the Future Workspace"*).<br>**Secondary (Phụ):** Người dùng/Merchant chỉ tương tác gián tiếp thông qua kênh **Báo cáo lừa đảo / Quét nhanh đơn lẻ** (`On-Demand Scan / Report`) — không phải người vận hành chính. | **Không nhắm đến người tiêu dùng cuối như một công cụ tự bảo vệ B2C** (không trông chờ khách hàng đang mua sắm/vội vàng phải nhớ mở MoMo, copy-paste URL để tự kiểm tra trước khi bấm link). |
| **Làm việc gì?** | **Bảo vệ mặt tiền thương hiệu số của MoMo ở tầng trước giao dịch (Upstream / Pre-Transaction):**<br>1. Chủ động săn tìm & tiếp nhận URL nghi mạo danh từ các nguồn hợp pháp (`CT_LOGS`, `CSKH_REPORT`, `QR_GATEWAY`, `THREAT_INTEL`, `QUICK_CHECK`).<br>2. Chụp giao diện trong Sandbox cô lập + chạy AI 3 tầng (*Lexical + Visual Logo (SigLIP 2) + DOM Credential Intention*) để bắt cả trang giả **zero-day** chưa có trong blacklist.<br>3. Tách riêng vùng mập mờ qua **Abstain Gate** để không chặn nhầm đối tác/báo chí.<br>4. Cho chuyên viên duyệt 1-click (**Human-in-the-Loop**) và xuất **Evidence Pack (`PDF/JSON + SHA-256`)** để kích hoạt quy trình hạ trang & nuôi ngược lớp Anti-Fraud. | **Không làm các việc bất khả thi hoặc trùng lặp:**<br>1. **Không** đọc SMS, Zalo, Messenger hay theo dõi lịch sử duyệt web của ứng dụng/trình duyệt ngoài trên iOS/Android.<br>2. **Không** thay thế hệ thống Anti-Fraud giao dịch/tài khoản/thiết bị hiện có của MoMo.<br>3. **Không** tự động khóa tài khoản, tự động chặn thanh toán merchant hay tự động gửi yêu cầu pháp lý khi chưa có chuyên viên xác nhận.<br>4. **Không** bảo chứng *"Website này an toàn tuyệt đối"*. |

---

## 2. Phát Hiện Domain Xấu Xong Thì Làm Gì Tiếp Theo? (Actionable Response Playbook)

**BrandShield tuyệt đối không phải công cụ "phát hiện xong rồi để đó trên dashboard".**
Vì MoMo không có quyền tự xóa website của kẻ gian trên internet và cũng không được đọc tin nhắn SMS/Zalo trên điện thoại khách hàng, giá trị thực chiến của BrandShield nằm ở việc **biến kết quả AI thành hồ sơ bằng chứng chuẩn hóa (`Evidence Pack + SHA-256`) ngay sau khi chuyên viên SecOps bấm `Confirm Impostor`**, từ đó kích hoạt **4 hành động cụ thể**:

1. **Chặn ngay tại các điểm chạm trong hệ sinh thái MoMo:**
   - Sau khi chuyên viên SecOps bấm **Confirm (1-click)** đưa domain vào Blocklist nội bộ (không để AI tự chặn mù tránh False Positive), mọi lượt truy cập đi qua các điểm chạm MoMo kiểm soát — như **quét mã QR (`Quishing`) bằng camera MoMo, mở link trong WebView/Mini App hoặc luồng chuyển hướng đối tác** — sẽ được chặn hiển thị ngay lập tức.
   - Cơ chế này vừa bảo vệ trực tiếp người dùng, vừa tạo động lực và niềm tin để khách hàng ưu tiên thao tác, quét mã và giao dịch an toàn bên trong hệ sinh thái MoMo.

2. **Bổ trợ thượng nguồn & nuôi ngược dữ liệu cho hệ thống Anti-Fraud hiện có:**
   - **Vị trí chính xác bên cạnh Anti-Fraud MoMo:** Hệ thống Anti-Fraud hiện tại (Graph Network, chấm điểm rủi ro giao dịch, tạo khoảng dừng và chặn thiết bị mất an toàn) bảo vệ cực tốt **bên trong ứng dụng và dòng tiền**, nhưng đứng sau thời điểm nạn nhân bị lừa nhập OTP/mật khẩu ở trang web ngoài. BrandShield đứng **ngay phía trước ở tầng thượng nguồn (Upstream Brand Protection)** để bịt đúng điểm mù mặt tiền web giả mạo đó.
   - Khi xác nhận một trang giả mạo, BrandShield trích xuất các **IOC (domain, số điện thoại, tài khoản nhận tiền/mã QR nhúng trên trang giả và mẫu kịch bản đánh cắp OTP/PayLater)** nạp ngược vào Graph Network và lớp Anti-Fraud hiện có — giúp hệ thống sớm gắn nhãn tài khoản nhận rủi ro, kích hoạt khoảng dừng giao dịch và siết giám sát **chống chiếm đoạt tài khoản (ATO)** cho các nạn nhân có nguy cơ.

3. **Dùng Evidence Pack (`SHA-256`) để gỡ trang (Takedown) & kích hoạt chặn trên trình duyệt ngoài:**
   - Thay vì mất 15–20 phút gom ảnh, kiểm tra TLS/DNS và viết báo cáo thủ công, chuyên viên xuất **Evidence Pack (`PDF/JSON` kèm ảnh chụp Bounding Box, chuỗi redirect/TLS và mã toàn vẹn `SHA-256`)** chỉ trong 1 click để gửi song song 2 hướng:
     - **Đẩy lên Google Safe Browsing / Microsoft SmartScreen & VNCERT / nhà mạng:** Giúp **chính trình duyệt ngoài (Chrome, Safari, Zalo in-app browser)** tự bật màn hình cảnh báo đỏ hoặc chặn kết nối nhanh nhất có thể — giải quyết kịch bản nạn nhân bấm link từ SMS/Zalo mà MoMo không cần đọc tin nhắn hay theo dõi trình duyệt ngoài.
     - **Gửi Abuse / Takedown Request tới Registrar, Hosting, Cloudflare:** Rút ngắn thời gian sống của trang giả, làm website sập hẳn trước khi kẻ gian kịp phát tán diện rộng.

4. **Kích hoạt cảnh báo truyền thông sớm khi phát hiện chiến dịch lừa đảo lớn:**
   - Nếu hàng đợi SecOps ghi nhận chiến dịch giả mạo quy mô lớn hoặc thủ đoạn mới (như giả mạo nâng hạn mức PayLater, xác thực sinh trắc học ngân hàng liên kết, nhận quà tri ân), đội Brand Protection chuyển ngay ảnh chụp giao diện giả và dấu hiệu nhận diện từ Evidence Pack cho đội **Truyền thông & CSKH** để phát cảnh báo sớm (push notification, thông báo ngay trong app MoMo, bài đăng cảnh báo trên Facebook/Zalo chính thức của MoMo) giúp cộng đồng chủ động phòng tránh.

---

## 3. Phạm Vi Dự Án: In-Scope & Out-of-Scope

### ✅ In-Scope (Cam kết xây dựng & chịu trách nhiệm)

1. **Phạm vi thương hiệu — Ecosystem Lock (Chỉ hệ sinh thái MoMo):**
   - Thương hiệu **MoMo** và các sản phẩm cốt lõi (Ví Trả Sau / PayLater, Túi Thần Tài, MoMo Business).
   - **Ngân hàng & đối tác liên kết thanh toán trực tiếp** với MoMo (ví dụ kịch bản sinh trắc học ngân hàng liên kết — nơi rủi ro lộ thông tin ảnh hưởng trực tiếp tới tài khoản ví và niềm tin hệ sinh thái MoMo).
2. **Các nguồn tiếp nhận URL hợp pháp (enum `source` trong [API_CONTRACT.md](../shared/API_CONTRACT.md)):**
   - `CT_LOGS`: Luồng phát hiện chủ động từ Certificate Transparency / Lookalike Watchlist.
   - `CSKH_REPORT`: Hàng đợi Báo cáo lừa đảo (`Scam Report`) từ người dùng và ticket CSKH chuyển lên.
   - `QR_GATEWAY`: URL giải mã từ mã QR thanh toán quét bằng camera MoMo (`Quishing`), URL `redirectUrl`/`ipnUrl` đối tác.
   - `THREAT_INTEL`: Nguồn tình báo mở / chia sẻ liên ngành (VNCERT, PhishTank, OpenPhish).
   - `QUICK_CHECK`: **Tab phụ — `On-Demand Scan / Report`**, công cụ tra cứu đơn lẻ cho chuyên viên SecOps/CSKH khi nhận 1 link lạ (đồng thời là cổng live demo để Ban Giám Khảo tự kiểm thử 8 mẫu trong 90 giây). *Đây là tiện ích phụ, không phải hành trình chính của người dùng cuối.*
3. **Lõi AI 3 tầng + Cổng Abstain (chạy trên CPU):**
   - Tầng 1: Lexical & Domain Baseline (`tldextract`, homograph, typosquatting, Partner Allowlist).
   - Tầng 2: Visual Brand Matching (`PyTorch/Transformers CPU`, xuất tọa độ `logo_bbox` chuẩn hóa `0..1`, chú trọng logo tại vùng nhận diện chính).
   - Tầng 3: DOM Credential Intention (`LightGBM`, phân biệt form thu thập tài chính rủi ro cao như OTP/PIN 6 số, CCCD, PayLater với trang báo chí hoặc form đăng nhập shop thông thường). Tầng 3 cũng **gắn cờ yêu cầu sinh trắc học/eKYC/selfie/Face ID** như một tín hiệu intention rủi ro cao, dựa trên text và nút trong DOM.
   - Cổng `ABSTAIN_NEEDS_REVIEW` cho ca mập mờ / chặn bot `403` / ảnh trắng.
4. **An toàn, Quyền riêng tư & Kiểm toán (Security & Governance):**
   - Safe Sandbox (`Playwright` stateless, không cookie, chặn download) + **SSRF Guard** chặn IP nội bộ/cloud metadata.
   - **URL Query Sanitization:** Tách/hash toàn bộ query parameters & fragment nhạy cảm (như `?phone=`, `?token=`, `?otp=`) trước khi lưu DB hoặc gửi LLM (tuân thủ Nghị định 13/2023/NĐ-CP).
   - **Human-in-the-Loop & Audit Trail:** LLM chỉ tóm tắt có dẫn chứng (`<untrusted_page_text>` chống Prompt Injection), bị khóa quyền ghi đè `verdict`; mọi quyết định có người duyệt (`reviewed_by`, `analyst_note`, `reviewed_at`) và mã toàn vẹn `SHA-256`.
5. **Kiểm chứng thực nghiệm trung thực:**
   - Đánh giá đối sánh Baseline vs. Multimodal trên `GroupKFold` (tách theo `domain_group`/chiến dịch chống leakage), có lát cắt tiếng Việt + Hard Negatives và công khai 3–4 `Failure Cases` thực tế.

### ❌ Out-of-Scope (Tuyệt đối không làm & không tuyên bố)

1. **Không** giám sát trình duyệt, đọc SMS, Zalo, Messenger hay lưu lượng mạng của ứng dụng bên thứ ba trên thiết bị người dùng.
2. **Không** định vị là sản phẩm B2C bắt khách hàng tự dán link mỗi lần thanh toán.
3. **Không** mở rộng sang thương hiệu ngoài hệ sinh thái MoMo (sàn TMĐT độc lập, du lịch, giao hàng, dịch vụ công đại trà...).
4. **Không** tự động khóa tài khoản, tự động chặn giao dịch thanh toán của merchant hoặc tự gửi yêu cầu gỡ trang khi chưa có chuyên viên phê duyệt.
5. **Không** hiển thị nhãn khẳng định *"An toàn tuyệt đối"* — với kết luận `BENIGN`, giao diện chỉ hiển thị **"Chưa phát hiện dấu hiệu giả mạo thương hiệu" (`No Brand Impersonation Signal`)**.
6. **Không** truy cập hay dùng dữ liệu giao dịch nội bộ thật của MoMo trong bản MVP thi đấu; toàn bộ bản demo vận hành trên 8 trang mock hợp pháp (gắn nhãn mô phỏng, khóa submit form) và dữ liệu công khai có khai báo giấy phép.
7. **Không** xác minh tính thật của ảnh/video, **không** phát hiện deepfake, liveness hay media authenticity; **không** bật camera/micro, không thu thập khuôn mặt hay dữ liệu sinh trắc học. BrandShield chỉ phát hiện **yêu cầu** sinh trắc học/eKYC/selfie/Face ID như một tín hiệu social-engineering và chuyển chuyên viên xác minh. Mọi tuyên bố “chống deepfake” hoặc “xác thực khuôn mặt” đều nằm ngoài phạm vi sản phẩm.

---

## 4. Giải Đáp 12 Câu Hỏi Phản Biện Từ Các Khối Nghiệp Vụ MoMo

> Dùng bảng dưới đây làm **Cheat Sheet cho vòng Q&A Chung kết** và làm căn cứ viết Slide 03, 04, 07, 08, 09. Mỗi câu trả lời tuân theo nguyên tắc: **thừa nhận ranh giới thực tế -> chỉ rõ cơ chế giải quyết trong BrandShield -> chốt giá trị tăng thêm**.

| # | Bộ phận & Câu phản biện | Câu trả lời sắc gọn (Chuẩn Slide & Q&A) |
| :--- | :--- | :--- |
| **1** | **UX Research:** Người dùng đang vội không bao giờ nhớ copy URL dán vào MoMo để check. | **Đồng ý hoàn toàn.** BrandShield được định vị là **SecOps Brand Protection Workspace**, không phụ thuộc vào hành vi tự check của người dùng cuối. Đầu vào chính là luồng tự động (`CT_LOGS`, `CSKH_REPORT`, `QR_GATEWAY`). Tab `On-Demand Scan` chỉ là công cụ phụ cho chuyên viên CSKH/SecOps và để BGK tự thử nghiệm sản phẩm. |
| **2** | **Product / Journey:** Nạn nhân bị lừa trên Zalo/SMS ngoài MoMo, cảnh báo lúc chuyển tiền là quá muộn. | BrandShield **không** đợi tới màn hình chuyển tiền. Hệ thống đứng ở **tầng hạ tầng trước giao dịch**: phát hiện web giả từ lúc mới cấp chứng chỉ SSL (`CT_LOGS`) hoặc từ ca báo cáo đầu tiên (`CSKH_REPORT`), tạo Evidence Pack để đẩy Takedown & Safe Browsing/VNCERT nhằm **triệt hạ trang giả trước khi nó kịp lừa số đông**, đồng thời nạp IOC cho Anti-Fraud chặn ATO. |
| **3** | **Fraud & Risk:** Trùng với năng lực Anti-Fraud MoMo 2026 (cảnh báo TK nhận, khoảng dừng, chặn thiết bị). | **Không trùng, mà bổ trợ phía thượng nguồn (Upstream).** Anti-Fraud hiện tại bảo vệ **trong app & dòng tiền** (tài khoản, thiết bị, hành vi chuyển tiền). BrandShield xử lý điểm mù **mặt tiền web giả bên ngoài** đánh cắp OTP/PIN/CCCD trước khi có giao dịch, và cung cấp vòng phản hồi (IOC + mẫu chiến dịch) nuôi ngược lại Graph Network hiện có. |
| **4** | **Mobile Eng / Platform:** iOS/Android không cho MoMo đọc trang web người dùng mở ở app khác. | **Chúng tôi tôn trọng tuyệt đối OS Sandbox và không đọc trình duyệt/app ngoài.** BrandShield chỉ tiếp nhận URL từ nguồn công khai chủ động (`CT_LOGS`), link người dùng/CSKH chủ động gửi qua `CSKH_REPORT`, và URL nằm trong điểm chạm chính chủ MoMo (`QR_GATEWAY`). Chặn ở trình duyệt ngoài được thực hiện gián tiếp qua **Google Safe Browsing / VNCERT / Takedown**. |
| **5** | **Payment / UX:** Cảnh báo sai ở merchant/báo chí có logo MoMo sẽ làm rớt tỷ lệ thanh toán. | Chống False Positive bằng **4 lớp khóa**: (1) Partner Allowlist động của MoMo, (2) Tầng 2 chú trọng logo ở vùng nhận diện chính (tránh bắt nhầm icon thanh toán ở footer), (3) Tầng 3 chỉ kết tội cứng khi có form thu thập tài chính rủi ro cao (OTP/PIN/CCCD), và (4) **Abstain Gate + không auto-block** — đẩy ca mập mờ sang chuyên viên duyệt nên **không làm rớt conversion thanh toán hợp lệ**. |
| **6** | **Threat Intel / Security:** Chỉ quét URL đã biết / blacklist thì phát hiện quá muộn (sau 24h đầu). | Kiến trúc phễu 2 pha giúp bắt **zero-hour**: Pha 1 quét luồng `CT_LOGS` / domain mới cấp SSL bằng Tầng 1 siêu nhẹ; Pha 2 chạy Visual + DOM AI bắt cả trang giả **không dùng từ khóa thương hiệu và chưa có trong bất kỳ blacklist nào** (chứng minh trực tiếp bằng Ca 1 trong [api_contract.json](../shared/api_contract.json): Baseline chấm `0.22` bỏ sót, BrandShield bắt `95.4`). |
| **7** | **AI / MLOps:** Dataset quốc tế + leakage khiến model ảo, kém trên web lừa đảo tiếng Việt. | **Không báo cáo Accuracy trên Kaggle.** Đánh giá bằng `GroupKFold` tách chặt theo `domain_group`/chiến dịch (không để cùng template/domain lọt giữa train & test), báo cáo tách riêng **lát cắt VN Fintech + Hard Negatives** (báo chí, merchant VN), tập trung vào `Precision@K` và `False Takedown Risk`, đồng thời công khai 3–4 **Failure Cases** thật (như cloaking, CAPTCHA, trang chỉ toàn ảnh). |
| **8** | **Strategy / BD:** Mở rộng đa thương hiệu (TMĐT, du lịch, dịch vụ công) quá rộng và tốn kém. | **Đã khóa phạm vi (MoMo Ecosystem Only):** Chỉ bảo vệ thương hiệu MoMo, sản phẩm con (PayLater) và các ngân hàng/đối tác liên kết thanh toán trực tiếp của MoMo — nơi mọi vụ giả mạo đều gây thiệt hại trực tiếp tới tài khoản ví, chi phí CSKH và uy tín MoMo. Loại bỏ hoàn toàn TMĐT/du lịch/dịch vụ công ngoài hệ sinh thái. |
| **9** | **Tech Investment:** Trùng với Google Cloud Web Risk Brand Phishing Protection — sao không mua? | Chọn **kiến trúc lai (Hybrid / Defense-in-Depth)** chứ không tự đối đầu với Google: dùng Web Risk làm **Tầng 0** cho threat toàn cầu đã biết; BrandShield lấp khoảng trống mà giải pháp ngoại yếu hoặc không có dữ liệu: **bối cảnh fintech VN** (PayLater, CCCD, OTP 6 ô), đối chiếu **Allowlist đối tác nội bộ MoMo**, giữ dữ liệu báo cáo trong biên giới kiểm soát, và xuất **Evidence Pack `SHA-256`** phục vụ SecOps/VNCERT. |
| **10** | **Privacy / Legal / Sec:** URL chứa token/PII (NĐ 13/2023) và crawl web độc gây rủi ro hệ thống. | **(1) Privacy-by-Design:** Không đọc tin nhắn cá nhân; chạy **URL Query Sanitization** loại bỏ/hash query parameters chứa SĐT/token trước khi lưu DB hay gửi LLM. **(2) Sandbox Isolation:** Playwright chạy stateless, không cookie/session người dùng, tắt download, chặn media nặng, giới hạn timeout và có **SSRF Guard** chặn toàn bộ dải IP nội bộ & cloud metadata. |
| **11** | **Ops / CS / Legal:** Ai chịu trách nhiệm khi AI sai? Dễ hiểu nhầm giữa "chưa thấy nguy" và "an toàn". | **Phân định trách nhiệm rõ:** AI chỉ hỗ trợ phân loại và tạo bằng chứng; **chuyên viên SecOps chịu trách nhiệm quyết định cuối** qua luồng phê duyệt có audit trail (`reviewed_by`, `analyst_note`, `SHA-256`) và LLM bị cấm ghi đè `verdict`. Nhãn `BENIGN` luôn hiển thị là **"Chưa phát hiện dấu hiệu giả mạo thương hiệu"**, tuyệt đối không ghi "An toàn tuyệt đối". |
| **12** | **Finance / Head of Product:** Số 6.000 tỷ lừa đảo cả nước không phải ROI của BrandShield. | **Không dùng số liệu vĩ mô cả nước làm doanh thu/tiết kiệm.** Tính theo **Operational Efficiency & Break-even Threshold**: tự động hóa thu thập ảnh/TLS/DOM & soạn biên bản giúp rút thời gian điều tra từ `~15–20 phút/ca` xuống `~1.5–2 phút` duyệt; chi phí chạy SigLIP 2 trên CPU rất thấp (chỉ vài USD cho hàng chục nghìn URL) -> chỉ cần giảm thời gian sống của vài chiến dịch giả mạo MoMo/tháng + tiết kiệm giờ công SecOps là đã vượt ngưỡng hòa vốn. |

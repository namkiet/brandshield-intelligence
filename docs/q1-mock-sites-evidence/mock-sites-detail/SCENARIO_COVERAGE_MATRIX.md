# Scenario Coverage Matrix — Ma trận Bao phủ Kiểm thử 8 Mock Sites

**Giá trị:** `PRIMARY_TEST` | `SECONDARY_TEST` | `NEGATIVE_CONTROL` | `NOT_APPLICABLE` | `BLOCKED`

| Mock Site | Ground Truth | Kit Group | M1 URL Routing | M2 HTML Classification | M2 Selective Deferral | M3 Same-Kit Clustering | M3 Different-Kit Separation | M3 Benign-Template Protection | M4A Brand Attribution | M4B Evidence Compilation | Human Approval | Missing Evidence Handling |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `MS01` | `PHISH` | `KIT_A` | `PRIMARY_TEST` | `SECONDARY_TEST` | `NOT_APPLICABLE` | `SECONDARY_TEST` | `SECONDARY_TEST` | `NOT_APPLICABLE` | `SECONDARY_TEST` | `BLOCKED` *(PLANNED)* | `SECONDARY_TEST` | `SECONDARY_TEST` *(M1 AUTO)* |
| `MS02` | `PHISH` | `KIT_A` | `SECONDARY_TEST` | `PRIMARY_TEST` | `SECONDARY_TEST` | `PRIMARY_TEST` | `SECONDARY_TEST` | `NOT_APPLICABLE` | `SECONDARY_TEST` | `BLOCKED` *(PLANNED)* | `PRIMARY_TEST` | `NOT_APPLICABLE` |
| `MS03` | `PHISH` | `KIT_A` | `SECONDARY_TEST` | `SECONDARY_TEST` | `NOT_APPLICABLE` | `PRIMARY_TEST` | `SECONDARY_TEST` | `NOT_APPLICABLE` | `PRIMARY_TEST` | `BLOCKED` *(PLANNED)* | `PRIMARY_TEST` | `NOT_APPLICABLE` |
| `MS04` | `PHISH` | `KIT_B` | `PRIMARY_TEST` | `SECONDARY_TEST` | `NOT_APPLICABLE` | `PRIMARY_TEST` | `PRIMARY_TEST` | `NOT_APPLICABLE` | `SECONDARY_TEST` | `BLOCKED` *(PLANNED)* | `SECONDARY_TEST` | `NOT_APPLICABLE` |
| `MS05` | `PHISH` | `KIT_B` | `SECONDARY_TEST` | `SECONDARY_TEST` | `PRIMARY_TEST` | `PRIMARY_TEST` | `PRIMARY_TEST` | `NOT_APPLICABLE` | `PRIMARY_TEST` *(Limitation)* | `BLOCKED` *(PLANNED)* | `PRIMARY_TEST` | `PRIMARY_TEST` |
| `MS06` | `BENIGN` | `NONE` | `NEGATIVE_CONTROL` | `NEGATIVE_CONTROL` | `NEGATIVE_CONTROL` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NEGATIVE_CONTROL` | `NEGATIVE_CONTROL` | `NOT_APPLICABLE` | `NEGATIVE_CONTROL` | `NOT_APPLICABLE` |
| `MS07` | `BENIGN` | `NONE` | `NEGATIVE_CONTROL` | `NEGATIVE_CONTROL` | `NEGATIVE_CONTROL` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NEGATIVE_CONTROL` | `NEGATIVE_CONTROL` | `NOT_APPLICABLE` | `NEGATIVE_CONTROL` | `NOT_APPLICABLE` |
| `MS08` | `BENIGN` | `NONE` | `NEGATIVE_CONTROL` | `NEGATIVE_CONTROL` | `NEGATIVE_CONTROL` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `PRIMARY_TEST` *(Guard)* | `NEGATIVE_CONTROL` | `NOT_APPLICABLE` | `NEGATIVE_CONTROL` | `NOT_APPLICABLE` |

> **Ghi chú trung thực về `M4B`:** Do `M4B` đang ở trạng thái `PLANNED` trong repository (chưa có code triển khai), kiểm thử thực thi `M4B Evidence Compilation` được gắn `BLOCKED` cho đến khi đội phát triển dựng xong backend `M4B`. Trong phạm vi Q1, ta kiểm chứng tính đầy đủ của schema và dữ liệu đầu vào (`D02`).

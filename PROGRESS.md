# PROGRESS — Nhật ký và handoff

**Ngày khởi tạo:** 2026-12-01  
**Trạng thái:** TECHNICAL SPIKE  
**Phase:** P0 đã duyệt, Technical Spike được phép  
**Task đang chạy:** CG-001, CG-002, CG-003 và thử render

## 1. Những gì đã hoàn thành

- Soạn sáu tài liệu Markdown định hướng dự án mới: PRD, ARCHITECTURE, DESIGN, RULES, TASKS, PROGRESS.
- Ghi nhận quyết định của người dùng: xây dựng phần mềm chuyên dụng độc lập, ưu tiên chất lượng từng role và tự động hóa quy trình.
- Ghi nhận yêu cầu sử dụng skill `ui-ux-pro-max` trong Antigravity cho UI.

Phần trên ghi lại mốc khởi tạo. Bằng chứng spike hiện tại nằm ở mục 4 và nhật ký bên dưới.

## 2. Quyết định và giả định hiện tại

| Nội dung | Trạng thái |
|---|---|
| Phần mềm độc lập với Cursor Studio | Người dùng quyết định |
| Ưu tiên chất lượng hơn tự động hóa | Người dùng yêu cầu |
| ui-ux-pro-max cho UI | Người dùng yêu cầu |
| Local-first Windows single-user | Đã duyệt |
| Hybrid role-first + motif + AI tùy chọn | Đề xuất |
| React/TS + Python/FastAPI + SQLite | Đề xuất, chờ spike |
| Desktop shell | Chưa chọn |
| ANI profile | Chưa xác minh |
| Hướng font, màu và icon | Đã duyệt, Design System thuộc Antigravity |

## 3. Blocker / rủi ro

- B-001: Đã đọc validator và chạy harness tách storage. Còn thiếu kiểm chứng upload/import Admin đầy đủ.
- B-002: DWORD 384/9600 đã chạy qua decoder và validator thực. Còn thiếu quan sát playback và alpha Windows.
- B-003: Skill `ui-ux-pro-max` được người dùng thông báo đã cài trong Antigravity, nhưng chưa đọc trực tiếp trong môi trường đó. CG-004 phải xác minh; nếu không tìm thấy, báo rõ.
- B-004: Chưa có baseline asset tham chiếu và visual benchmark, chất lượng art generation chưa chứng minh.
- B-005: Thiếu PyInstaller khả dụng và Rust/MSVC trên PATH cho đóng gói. Chưa thử resvg.

## 4. Test evidence

Internal Decoder và Cursor Studio validator harness pass trên ba ANI. Windows 10 build 19045 nạp được và trả đúng hotspot. Chi tiết và giới hạn xem docs/spikes/results.md.

## 5. Bước tiếp theo

Hoàn tất bước còn thiếu trong spike khi có toolchain và Assessment. Chuyển POC đầy đủ sau khi người dùng đánh giá artifact và ADR.

## 6. Mẫu nhật ký cho các phiên sau

### YYYY-MM-DD — CG-xxx — tiêu đề
- Trạng thái: NOT_STARTED / IN_PROGRESS / BLOCKED / DONE.
- Mục tiêu và scope đã duyệt:
- Thay đổi thực hiện:
- File đã sửa/tạo:
- Quyết định và lý do (ADR nếu cần):
- Command đã chạy và kết quả thực:
- Artifact/fixture và checksum nếu có:
- Lỗi, giới hạn, rủi ro:
- Acceptance criteria đạt/chưa đạt:
- Task tiếp theo và điều kiện:

## 7. Handoff rule

Không xóa lịch sử để che lỗi. Cập nhật trạng thái hiện tại ở đầu, thêm log theo thứ tự thời gian ở cuối. TASKS.md phải khớp trạng thái ở đây. Nếu kết quả chưa được test, ghi rõ. Nếu thiếu quyền hoặc môi trường, báo blocker thay vì bịa kết quả. Không ghi secret hoặc thông tin cá nhân vào log.

## Cập nhật theo phê duyệt Phase 0

Phê duyệt ngày 2026-12-01 cho phép Technical Spike và đọc E:/cursor-studio. Assessment đầy đủ chưa tìm thấy trong workspace hoặc file đính kèm của lượt này. Định hướng UX đã ghi theo bản phê duyệt. Xem docs/handoff và docs/spikes.

## Nhật ký Technical Spike

- CG-001 đã kiểm kê runtime và dependency. Xem docs/spikes/environment.md.
- CG-002 đã đọc hợp đồng validator và đối chiếu mã nguồn tại commit fe2d225e873d7b43788c3aa6d99a86f82a61bee4. Xem docs/spikes/cursor-studio.md.
- CG-003 đã tạo hai fixture và ANI Smoke, thử decoder, Windows API và validator tách storage. Các lệnh, artifact và giới hạn ở docs/spikes/results.md.
- CG-SPIKE-RENDER đã tạo năm mẫu và sheet 1×/4×, kèm sheet 12 frame. Chờ duyệt nghệ thuật và phép so resvg.
- CG-SPIKE-PACKAGING đã chạy Python sidecar tạo JSON. Chưa xây launcher vì toolchain thiếu và pip không tìm thấy PyInstaller từ nguồn khả dụng.
- CG-004 chờ Assessment đầy đủ. Handoff kỹ thuật ở docs/handoff/antigravity.md.
- CG-005 có ADR ứng viên tại docs/adr/001-spike-candidates.md. Chưa chốt stack production.

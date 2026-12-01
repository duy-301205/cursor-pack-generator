# Handoff Antigravity

Nguồn gồm bản phê duyệt 2026-12-01 và FRONTEND_TO_CODEX_SPIKE_HANDOFF.md, đã đọc ngày 2026-12-01. Đã đọc báo cáo đầy đủ tại docs/design/PHASE0_UI_UX_ASSESSMENT.md. Frontend production chờ backend được nghiệm thu và handoff theo Backend First Development. Antigravity sở hữu design system, frontend và shell UX. Codex giữ engine, codec, QC, export và điều phối API.

API production chờ thống nhất các điểm sau.

- Scene draft, revision history, undo/redo và autosave conflict cần xác nhận đơn vị thao tác và thời điểm tạo revision.
- Approval, lock, job state và QC freshness là các trường độc lập. Candidate từ role khóa có thể được xem riêng. Approval và warning acknowledgement cần định danh revision, artifact và rule version.
- Preview tương tác dùng canvas. Backend phát hành artifact thực. Thống nhất cách hiển thị 1× ở DPI khác nhau.
- Decoded playback cần step, physical frame index, delay jiffies và artifact frame. Thời lượng export mặc định không giới hạn timeline editor.
- Asset library cần phân biệt reference và render asset. Kiểm tra thư mục xuất ở native/backend trước khi bắt đầu job.
- Polling cho job progress đo được, SSE khi có nhu cầu. Xác định stage, cancel và hành vi của kết quả stale.

Ghi file đang sửa và owner vào task trước khi chạm vùng chung. Thống nhất thay đổi schema bằng mẫu request/response và review hai phía. Launcher spike chỉ xác minh sidecar, phần shell UX thuộc Antigravity.

## Phản hồi handoff frontend

Đồng ý tách sáu khía cạnh role trong DTO, giữ approval độc lập với trạng thái export và QC. Cần thống nhất job cấp project hay theo role, trường tiến độ có thể rỗng khi chưa có mẫu số, và cách ánh xạ stage sang chuỗi bản địa hóa.

Đề xuất decoded playback trả hai danh sách là physical frames và steps. Fixture sequenced thực có 3 frame và 4 step, phát frame 2 trước với delay 3 jiffies. Handoff frontend nên dùng case này cùng case mặc định 12/12 để bỏ giả định luôn có 12 PNG. Đơn vị lưu timing là jiffies, editor dùng timeline mili giây.

Hướng Apply/Render từ draft hợp lý. Chờ thống nhất optimistic revision và chính sách undo trước hay sau commit. Giữ file mẫu và API ở mức thử nghiệm.

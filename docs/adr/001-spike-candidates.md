# ADR 001 — Kết quả ứng viên sau thử nghiệm

Trạng thái: đã duyệt có điều kiện cho POC. Profile DWORD và Pillow là quyết định cho P1. Renderer production và Tauri vẫn mở.

- ANI. Giữ DWORD alignment và biSizeImage=9600 cho ứng viên 48 px. Profile chạy qua decoder nội bộ, hàm validator Cursor Studio và thử nạp Win32. DrawIconEx đã xác minh thứ tự step và alpha với sai số tối đa 1 RGB cho Smoke v2. Giữ riêng gate timing/loop tự động Windows và full import Admin.
- Renderer. So cùng SVG geometry Maple qua Pillow và WPF subset tại 48 px. Pillow giữ baseline thử nghiệm, WPF có bounds gọn hơn 1 px ở phải/dưới. Edge headless lỗi GPU và npm resvg bị EACCES. Giữ renderer production ở trạng thái mở.
- Packaging. Python sidecar tạo artifact offline bằng thư viện chuẩn. PyInstaller chưa cài được từ nguồn gói khả dụng, Rust/MSVC chưa khả dụng trên PATH. Chưa chọn shell hay profile cài đặt.
- Canvas và API. Đã đọc UX Assessment của Antigravity. API production theo gate backend và handoff. Polling, nguồn artifact backend và playback steps đã được phê duyệt làm định hướng.

Tauri/PyInstaller là gate phân phối riêng, không chặn backend độc lập. Các số đo tại docs/spikes/backend-first-followup.md.

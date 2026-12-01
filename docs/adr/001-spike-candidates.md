# ADR 001 — Kết quả ứng viên sau thử nghiệm

Trạng thái đề xuất, chờ duyệt sau khi có evidence còn thiếu.

- ANI. Giữ DWORD alignment và biSizeImage=9600 cho ứng viên 48 px. Profile chạy qua decoder nội bộ, hàm validator Cursor Studio và thử nạp Win32. Cần xác minh playback và alpha trên Windows tương tác, cùng đường upload/import đầy đủ.
- Renderer. Pillow đã cho asset thật và thiết lập baseline thử nghiệm. resvg chưa có trên PATH và chưa so sánh SVG. Giữ renderer production ở trạng thái mở.
- Packaging. Python sidecar tạo artifact offline bằng thư viện chuẩn. PyInstaller chưa cài được từ nguồn gói khả dụng, Rust/MSVC chưa khả dụng trên PATH. Chưa chọn shell hay profile cài đặt.
- Canvas và API. Chờ báo cáo Assessment đầy đủ và thống nhất với Antigravity. Polling, nguồn artifact backend và playback steps đã được phê duyệt làm định hướng.

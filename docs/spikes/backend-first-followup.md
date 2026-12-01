# Technical Spike — Backend First follow-up

## Render và art direction

Giữ v1 ở spikes/out. Revision 2 nằm trong spikes/out/revision-2 với PNG, ANI, preview, 12-frame sheet, comparison 1×, before/after 1×/4×, SVG và checksum. Xem before/after theo thứ tự Maple v1, Maple v2, Smoke v1, Smoke v2.

- Maple v2 làm đỉnh NW dài và nổi bằng mặt sáng, cuống ngắn và tối, giữ múi lá. Bounds alpha (5,3,45,44), hotspot thiết kế (7,5) nằm trên đỉnh chọn.
- Smoke v2 dùng ba plume lệch pha, độ dài và taper khác nhau, lõi compositing riêng. Không blur bổ sung. 12 frame khác nhau, crop 5×5 quanh tâm bất biến, frame tại phase 1 bằng frame phase 0. Pixel delta đường nối 118011 nằm trong dải bước nội bộ 88839–118224. Cần người dùng duyệt chuyển động thật; hình vẫn có thể đọc thành ba nhánh xoáy trên nền tối.
- Crystal pointer vẫn đọc rõ mũi, Chibi Link còn thấy ngón trỏ và motif ở 1×, Precision giữ tâm rỗng và hai trục. Giữ nguyên ba PNG. Chibi raster-only và hybrid v1 vẫn là mẫu so sánh.
- So sánh đúng cùng hình học Maple. Pillow rasterize ở 4× và chuẩn hóa alpha khi thu về 48 px. WPF rasterize tập con SVG polygon/polyline ở 4×, cùng downsample. Hai bản có motif và điểm chọn tương đương khi nhìn ở 1×; WPF có viền gọn hơn khoảng 1 px ở biên phải/dưới. Alpha khác 384/2304 pixel, trung bình 1,94/255. Pillow ~2,79 ms/lượt cho hình học và downsample. WPF ~4,71 ms cho render hình học đã chuẩn bị, chưa gồm đọc SVG/đọc lại PNG/downsample, vì vậy chưa kết luận hiệu năng chung.
- Pillow đơn giản cho procedural và raster/hybrid. WPF chứng minh một đường vector độc lập cho tập con, chi phí bảo trì adapter và giới hạn SVG cần cân nhắc. Edge headless lỗi GPU process trong sandbox. npm tải resvg bị EACCES, chưa có số đo resvg. Giữ Pillow làm baseline POC ứng viên, tiếp tục mở lựa chọn vector production.

## ANI và năm gate

CUR nhúng có width 48, DIB height 96, XOR stride 192 / 9216 byte, AND stride 8 / 384 byte, biSizeImage 9600, bytesInRes 9640. Không tạo CUR độc lập.

| Gate | Kết quả |
|---|---|
| Internal Decoder | PASS fixture tuần tự và sequenced, round-trip 12 frame Smoke v2, fixed hotspot, alpha và preview. |
| Windows Load Test | PASS Smoke v2 trên Windows 10 build 19045, hotspot (24,24). Fixture v1 tuần tự/sequenced đã pass ở lượt trước. |
| Windows Playback Test | PASS phần DrawIconEx chỉ định từng step, gồm sequence 4 bước / 3 frame vật lý, trên hai nền. Sai số RGB lớn nhất 0 cho hai fixture, 1 cho Smoke v2. Hành vi tự tiến frame, thời lượng quan sát trên desktop, DPI và loop tự động vẫn chưa xác minh. Đã kiểm 6 jiffies qua nội dung file/decoder; chưa suy ra nhịp thực của Windows. |
| Cursor Studio Validator | PASS Smoke v2 trên validator thực tách storage tại commit fe2d225e873d7b43788c3aa6d99a86f82a61bee4. Preview khớp pixel. |
| Cursor Studio Full Import Test | NOT RUN. Chưa có môi trường staging cô lập cho phép upload/import. Dự án cũ chỉ được đọc. |

## Tái lập

```powershell
python -B spikes/render/revision2.py
& ./spikes/render/wpf_svg.ps1
python -B spikes/render/compare_svg.py
python -B spikes/ani/check.py
python -B spikes/ani/windows_probe.py spikes/out/revision-2/midnight-smoke-busy.ani
python -B spikes/ani/studio_probe.py E:/cursor-studio spikes/out/revision-2/midnight-smoke-busy.ani
python -B spikes/ani/windows_frames.py spikes/out/fixture-default.ani spikes/out/fixture-sequenced.ani spikes/out/revision-2/midnight-smoke-busy.ani
```

Phép WPF chạy bằng PowerShell 7. Windows PowerShell 5 chặn chạy file script theo policy hiện có. Không thay đổi policy hoặc toolchain hệ thống.

## Trạng thái và file

- Sáu Markdown gốc, docs/handoff/antigravity.md và ADR được đồng bộ Backend First. Đã đọc UX Assessment của Antigravity, giữ nguyên Design System.
- Mã spike thêm gồm revision2.py, wpf_svg.ps1, compare_svg.py, edge_svg.py, svg_probe.cjs và windows_frames.py. render.py tách entry point để tái sử dụng helper. windows_probe.py và studio_probe.py nhận danh sách ANI tùy chọn.
- Tauri giữ là ứng viên. Còn cần PyInstaller, Rust/cargo, MSVC cùng WebView2 đã xác minh runtime, bundle và clean-machine test. Gate này không chặn backend độc lập.
- Trình duyệt asset/ADR trước POC. Công sức chỉnh sửa tay theo role và test nhịp con trỏ tự động cần được ghi ở lần tiếp theo khi có phép đo thực. Không chuyển POC hoặc production trước gate tương ứng.

# PRD — Cursor Pack Generator

**Phiên bản:** 0.1 · **Trạng thái:** Phase 0 đã duyệt · **Ngày:** 2026-12-01

## 1. Tầm nhìn

Xây dựng phần mềm chuyên dụng độc lập để sản xuất Windows Cursor Pack chất lượng cao, ưu tiên chạy local trên Windows (triển khai dạng **Local Web Application** một server duy nhất phục vụ cả UI và API cho sử dụng cá nhân; Desktop Packaging/Installer được hoãn/Deferred). Người vận hành là chủ sở hữu/nhà thiết kế Creative Asset Hub, không phải khách hàng tải cursor. Cursor Studio hiện tại là hệ thống quản lý và phân phối; Generator là công cụ sáng tạo và sản xuất. Không sửa repository, database, server hay cấu hình production của Cursor Studio. Chỉ tham chiếu hợp đồng asset và validator bằng quyền đọc khi được cấp.

## 2. Vấn đề và ưu tiên

Hiện việc tạo từng role thủ công tốn công, dễ sai hình học, kích thước, hotspot, nét vẽ, chuyển động và cấu trúc ANI. Mục tiêu là giảm thao tác lặp lại mà không biến mọi pack thành cùng một template đổi màu. Thứ tự ưu tiên: chất lượng nghệ thuật → chức năng Windows → đồng nhất → tương thích kỹ thuật → tự động hóa → tốc độ. Không cam kết AI tự sáng tạo hoàn hảo từ một thumbnail.

## 3. Phạm vi sản phẩm

- Concept Studio: nhập mô tả tự do, ảnh tham chiếu (tùy chọn, nhiều ảnh), motif PNG/SVG, bảng màu, phong cách; phân biệt ảnh tham chiếu và asset render. Không bắt buộc thumbnail.
- Design Planner: đề xuất thiết kế riêng của 17 role, style tokens, layer, điểm chọn, animation, phương pháp render; người dùng sửa trước khi tạo.
- Role Studio: sinh toàn bộ hoặc từng role; tạo biến thể; chỉnh path/transform/màu/layer; nhập asset thay thế; undo/redo; lưu phiên bản; duyệt và khóa role. Cho phép thiết kế riêng các role khó thay vì ép template.
- Animation Studio: layer tĩnh/động, preset theo concept, timeline 12 frame, play/pause, scrub, điều chỉnh biên độ/tốc độ/keyframe, xem loop, khóa vật thể chức năng.
- QC Studio: bảng 17 role, preview 48×48 thật và phóng lớn, nền sáng/tối/checkerboard; hotspot, lỗi kỹ thuật, cảnh báo thị giác, duyệt thủ công.
- Export Center: xuất từng role, nhóm role, full ZIP, project nguồn và thiết kế có thể sửa. Không phát hành lên website tự động.
- Project Library: tạo, lưu, mở, nhân bản, phục hồi bản lưu; motif và preset tái sử dụng.

## 4. Hành trình người dùng

Tạo project → nhập concept và tài liệu tùy chọn → nhận design plan → duyệt/chỉnh → tạo role → so sánh và khóa role đạt → tạo animation → xem vòng lặp → chạy QC → duyệt bản cuối → xuất ZIP → nhập thủ công vào Cursor Studio. Cho phép quay lại bất kỳ bước nào; thay đổi một role không làm mất các role đã khóa. MVP dùng một Assisted Studio. Quick Generate là thao tác trong workspace, chỉnh sửa nâng cao nằm trong Role Studio và Animation Studio.

## 5. Hợp đồng 17 role

| ID | Hình học chức năng | Hotspot theo hình thực |
|---|---|---|
| pointer | Mũi tên NW | đầu nhọn |
| help | Mũi tên NW + ? | đầu nhọn |
| working | Mũi tên NW + hiệu ứng | đầu nhọn |
| busy | Biểu tượng tải | tâm |
| precision | Crosshair rõ ràng | giao điểm |
| text | I-beam | tâm |
| handwriting | Ngòi bút | đầu bút |
| unavailable | Vòng tròn gạch chéo | tâm |
| resize_vertical | ↕ | tâm |
| resize_horizontal | ↔ | tâm |
| resize_diagonal_nwse | ↖↘ | tâm |
| resize_diagonal_nesw | ↗↙ | tâm |
| move | Bốn hướng | tâm |
| alternate | Mũi tên chọn thay thế, mặc định hướng lên theo Windows | đầu nhọn |
| link | Bàn tay chỉ | đầu ngón trỏ |
| location | Điểm chọn vị trí | điểm chọn thật |
| person | Điểm chọn người | điểm chọn thật |

Alternate cần xác minh mẫu Windows và hợp đồng dự án cũ trước khi chốt preset; không dùng tọa độ mẫu cứng cho tất cả hình dạng.

## 6. Output bắt buộc

- 17 PNG 48×48 RGBA, alpha thật, main object thường 36–40 px theo chiều dài nhất, có safe padding; cân bằng thị giác thay vì ép bounding box bằng nhau.
- 3 ANI: busy, working, link; 12 frame 48×48, 6 jiffies/frame, hotspot cố định; 3 PNG preview giải mã từ frame phát đầu tiên. PNG của role động mặc định đồng nhất preview tương ứng.
- 1 cover PNG 512×512 dùng asset thật, pointer thường chiếm 45–55% chiều rộng; tùy chọn nền trong suốt hoặc nền tối giản; không bắt buộc chữ.
- 1 comparison sheet 17 role, 3 animation sheet 12 frame, manifest, 1 ZIP; GIF tùy chọn. Không xuất CUR độc lập.
- Tên file: `<slug>-<role>-48.png`, `<slug>-cover-512.png`, `<slug>-<role>-compatible.ani`, `<role>-preview.png`, `<slug>-comparison-17-cursors.png`, `<slug>-<role>-animation-qc.png`, `manifest.json`, `<slug>-17-roles-complete.zip`.

## 7. Chất lượng và nghiệm thu

Technical gate: đủ file/role, kích thước/alpha, hotspot hợp lệ, không clipping, frame count và cấu trúc ANI hợp lệ, preview khớp pixel, ZIP toàn vẹn; lỗi bắt buộc chặn export final. Visual gate: người thiết kế duyệt ở 48×48 trên nền sáng và tối, nhận diện đúng chức năng, nét đồng đều, motif không che điểm chọn, animation không biến dạng phần tĩnh. Điểm số tự động chỉ hỗ trợ, không thay đánh giá nghệ thuật. Kiểm thử ít nhất ba concept: Crystal (vector), Maple Leaf (hữu cơ), Midnight Smoke (động); thêm Soot Spirit/chibi để kiểm tra giới hạn sáng tạo. Đo thời gian thao tác, tỷ lệ role cần sửa, lỗi validator và khả năng tái tạo; thiết lập baseline sau POC, không đặt số liệu giả.

## 8. Ngoài phạm vi MVP

Marketplace, login đa người dùng, cloud sync, thu phí, training model riêng, publish tự động, full 17 ANI, trình vẽ vector tổng quát như Illustrator. AI provider tùy chọn, không bắt buộc API trả phí. Mọi chi phí và upload ảnh ra dịch vụ ngoài phải được người dùng đồng ý.

## 9. Rủi ro và quyết định mở

Chất lượng anime/chibi có thể cần asset thủ công hoặc AI tạo biến thể; một ảnh không đủ suy ra hình học mọi role. Desktop shell, bộ render, AI provider, schema import chính thức và alternate preset chờ spike xác minh. Chỉ phê duyệt mở rộng sau POC chứng minh chất lượng và tương thích thực tế.

## Cập nhật theo phê duyệt Phase 0

MVP xuất gói asset để nhập thủ công vào Cursor Studio. Không có chức năng áp scheme trực tiếp trên Windows. POC đầy đủ cần được duyệt sau Technical Spike.

## Backend First Development

Backend First Development. POC headless chứng minh pipeline dùng chung từ Concept Input → DesignSpec → RolePlan → Scene → Rendering → PNG → Animation → ANI → QC → Export. Nghiệm thu backend và handoff trước frontend production. Giữ đầy đủ workflow Project Library, Concept Studio, Role Studio, Animation Studio, QC Studio và Export Center.

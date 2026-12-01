# DESIGN — Cursor Pack Generator

**Trạng thái:** định hướng UX đã duyệt, Design System do Antigravity sở hữu.

## 1. Quy trình bắt buộc với ui-ux-pro-max

Agent Antigravity phải tìm skill `ui-ux-pro-max` đã được cài trong môi trường local, đọc toàn bộ SKILL.md và hướng dẫn kèm theo trước khi thiết kế hoặc code UI. Dùng đúng command/workflow do phiên bản skill đó cung cấp; không tự bịa đường dẫn hoặc CLI. Nếu không tìm thấy, ghi blocker vào PROGRESS.md và yêu cầu người dùng cung cấp vị trí; không tự thay thế bằng một skill khác rồi tuyên bố đã dùng. Không sửa skill gốc.

Brief cho skill: local-first Windows creative desktop tool, single designer, dense but calm professional editor, canvas/layer/timeline, high legibility, keyboard-first, light/dark preview for 48px transparent assets, Vietnamese-first UI with English technical role IDs. Ưu tiên desktop workstation, không phải marketing landing page hoặc dashboard SaaS.

Yêu cầu agent chạy workflow tạo design system của skill (nếu có), tra cứu riêng UX cho editor, accessibility, color, typography, responsive/desktop layout và stack đã chọn. Lưu output thật vào `design-system/` theo convention skill; ghi command/version/path và các quyết định áp dụng vào PROGRESS.md. Nếu skill hỗ trợ master/page overrides, dùng master chung và override cho từng studio. Đối chiếu output với PRD và RULES; giải thích các điểm không áp dụng. Trình người dùng duyệt style direction và wireframe trước khi triển khai UI. Không suy diễn rằng skill đã chạy chỉ vì tài liệu này nhắc tên nó.

## 2. Hướng nghệ thuật đề xuất

Studio sáng tạo chuyên nghiệp, trung tính để không lấn át asset, không dùng màu concept làm toàn bộ chrome ứng dụng. Dark workspace mặc định đề xuất, light theme tùy chọn. Hạn chế gradient, glow, glassmorphism, card trang trí và khoảng trống quá lớn. Dùng Phosphor Icons theo hướng đã duyệt, không dùng emoji thay action icon. Font UI sans-serif hỗ trợ dấu tiếng Việt; font monospace cho tọa độ, byte, ID. Các lựa chọn cuối cùng do skill + review xác nhận.

Token cần thiết: surface/base, surface/panel, surface/elevated, border, text/primary, text/muted, accent, focus, danger, warning, success, selection; font family/size/weight/line-height; spacing 4px grid đề xuất; radius, shadow, motion duration. Không hard-code màu rải rác. Dùng semantic tokens và theme variables. Màu trạng thái phải kèm text/icon, không phụ thuộc duy nhất vào màu.

## 3. Information architecture

Thanh top: project selector, tên project + trạng thái lưu, undo/redo, QC status, Export. Navigation: Projects, Concept, Roles, Animation, QC, Export. Settings và motif library dùng panel hoặc route phụ. Workspace nhiều panel có resize/collapse; nhớ layout local. Không ép người dùng đi wizard mỗi lần chỉnh sửa. Dùng breadcrumb khi vào chi tiết, giữ selected role khi chuyển giữa Roles/Animation.

## 4. Màn hình và hành vi

### Project Library
Danh sách project có cover thật, tên, thời điểm sửa, tiến độ role duyệt, trạng thái export; search/sort, New/Open/Duplicate/Archive. Empty state dẫn tới tạo project; phục hồi autosave khi crash có thông báo. Xóa cần xác nhận, không xóa source asset ngoài workspace.

### Concept Studio
Panel trái nhập concept, style, palette, reference và motif; giữa xem ảnh/reference; phải là Design Specification và role plan. Upload nhiều file có phân loại reference vs render asset, drag/drop + nút chọn file. Cho chỉnh palette bằng hex/color picker, đổi concept không ghi đè role khóa. Hiển thị AI provider/cost/consent nếu có; chế độ offline rõ ràng. Plan có 17 hàng và rationale, chọn từng strategy. Generate plan không đồng nghĩa render.

### Role Studio — màn hình chính
Bố cục đề xuất: trái lưới/danh sách 17 role với trạng thái Draft/Generating/Needs review/Approved/Locked/Error; giữa canvas và preview; phải layer tree + inspector. Top toolbar Generate all, Generate selected, Variations, Compare, Approve, Lock. Khi chọn role: xem ảnh actual 48×48, zoom integer 2×/4×/8× (pixel inspection nearest-neighbor), checkerboard và nền trắng/đen; hotspot overlay bật tắt, pixel grid ở zoom lớn. Overlay không được xuất vào asset. Panel compare hiển thị 17 role cùng tỷ lệ, không auto fit riêng từng ảnh.

Layer tree có reorder, visibility, lock, rename, functional/decorative tags. Inspector có x/y, width/height, rotation, opacity, fill/stroke, asset picker, anchor/hotspot; chỉnh bằng input số và bàn phím. Zoom không đổi geometry. Variations hiển thị các bản thật; chọn bản mới tạo revision, không hủy bản cũ. Lock hiển thị lý do không thể ghi đè, unlock explicit. Bulk generate chỉ tác động role chưa khóa và có danh sách scope trước khi thực hiện.

### Animation Studio
Trái role động + layer tracks, giữa playback preview actual/zoom, dưới timeline 12 frame, phải motion controls. Play/Pause, step prev/next, scrub, speed preview (không đổi timing output nếu chỉ preview), loop toggle, onion skin tùy chọn. Static functional tracks lock mặc định; animated track có preset, amplitude, path, phase, easing. Hiển thị fixed hotspot, frame index 0..11 và 100ms/frame. Motion bounds và seam preview; người dùng duyệt từng role động. Không dùng CSS animation giả làm bằng chứng file ANI hoạt động; preview final giải mã từ ANI.

### QC Studio
Summary: số pass/warning/blocking/review required, theo từng rule và revision. Grid 17 role với actual size và nền chuyển đổi; tab animation sheet 12 frame, hotspot overlay; bảng lỗi có ID, số đo, severity, affected role, action mở đúng editor. Không gắn nhãn Passed cho visual QC chưa duyệt. Technical error chặn final export; cảnh báo có thể được acknowledge theo lý do. Khi sửa, QC cũ thành stale theo dependency.

### Export Center
Chọn scope (role/animation/full pack/source), thư mục lưu, preview cây file, manifest summary, readiness, overwrite confirmation. Full export hiển thị tiến độ thực theo job; thành công chỉ khi ZIP verify xong. Cho mở folder output và copy path; không có nút Publish trong MVP. Lỗi hiển thị nguyên nhân và cách sửa, không fake success.

## 5. UX, accessibility và state

- Keyboard: Ctrl+S lưu, Ctrl+Z/Y undo/redo, Space play/pause khi timeline focus, phím mũi tên di chuyển theo context, Escape thoát dialog. Không chặn shortcut OS; không thực thi shortcut editor khi đang nhập text. Shortcut phải hiển thị tooltip/menu.
- Focus rõ, semantic label, tab order, dialog focus trap, không dùng hover-only cho chức năng chính. Mục tiêu WCAG AA: contrast text thường 4.5:1, controls/focus phân biệt rõ; reduced motion cho UI chrome. Preview animation là nội dung có play/pause riêng.
- Target control đủ dễ bấm (đề xuất tối thiểu 32px cho desktop controls, tăng cho action chính); bảng có header và tooltip rõ.
- Desktop mục tiêu 1280×720 trở lên, ưu tiên 1440×900 và 1920×1080; kiểm tra 100/125/150% Windows scaling. Panel có min/max và collapse, timeline scroll ngang; không đặt fixed width gây mất action. Mobile không thuộc MVP. *(Cập nhật Phase 6: Chạy qua Local Web trên Chrome/Edge hoặc App Mode `--app=http://127.0.0.1:8765`, giữ nguyên layout desktop studio và nút Restore Backup trong Project Library).*
- Loading theo job có cancel, retry và lỗi rõ; skeleton chỉ khi hữu ích. Save indicator phân biệt dirty/saving/saved/error. Không dùng fake progress hoặc toast thay thế lỗi cần xử lý.
- Dùng tiếng Việt có dấu, giữ role ID tiếng Anh; tách string để có thể thêm English locale. Thuật ngữ nhất quán: role, hotspot, layer, frame, pack.

## 6. Component inventory

AppShell, ProjectSwitcher, SidebarNav, SplitPane, RoleTile, RoleGrid, CanvasViewport, ActualSizePreview, BackgroundSwitcher, HotspotOverlay, LayerTree, PropertyInspector, ColorSwatch, RevisionCompare, AnimationTimeline, PlaybackControls, QCStatus, QCIssueTable, ExportDialog, JobProgress, ConfirmDialog, Toast, EmptyState, ErrorBoundary. Có state default/hover/focus/active/disabled/loading/error theo chức năng. Không dựng UI placeholder thay artifact thật; POC có thể dùng minimal UI được ghi rõ.

## 7. Nghiệm thu thiết kế

Có output skill thực, design tokens và page specs; screenshot/wireframe được duyệt; kiểm tra layout ở ba kích thước desktop, keyboard navigation, contrast, tiếng Việt, preview 48×48 không bị scale ngoài ý muốn; thử role khóa, job lỗi, save lỗi, export lỗi. UI phải giúp thao tác sửa riêng role nhanh, không làm mất dữ liệu. Chỉ dùng animation UI có mục đích. Agent ghi bằng chứng vào PROGRESS.md, không tự tuyên bố đã test nếu chưa chạy.

## Cập nhật theo phê duyệt Phase 0

Hướng duyệt gồm Creative Desktop Studio, Minimalism & Swiss Style, Dark Charcoal Studio, Inter + JetBrains Mono, Phosphor Icons và một Assisted Studio. Quick Generate nằm trong workspace, edit nâng cao nằm trong hai studio tương ứng. Preview CSS chỉ phục vụ tương tác. Xem handoff kỹ thuật để phối hợp.

Handoff frontend đề xuất kiểm tra contrast cho accent #2563EB với chữ trắng và border #71717A trên #1B1B1F. Xem design-system/cursor-pack-generator và docs/handoff/FRONTEND_TO_CODEX_SPIKE_HANDOFF.md để dùng token do Antigravity quản lý.

## Backend First Development

Backend First Development hoãn frontend production tới sau nghiệm thu backend và handoff. Giữ Design System và hướng UX của Antigravity. Backend vẫn phải phục vụ workflow Role Studio, Animation Studio, QC Studio và Export Center, theo docs/design/PHASE0_UI_UX_ASSESSMENT.md.

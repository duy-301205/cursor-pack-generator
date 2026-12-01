# Workspace Override: Role Studio & Animation Studio

## Role Studio (`role-studio`)
- **Bố cục 3 cột co giãn (`react-resizable-panels`):**
  - Trái (`220px–300px`): Danh sách 17 role kèm 6 trạng thái độc lập (Approval, Lock, Job, QC, Revision, Export).
  - Giữa (`flex-1`, min `420px`): Canvas Viewport (Zoom số nguyên `1x..16x`, Pixel Grid từ `4x`, Pan, Checkerboard/Light/Dark, Hotspot Crosshair, Safe Area `36–40px`) + Thanh **Actual 48×48 Preview** (1:1 Physical Pixel vs Windows DPI Scaled).
  - Phải (`260px–340px`): Tabs `Layers` | `Properties` | `Revisions`. Layer panel có nút `Lên/Xuống`, `Ẩn/Hiện`, `Khóa functional layer`, `Opacity`, `Transform X/Y`.
- **An toàn dữ liệu:** Role đã `Locked` không cho phép chỉnh sửa layer/hotspot hoặc bị ghi đè khi chạy `Generate All`.

## Animation Studio (`animation-studio`)
- **Bố cục:**
  - Trên: Chọn role động (`busy`, `working`, `link`) + Badge nguồn phát (`Draft Live` vs `Decoded ANI`).
  - Trái: Layer Animation Tracks (Static functional layer khóa mặc định với biểu tượng `Lock`).
  - Giữa: Animation Viewport (Actual 48×48 + Zoomed) + Seam Preview (`Frame 11 → Frame 00`).
  - Phải: Motion Presets (`Orbit`, `Rotation`, `Sway`, `Drift`, `Smoke flow`, `Flame motion`, `Floating`, `Pendulum`, `Particle`, `Path`, `Custom`) + thông số biên độ/pha/tốc độ.
  - Dưới: Timeline hỗ trợ thời gian liên tục (mặc định hiển thị 12 frame @ `100ms/frame` = `6 jiffies`), Play/Pause, Step Prev/Next, Frame Strip, Onion Skinning.

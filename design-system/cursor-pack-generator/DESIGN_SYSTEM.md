# Design System — Cursor Pack Generator (Approved Baseline)

**Nguồn gốc:** Kết hợp output thực tế từ skill `ui-ux-pro-max` ([MASTER.md](file:///e:/cursor-pack-generator/design-system/cursor-pack-generator/MASTER.md)) với các điều chỉnh kỹ thuật cho Creative Desktop Studio và kiểm tra tương phản WCAG 2.1 AA.

## 1. Bằng chứng lệnh `ui-ux-pro-max` đã chạy
- `--design-system`: `python "...\search.py" "creative design editor desktop studio dark mode" --design-system --variance 3 --motion 2 --density 8 --persist -p "Cursor Pack Generator" --output-dir "e:\cursor-pack-generator"`
- `--domain style`: `"dark mode minimal studio"` → `dark-mode-oled`
- `--domain color`: `"creative studio dark"` → `Photography Studio`
- `--domain typography` & `--domain google-fonts`: `"clean technical monospace"`, `"Inter JetBrains"` → Xác nhận `Inter` & `JetBrains Mono` hỗ trợ subset `vietnamese`.
- `--domain ux`: `"keyboard focus modal"`, `"dragging movements"`, `"reduced motion"`
- `--domain icons`: `"icon button accessible label"` → `@phosphor-icons/react`
- `--stack react` & `--stack shadcn`

## 2. Điều chỉnh so với raw `MASTER.md`
1. **Loại bỏ Web Landing Pattern:** Bỏ *Scroll-Triggered Storytelling* và GSAP *Scroll Reveal* vì đây là ứng dụng desktop studio, không phải marketing page.
2. **Sửa lỗi tương phản nút Primary trong raw `MASTER.md`:** Raw template sinh `.btn-primary` với nền `#F8FAFC` và chữ `white` (~1.04:1). Đã sửa sang `--accent-primary: #2563EB` với `--on-accent-primary: #FFFFFF` (**5.17:1**).
3. **Sửa tương phản Border & Muted text trên nền tối:** Tăng `--border-strong` từ `#52525B` (2.22:1) lên `#71717A` (**3.55:1**, đạt ≥ 3.0:1). Tăng `--text-muted` lên `#8E8E98` (**≥ 5.0:1**).
4. **Typography tiếng Việt & Offline:** Dùng `Inter` + `JetBrains Mono` (bundle local WOFF2 khi đóng gói production; trong spike dùng font local/system fallback tương đương nếu chưa tải WOFF2).

## 3. Bảng kiểm tra tương phản WCAG 2.1 AA (Đã đo bằng script Python)
| Cặp màu | Dark Theme | Light Theme | Chuẩn yêu cầu | Kết quả |
|---|---|---|---|---|
| `text-primary` trên `surface-panel` | `16.45:1` | `19.90:1` | ≥ 4.5:1 | PASS |
| `text-secondary` trên `surface-panel` | `6.70:1` | `7.73:1` | ≥ 4.5:1 | PASS |
| `on-accent-primary` trên `accent-primary` | `5.17:1` | `5.17:1` | ≥ 4.5:1 | PASS |
| `on-destructive` trên `status-error` | `4.83:1` | `4.83:1` | ≥ 4.5:1 | PASS |
| `border-strong` trên `surface-panel` | `3.55:1` | `4.83:1` | ≥ 3.0:1 | PASS |
| `focus-ring` trên `surface-panel` | `6.75:1` | `5.17:1` | ≥ 3.0:1 | PASS |

## 4. Component & Interaction Guidelines
- **Iconography:** `@phosphor-icons/react` (`weight="regular"`, `16px`/`18px`). Icon trang trí đặt `aria-hidden="true"`. Icon-only button bắt buộc có `aria-label` và `title` (kèm shortcut).
- **Single-pointer & Keyboard alternatives (WCAG 2.2 AA):**
  - Layer reorder có nút `Lên` / `Xuống` bên cạnh drag handle.
  - Canvas transform có ô nhập số `X`, `Y`, `Scale`, `Rotation`, `Opacity` và phím mũi tên nudge `1px` / `4px`.
  - Hotspot có nút chỉnh tọa độ số `(hx, hy)` và preset căn chỉnh.
- **Six Orthogonal States:** Mọi role hiển thị độc lập 6 trạng thái (`approval`, `lock`, `job`, `qc`, `revision`, `export`) kèm text/icon, không phụ thuộc duy nhất vào màu sắc.

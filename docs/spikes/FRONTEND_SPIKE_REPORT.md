# Báo cáo Frontend Technical Spike — Cursor Pack Generator

**Ngày:** 2026-12-01  
**Phạm vi:** Design System + Frontend Technical Spike (`spikes/frontend/`)  
**Trạng thái:** Đã build & kiểm thử chạy thực tế (không phải phần mềm production hoàn chỉnh).

## 1. Kết quả kiểm tra Build & TypeScript
- Lệnh chạy: `cd e:\cursor-pack-generator\spikes\frontend; npm run build` (`tsc -b && vite build`)
- Kết quả: **PASS (Exit code 0)** — TypeScript `strict: true` không lỗi; Vite tạo bundle `dist/assets/index-De-VtJRp.js` (`829.64 kB`, chưa code-split trong spike) và `dist/assets/index-Xr1mdOnk.css` (`15.56 kB`).

## 2. Kết quả kiểm tra Windows DPI Scaling (Chụp ảnh thực tế bằng Chrome Headless)
Đã chạy server `vite preview --port 4173` và đo tại `1440×900` với 3 mức `devicePixelRatio`:

| Mức DPI | `window.devicePixelRatio` | `1:1 Physical Pixel` (CSS px) | `CSS 48px` (Physical px) | Screenshot thực tế |
|---|---|---|---|---|
| **100%** | `1.00` | `48.0 × 48.0 CSS px` | `48 × 48 physical px` | [role-studio-dpi-100.png](file:///e:/cursor-pack-generator/docs/spikes/screenshots/role-studio-dpi-100.png) |
| **125%** | `1.25` | `38.4 × 38.4 CSS px` | `60 × 60 physical px` | [role-studio-dpi-125.png](file:///e:/cursor-pack-generator/docs/spikes/screenshots/role-studio-dpi-125.png) |
| **150%** | `1.50` | `32.0 × 32.0 CSS px` | `72 × 72 physical px` | [role-studio-dpi-150.png](file:///e:/cursor-pack-generator/docs/spikes/screenshots/role-studio-dpi-150.png) |

**Kết luận kỹ thuật DPI:**
- Ở `125%` (`38.4 CSS px` — không chia hết cho `1px` CSS), trình duyệt có thể làm tròn subpixel nhẹ trên canvas `1:1`; ở `150%` (`32.0 CSS px`), `48 / 1.5 = 32` cho số nguyên chính xác.
- Chế độ `CSS 48px (DPI Scaled)` được gắn nhãn rõ ràng *"chưa phải cursor Windows thật"* để tránh nhầm lẫn khi chưa kiểm chứng trực tiếp trên Windows cursor renderer.

## 3. Kết quả kiểm tra Accessibility & Interaction
- **Contrast (đo bằng script Python WCAG 2.1 AA):** `text-primary` `16.45:1` (Dark) / `19.90:1` (Light); `text-secondary` `6.70:1` (Dark) / `7.73:1` (Light); Primary button `#FFFFFF` trên `#2563EB` = `5.17:1`; `border-strong` = `3.55:1` (Dark) / `4.83:1` (Light); `focus-ring` = `6.75:1` (Dark) / `5.17:1` (Light).
- **Keyboard & Focus:** Có `:focus-visible` `2px`; `Ctrl+Z/Y`, `[` / `]`, `Arrow/Shift+Arrow`, `Space` (Animation) đều có guard bỏ qua khi đang focus `INPUT/TEXTAREA/SELECT`.
- **Single-pointer alternatives:** Layer reorder có nút `ArrowUp`/`ArrowDown` (`aria-label` đầy đủ); Layer transform & Hotspot có ô nhập số `X/Y/Scale/Rotation/Opacity` và preset nút bấm.
- **Dialog Focus Trap:** Hộp thoại `Generate All` dùng `@radix-ui/react-dialog` quản lý focus trap và `Escape` tự động.
- **Giới hạn chưa test tự động:** Chưa chạy axe-core/screen-reader (NVDA) thực tế trên toàn bộ flow; Animation Studio mới kiểm tra bằng build + code review, chưa chụp screenshot riêng cho tab Animation và Light Theme.

## 4. Nguồn dữ liệu trong Spike (Fixture vs Mock vs Backend)
- **Dữ liệu thật (Real local PNG):** `pointer-48.png`, `precision-48.png`, `motif-spark-48.png`, `busy-core-48.png`, `busy-frame-00..11.png` (sinh bằng Python 48×48 RGBA) và tính năng `Import PNG` từ máy người dùng.
- **Dữ liệu giả lập/tĩnh trong spike:** Danh sách 17 role trạng thái ban đầu (`working` hiển thị badge `Job` minh họa), hộp thoại `Generate All` demo scope, và chưa nối Backend API / ANI decoder thật của Codex.

## 5. Danh sách Dependency đã cài (`spikes/frontend/package.json`)
- **Runtime:** `react@^19.1.0`, `react-dom@^19.1.0`, `konva@^9.3.20`, `react-konva@^19.0.4`, `react-resizable-panels@^2.1.9`, `@phosphor-icons/react@^2.1.7`, `@radix-ui/react-dialog@^1.1.11`, `@radix-ui/react-tabs@^1.1.9`, `@radix-ui/react-tooltip@^1.2.4`, `zustand@^5.0.5`, `@tanstack/react-query@^5.76.1`.
- **Dev:** `typescript@^5.8.3`, `vite@^6.3.5`, `@vitejs/plugin-react@^4.4.1`, `tailwindcss@^4.1.7`, `@tailwindcss/vite@^4.1.7`, `@types/react@^19.1.2`, `@types/react-dom@^19.1.2`.
- **Lưu ý kỹ thuật:** `@phosphor-icons/react@2.1.7` thiếu `.d.ts` tương thích `moduleResolution: bundler` và `react-konva@19.0.4` cần `--legacy-peer-deps` với `react@19.1.0`; đã xử lý bằng `src/phosphor.d.ts`.

## 6. Lệnh chạy lại Spike
```powershell
cd e:\cursor-pack-generator\spikes\frontend
npm install --no-audit --no-fund --legacy-peer-deps
npm run build
npm run dev
```
Mở trình duyệt tại `http://127.0.0.1:5173`.

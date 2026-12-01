# Phase 0 — Product Design & UI/UX Assessment (Archived Reference)

**Ngày:** 2026-12-01  
**Tác giả:** Antigravity (Lead UI/UX Designer & Frontend Lead)  
**Trạng thái:** Đã phê duyệt định hướng — Tạm dừng triển khai Frontend để ưu tiên Backend First Development (Codex).

## 1. Phạm vi UX đã chốt cho MVP
- **Một Assisted Studio thống nhất:** Tích hợp sẵn các công cụ chỉnh sửa cốt lõi (Layer Tree, Transform X/Y/Scale/Rotation, Opacity, Hotspot Override, Motion Params) trực tiếp vào **Role Studio** và **Animation Studio**.
- **Quick Generate:** Là một hành động tắt (*"Tạo Plan & Generate các role chưa khóa"*) kèm xác nhận phạm vi, không tách thành giao diện/chế độ riêng.
- **Ngoài phạm vi MVP (`P7`):** Trình vẽ vector path tự do kiểu Illustrator, keyframe graph editor nâng cao, auto-publish lên Cursor Studio.
- **6 khu vực chức năng chính:**
  1. `Project Library` — Quản lý project local, cover, tiến độ, duplicate, autosave recovery.
  2. `Concept Studio` — Brief tự do, nhiều ảnh tham chiếu vs render asset, Motif library, Palette, Editable 17-role plan, Offline/AI consent.
  3. `Role Studio` — Danh sách 17 role, Canvas Editor, Layer Tree, Property Inspector, Hotspot Editor, Actual 48×48 Preview, Revisions & Compare.
  4. `Animation Studio` — Hỗ trợ thời gian liên tục (mặc định 12 frame @ `100ms` = `6 jiffies`), Static Functional Layer Lock, đa dạng chuyển động (Orbit, Rotation, Sway, Drift, Smoke, Flame, Floating, Pendulum, Particle, Path, Custom), Seam Preview (`Frame 11 → 00`), Decoded ANI Playback.
  5. `Quality Control Studio` — Bảng so sánh 17 role trên nền Sáng/Tối/Caro, 3 Animation Sheets, tách biệt **Lỗi kỹ thuật chặn Export** vs **Cảnh báo thẩm mỹ** (Acknowledge kèm lý do), điều hướng thẳng tới role/frame lỗi.
  6. `Export Center` — Single/Subset/Full ZIP/Source, cây file & manifest preview, job polling thực tế, xác minh ZIP reopen.

## 2. Mô hình 6 trạng thái độc lập của mỗi Role
Frontend và Backend phải quản lý độc lập 6 trục trạng thái (không gộp thành 1 enum):
1. `approval`: `unreviewed | needs_review | approved | rejected`
2. `lock`: `unlocked | locked` (kèm `lock_reason`)
3. `job`: `idle | queued | running | failed | canceled`
4. `qc`: `not_run | passed | warning | blocking_error | stale`
5. `revision`: số phiên bản (`rev_N`) + `is_dirty`
6. `export`: `not_exported | included_in_snapshot | exported`

## 3. Yêu cầu đặc biệt cho Canvas Editor & Windows DPI
- Render canvas theo integer zoom (`1×..16×`) với `imageSmoothingEnabled = false`.
- Preview 48×48 bắt buộc tách:
  - **1:1 Physical Pixel:** `<canvas width={48} height={48}>` với CSS `48 / window.devicePixelRatio` px (`pixelated`).
  - **CSS 48px (DPI Scaled):** Gắn nhãn rõ là phóng theo Windows DPI (`125%` = `60px`, `150%` = `72px`), không khẳng định là kích thước cursor Windows thật nếu chưa kiểm chứng trên Windows cursor renderer.

## 4. Tech Stack thử nghiệm (Đã xác minh trong Spike)
- `React 19 + TypeScript (strict) + Vite`
- `Tailwind CSS v4 + Radix UI (Dialog/Tabs/Tooltip) + react-resizable-panels`
- `@phosphor-icons/react` (tuân thủ `ui-ux-pro-max`)
- `Konva.js (react-konva)` cho Canvas Editor
- `Zustand` (editor/undo-redo state) + `TanStack Query` (backend state/polling)
- Desktop Shell mục tiêu (`P6`): `Tauri v2 + Python Sidecar` (giữ giao tiếp HTTP localhost để dev/test độc lập).

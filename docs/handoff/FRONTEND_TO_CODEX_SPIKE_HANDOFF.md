# Handoff: Frontend Pause & Backend-First Transition

**Ngày:** 2026-12-01  
**Từ:** Antigravity (Lead UI/UX Designer & Frontend Lead)  
**Đến:** Codex (Backend / Core Engine) & Chủ dự án  
**Trạng thái hiện tại:** **TẠM DỪNG TRIỂN KHAI FRONTEND** — Chuyển sang chiến lược **Backend First Development**. Toàn bộ Design System, UI/UX Assessment và Frontend Technical Spike được giữ nguyên làm baseline tham chiếu.

---

## 1. Công việc đã hoàn thành
1. **Nghiên cứu UI/UX bằng skill `ui-ux-pro-max`:** Đã xác minh môi trường (`Python 3.13.7`), chạy `--design-system --persist` và các truy vấn chuyên sâu (`style`, `color`, `typography`, `google-fonts`, `ux`, `icons`, `react`, `shadcn`).
2. **Design System & Kiểm tra tương phản WCAG 2.1 AA:** Đã sửa lỗi tương phản từ template raw (`--accent-primary: #2563EB` đạt `5.17:1` với chữ trắng; `--border-strong: #71717A` đạt `3.55:1` trên `#1B1B1F`; `--text-muted: #8E8E98`), hỗ trợ Dark Charcoal (mặc định) và Light Theme, font `Inter` + `JetBrains Mono` (hỗ trợ tiếng Việt).
3. **Frontend Technical Spike (`spikes/frontend/`):**
   - Build thành công (`tsc -b && vite build`, `strict: true`, 0 lỗi).
   - Kiểm chứng 3-pane Resizable Workspace, Konva Canvas Editor (`integer zoom`, `pixel grid`, `pan`, `checkerboard`, `hotspot`, `safe area`, `mask overlay`, `layer transform/opacity/reorder`, `functional lock`, `undo/redo`, `Import PNG`).
   - Kiểm chứng **DPI Test thực tế** bằng Chrome Headless tại `100%`, `125%`, `150%` kèm screenshot.
   - Kiểm chứng **Animation Studio Spike** (continuous time `currentTimeMs`, 12-frame strip `100ms/6 jiffies`, Play/Pause, Step, Onion Skin, Static Lock, Seam `11 → 00`).
   - Kiểm chứng **Accessibility** cơ bản (`:focus-visible`, `aria-label`, nút `Lên/Xuống` thay thế drag, input số X/Y/Hotspot, input-guard phím tắt, Radix Dialog focus trap).

---

## 2. Danh sách các file đã tạo (Giữ nguyên, không xóa)
- **Design System (`design-system/cursor-pack-generator/`):**
  - [MASTER.md](file:///e:/cursor-pack-generator/design-system/cursor-pack-generator/MASTER.md) — Output gốc từ `ui-ux-pro-max`.
  - [DESIGN_SYSTEM.md](file:///e:/cursor-pack-generator/design-system/cursor-pack-generator/DESIGN_SYSTEM.md) — Tài liệu Design System đã kiểm tra tương phản & điều chỉnh cho Desktop Studio.
  - [tokens.css](file:///e:/cursor-pack-generator/design-system/cursor-pack-generator/tokens.css) — CSS Variables (Dark/Light, Spacing 4px, Typography, Motion).
  - [studios.md](file:///e:/cursor-pack-generator/design-system/cursor-pack-generator/pages/studios.md) — Quy tắc workspace cho `role-studio` & `animation-studio`.
- **Tài liệu thiết kế, báo cáo Spike & Screenshot:**
  - [PHASE0_UI_UX_ASSESSMENT.md](file:///e:/cursor-pack-generator/docs/design/PHASE0_UI_UX_ASSESSMENT.md)
  - [FRONTEND_SPIKE_REPORT.md](file:///e:/cursor-pack-generator/docs/spikes/FRONTEND_SPIKE_REPORT.md)
  - [role-studio-dpi-100.png](file:///e:/cursor-pack-generator/docs/spikes/screenshots/role-studio-dpi-100.png)
  - [role-studio-dpi-125.png](file:///e:/cursor-pack-generator/docs/spikes/screenshots/role-studio-dpi-125.png)
  - [role-studio-dpi-150.png](file:///e:/cursor-pack-generator/docs/spikes/screenshots/role-studio-dpi-150.png)
- **Frontend Technical Spike (`spikes/frontend/`):**
  - `package.json`, `tsconfig.json`, `vite.config.ts`, `index.html`
  - `src/main.tsx`, `src/App.tsx`, `src/phosphor.d.ts`, `src/styles/index.css`
  - `src/types/studio.ts`, `src/store/studioStore.ts`
  - `src/components/{CanvasEditor,ActualSizePreview,RoleInspectorPanel,RoleListPanel,AnimationStudioSpike,StatusBadges}.tsx`
  - `public/fixtures/*.png` (các file 48×48 RGBA thật dùng cho spike).

*(Không sửa bất kỳ file nào trong 6 tài liệu gốc ở thư mục root).*

---

## 3. Design System hiện tại (Tóm tắt cho Codex tham khảo)
- **Style:** Minimalism & Swiss Style, Dark Charcoal (`#141417` / `#1B1B1F`) mặc định + Light Theme tùy chọn.
- **Typography:** `Inter` (UI tiếng Việt) + `JetBrains Mono` (role ID, tọa độ `0..47`, byte, frame index). Sẽ bundle local WOFF2 khi làm production.
- **Icons:** `@phosphor-icons/react` (`weight="regular"`).
- **Quy tắc trạng thái:** Mỗi role hiển thị độc lập 6 trục (`approval`, `lock`, `job`, `qc`, `revision`, `export`) kèm text + icon.

---

## 4. Yêu cầu API cần Backend (Codex) hỗ trợ
1. **Role Summary & Detail DTO với 6 trạng thái độc lập:**
   - Trả về tường minh `approval_status`, `lock_status` (+ `lock_reason`), `active_job`, `qc_status` (`not_run | passed | warning | blocking_error | stale`), `revision` (+ `is_dirty`), `export_status`.
2. **Job Progress bằng Polling (MVP ưu tiên):**
   - `GET /api/v1/jobs/{id}` trả `{ id, state, progress_pct, current_role, step_label, error_code, error_detail, can_cancel }` (`SSE` là tùy chọn sau).
3. **Decoded ANI Playback Endpoint:**
   - `GET /api/v1/projects/{id}/animations/{role}/decoded-frames` trả về danh sách frame PNG giải mã trực tiếp từ file `.ani` thật theo đúng `frame_order` và `jifRate` từ header `anih` + tọa độ `hotspot`.
4. **Draft vs Committed Render & Layer Graph:**
   - Cho phép Frontend chỉnh sửa tức thì trên Konva (`Draft`), đồng thời có endpoint `POST /api/v1/projects/{id}/roles/{role}/revisions` (hoặc `render`) nhận Layer Graph + Hotspot để Backend render chính thức (`4×/8×` supersampling) tạo revision mới.
   - Đảm bảo role đang `locked` không bao giờ bị ghi đè khi gọi bulk `generate`; hỗ trợ tạo **candidate revision** độc lập nếu cần.
5. **QC Freshness & Warning Acknowledge:**
   - `QCResult` gắn với `revision_id` cụ thể và có `is_stale: boolean` + `stale_reason`.
   - `POST /api/v1/projects/{id}/qc/acknowledge` nhận `{ revision_id, rule_id, role_id, reason }`.
6. **Asset Library & Export:**
   - `GET/POST/DELETE /api/v1/projects/{id}/assets` (phân loại `reference | motif | texture | custom_raster`, trả `dimensions`, `has_alpha`, `provenance`).
   - `POST /api/v1/projects/{id}/exports` (snapshot bất biến từ các revision đã duyệt, trả về `manifest.json`, danh sách artifact và kết quả verify ZIP reopen).

---

## 5. Các vấn đề Frontend còn mở
1. **Chưa đọc được 2 file báo cáo gốc của Codex** (*Technical Feasibility Assessment* và *Technical Spike Plan*) vì chưa có trong workspace.
2. **Bundling Font Offline:** Trong spike đang dùng CSS font stack fallback; khi vào `P5` cần bundle file `.woff2` của `Inter` và `JetBrains Mono` vào `frontend/src/assets/fonts/` để đảm bảo 100% offline.
3. **Tauri v2 + Python Sidecar:** Chưa tích hợp shell (chờ Codex kiểm chứng đóng gói Python sidecar + cơ chế port/auth loopback).
4. **Type & Peer-dep ở `P5`:** Cần pin phiên bản `@phosphor-icons/react` (hoặc giữ `phosphor.d.ts`) và kiểm tra tương thích `react-konva` với `react@19` để bỏ `--legacy-peer-deps` nếu có bản cập nhật chính thức.
5. **Accessibility & Visual Testing bổ sung:** Chưa chạy audit tự động (`axe-core`) và screen reader (NVDA); chưa chụp screenshot kiểm chứng cho tab Animation Studio và Light Theme.

---

## 6. Các task sẽ tiếp tục sau khi Backend được nghiệm thu (`P5` – `P6`)
- Tiếp tục **bắt buộc dùng skill `ui-ux-pro-max`** cho từng màn hình mới.
- **CG-501:** Thiết lập Frontend Production Shell, bundle local fonts, locale `vi.json`, API client typed theo Backend API Contract của Codex.
- **CG-502:** Xây dựng **Project Library** & **Concept Studio** (bao gồm Editable 17-Role Plan).
- **CG-503:** Nâng cấp **Role Studio** từ spike lên production (nối Revisions, Compare 17 role, Candidate revision cho role khóa, Backend render).
- **CG-504:** Nối **Animation Studio** với `AnimationSpec` và endpoint `decoded-frames` ANI thật từ Backend.
- **CG-505:** Xây dựng **QC Studio** (navigation tới role/frame lỗi, acknowledge warning theo revision) & **Export Center** (polling job thật, verify ZIP).
- **CG-506:** Full Keyboard/WCAG 2.2 AA audit (`axe-core` + NVDA), Windows DPI `100/125/150%` test, E2E workflow.
- **P6:** Tích hợp **Tauri v2 + Python Sidecar** theo kết quả spike của Codex.

# Báo cáo Nghiệm thu Phase 5 — Production Frontend Studio (`CG-501` → `CG-506`)

**Ngày:** 2026-12-01  
**Phạm vi:** `frontend/` tích hợp thật với Backend API v1 (`backend.serve`)  
**Trạng thái đề nghị:** **ĐẠT ĐIỀU KIỆN NGHIỆM THU PHASE 5** (các gate Windows OS/Packaging giữ nguyên trạng thái mở theo quy định).

---

## 1. Kết quả Build, Performance & Local-First Security
- **TypeScript Strict & Vite Production Build:** `npm run build` (`tsc -b && vite build`) **PASS (0 lỗi)**.
- **Code-Splitting (Performance §15):**
  - Trước tối ưu: `923.04 kB` (`gzip 265.23 kB`) trong 1 chunk.
  - Sau tối ưu (`React.lazy` + `manualChunks`):
    - Entry `index.js`: **`244.76 kB`** (`gzip 74.18 kB`, giảm ~73.5% initial JS).
    - `vendor-react.js`: `48.72 kB`, `vendor-ui.js`: `203.51 kB`, `vendor-konva.js`: `341.98 kB` (chỉ tải khi mở Role Studio).
    - Chunks lười theo workspace: `ConceptStudio` (`12.81 kB`), `RoleStudio` (`31.91 kB`), `AnimationStudio` (`21.82 kB`), `QCStudio` (`10.31 kB`), `ExportCenter` (`6.20 kB`), `SettingsView` (`2.59 kB`).
- **Offline & Security:** Bundle sẵn font WOFF2 (`@fontsource/inter`, `@fontsource/jetbrains-mono` có subset `vietnamese`) và Phosphor SVG icons; không gọi CDN ngoài; không nhúng token vào `VITE_*`, URL, log hoặc screenshot.

## 2. Kết quả Unit & Component Tests (`vitest run`)
**4 test files passed · 10/10 tests passed:**
- [client.test.ts](file:///e:/cursor-pack-generator/frontend/src/api/client.test.ts) (3 tests): 17 role IDs tiếng Việt, error mapping (`role_locked`, `revision_conflict`, `request_id`), `Idempotency-Key`.
- [animationSpecBuilder.test.ts](file:///e:/cursor-pack-generator/frontend/src/features/animation/animationSpecBuilder.test.ts) (2 tests): `AnimationSpec v1` cho `busy`/`working`/`link`, hỗ trợ frame count != 12, `sequence`/`rates` biến thiên, `pingpong`, `speed`/`phase_offset`.
- [workspaceStore.test.ts](file:///e:/cursor-pack-generator/frontend/src/app/store/workspaceStore.test.ts) (3 tests): Giữ context giữa các studio, zoom clamp `1..16`, notice queue.
- [RoleStatusBadges.test.tsx](file:///e:/cursor-pack-generator/frontend/src/components/RoleStatusBadges.test.tsx) (2 tests): Phân biệt `http-test-fixture` vs `Approved` thật, `Locked`, `Draft*`, `Warn`, `QC Error`.

## 3. Kết quả Browser E2E với Backend thật (`frontend/tests/e2e_cdp.mjs`)
Chạy Chrome Headless (`1440×900`) kết nối `vite preview` (`127.0.0.1:4173`) + `backend.serve` (`127.0.0.1:8765`) trên workspace sạch:
- Tạo project `Crystal Phase5 UI` qua Dialog → Lưu & chạy Rule-Based Planner → Generate 17/17 roles → Approve & Lock `pointer` → Tạo Candidate trên role khóa → Render thành công 3 ANI (`busy`, `working`, `link`) và phát `Decoded ANI Playback` → Chạy QC (`Blocking: 0, Warnings: 0`) → Export Preflight (`ready: true`) → Tạo và tải **Full Pack ZIP thật** (`226,675 bytes`).
- **Kiểm tra độc lập file ZIP ([crystal-phase5-full-pack.zip](file:///e:/cursor-pack-generator/frontend/acceptance/crystal-phase5-full-pack.zip)):**
  - Tổng cộng **29 files**, **0 file `.cur` độc lập**.
  - **17 PNG `48×48 RGBA`**, **1 Cover `512×512 RGBA`**, **3 decoded PNG previews**, **4 QC sheets** (`comparison` + 3 `animation-qc`), **`manifest.json`** đủ 17 roles.
  - **3 file `.ani`** (`busy`, `working`, `link`) giải mã qua `animation.codec.decode_playback` đều đạt `12 frames`.
  - *(Lưu ý: `http-test-fixture` được dùng cho bước approve hàng loạt 16 role còn lại trong script E2E tự động sau khi `pointer` và 3 animation được approve qua nút UI).*

## 4. Accessibility, DPI & Screenshot Nghiệm thu
- **DOM A11y Audit (trong Browser E2E):** `59` buttons (`0` nút thiếu label), `17` images (`0` thiếu `alt`), focus trap qua Radix Dialog, phím tắt có guard cho input/textarea, nút `Lên/Xuống` + ô nhập số thay thế drag-and-drop. *(NVDA screen reader & axe-core CLI full scan: chưa chạy).*
- **DPI & Responsive:** Đã kiểm chứng `1:1 Physical Pixel` (`48 / devicePixelRatio` CSS px) vs `CSS 48px` ở `100% / 125% / 150%` bằng Chrome DPR emulation.
- **Screenshots thực tế (`frontend/acceptance/screenshots/`):**
  - `01-project-library-empty-auth.png`, `02-concept-studio.png`, `03-role-studio-canvas.png`, `04-role-studio-revisions.png`, `05-animation-studio.png`, `06-qc-studio.png`, `07-export-center-preflight.png`, `08-export-center-ready.png`, `09-project-library-populated.png`, `10-settings.png`, `11-light-theme-role-studio.png`.

## 5. Các Gate còn mở (Không tự ý đánh dấu passed)
- Windows Automatic Playback.
- Windows loop timing.
- Windows cursor DPI thực tế (ngoài browser emulation).
- Cursor Studio Full Import.
- Desktop Packaging (Phase 6 — chưa triển khai).

## 6. Lệnh tái lập
```powershell
# 1. Build & Unit/Component Tests
cd e:\cursor-pack-generator\frontend
npm run build
npm test

# 2. Chạy Backend + Frontend dùng thực tế
$env:CURSOR_API_TOKEN = python -c "import secrets; print(secrets.token_urlsafe(32))"
python -B -m backend.serve --workspace backend/local-dev-workspace --port 8765 --origin http://127.0.0.1:5173
# (Terminal 2)
cd e:\cursor-pack-generator\frontend; npm run dev
```

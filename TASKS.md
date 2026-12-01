# TASKS — Roadmap có gate

Trạng thái: `[ ]` chưa làm, `[~]` đang làm (ghi bằng text IN_PROGRESS nếu renderer không hỗ trợ), `[x]` hoàn tất có bằng chứng, BLOCKED ghi lý do. Thực hiện tuần tự theo dependencies. Không bắt đầu phase sau nếu gate chưa duyệt. Mỗi task cập nhật PROGRESS.md.

## P0 — Feasibility đã duyệt, Technical Spike được phép

- [x] CG-001: Khảo sát máy Windows, Python/Node/GPU, workspace mới, license/dependency. Báo cáo môi trường và lựa chọn stack; không sửa dự án cũ.
- [x] CG-002: Đọc validator/import contract Cursor Studio ở chế độ read-only nếu được cấp quyền. Ghi commit/path, accepted PNG/ANI/manifest; nếu thiếu access ghi blocker.
- [~] CG-003: Spike ANI: tạo fixture 48×48 với alpha và hotspot; đối chiếu stride DWORD-aligned 384 vs legacy 288, anih fields, bytesInRes; decode độc lập, thử validator cũ/Windows nếu có. Gate: profile được xác minh hoặc xung đột được ghi và quyết định được duyệt.
- [ ] CG-004: Tìm và đọc `ui-ux-pro-max` trong Antigravity, chạy workflow theo skill, lưu design-system và brief UI; báo thiếu skill nếu không có.
- [~] CG-005: ADR lựa chọn renderer, canvas, local architecture, desktop packaging, AI adapter; phân tích cost và quality risk.

**Gate P0:** feasibility, MVP và kế hoạch spike đã duyệt. Technical Spike được duyệt có điều kiện. POC được phép với Pillow và profile DWORD 48 px.

## P1 — POC chất lượng (đã được phép)

- [x] CG-101: Khởi tạo repo độc lập, dev/test scripts và fixture assets hợp pháp; domain role enums, schema DesignSpec tối thiểu.
- [x] CG-102: Prototype 7 role đại diện pointer, precision, text, link, resize_horizontal, busy, working bằng vector/layer; export PNG thật.
- [x] CG-103: Tạo biến thể concept Crystal, Maple Leaf, Midnight Smoke; thử custom raster/chibi để đánh giá giới hạn. Không chỉ đổi palette.
- [x] CG-104: Render actual 48px, comparison sheet light/dark, hotspot overlay, visual normalization thử nghiệm; đo visual mass và alpha.
- [~] CG-105: So sánh kết quả với thiết kế thủ công tham chiếu, ghi thao tác cần sửa, thời gian render và đánh giá của người dùng. Báo cáo go/no-go cho từng strategy.

**Gate P1:** artifact thật cho các concept đại diện, người dùng duyệt chất lượng; nếu fail, sửa strategy trước khi mở rộng 17 role.

## P2 — Universal 17-role engine (đã phê duyệt)

- [x] CG-201: DesignSpec, RolePlan, Scene, Concept v2 và snapshot schema; Project/RoleRevision persistence theo P4.
- [x] CG-202: Asset importer PNG/SVG, alpha cleanup, reference vs motif, sanitized SVG, provenance.
- [x] CG-203: Geometry/template library đủ 17 ID; nhiều biến thể hình học; xác minh alternate/location/person.
- [x] CG-204: Style tokens, vector path, masks, compositing, motif placements; role-specific strategy và custom raster import.
- [x] CG-205: Supersampling/alpha-aware downsample và pixel-art mode; safe area, functional mask, visual normalization.
- [x] CG-206: Hotspot anchors, transform, integer quantization, manual override; test toàn bộ role.
- [x] CG-207: Planner rule-based + editable spec; analyzer palette/alpha/edge, không cần AI để core chạy.


- [x] CG-P2-WORKFLOW: Generate all/selected/one, scoped lock, variation, rerender, immutable export.
- [x] CG-P2-REGRESSION: 68 PNG, schema/geometry/hotspot, regression P1/P1.1 và evidence Windows/validator riêng.

**Gate P2:** kỹ thuật đã bàn giao, chờ người dùng nghiệm thu nghệ thuật và cho phép Phase 3.

## P3 — Universal Animation & ANI (đã được phê duyệt)

- [x] CG-301: Layer track model, periodic/keyframe interpolation, static functional lock, motion bounds.
- [x] CG-302: Orbit, sway, pulse, path-following; smoke và spider constraints; 12 frame loop.
- [x] CG-303: Render busy/working/link, kiểm tra static layer, fixed hotspot, seam, frame bounds.
- [x] CG-304: ANI encoder theo profile đã duyệt; independent decoder; unit test RIFF, stride, offsets, flags, rate/seq, malformed files.
- [x] CG-305: Decode preview frame đầu, so pixel PNG, tạo 3 QC sheets.
- [x] CG-306: Kiểm thử validator cũ và Windows smoke test nếu có môi trường; ghi rõ phần chưa thể test.

- [x] CG-P3-ACCEPTANCE: 12 ANI chính, test A–J, regression đầy đủ và tài liệu handoff.

**Gate P3:** bộ kỹ thuật bàn giao, chờ nghiệm thu chuyển động ở 48 px và phê duyệt Phase 4. Các gate chưa xác minh xem docs/animation/phase3.md.

## P4 — Project, Storage, QC và Export (đã phê duyệt)

- [x] CG-401: SQLite metadata + filesystem immutable asset; save/load/duplicate, backup/restore, schema migration.
- [x] CG-208: Revisions/lock và regenerate riêng; test no overwrite, seed/cache, stale job.
- [x] CG-402: Local jobs/cancel/retry, concurrency giới hạn, atomic write, crash recovery, cache.
- [x] CG-403: QC technical rules và visual warnings, dependency invalidation, approval snapshot.
- [x] CG-404: Cover 512×512 từ asset thật, transparent/minimal option; comparison 17 role.
- [x] CG-405: Manifest schema/hash, export single/subset/full/source, ZIP staging và verify reopen; không CUR riêng.
- [x] CG-406: E2E CLI tạo pack, save/reload/export; thử lỗi file, permission, interrupted job.

- [x] CG-407: Versioned API, OpenAPI, JSON Schema, ví dụ và error semantics.
- [x] CG-408: E2E qua API thật và CLI, nghiệm thu backend.
- [x] CG-409: Handoff Antigravity gồm hướng dẫn local, data model, workflow, state/error guide, project mẫu và artifact thật.

**Gate P4:** offline Application E2E, recovery, QC và ZIP đã kiểm. Phase 4 đã được phê duyệt có điều kiện. CG-407/CG-408 đã có bộ bằng chứng HTTP và tài liệu, chờ người dùng nghiệm thu Backend. Frontend production vẫn chờ.

## P5 — Studio UI (đang triển khai theo Backend Handoff)

- [x] CG-501: Duyệt output ui-ux-pro-max; design tokens, local fonts, API client từ `api.generated.ts`, AppShell, panels, locale `vi`.
- [x] CG-502: Project Library (CRUD, search, sort, backup) + Concept Studio (assets, palette, capabilities, rule-based planner, 17-role plan).
- [x] CG-503: Role Studio 17 role, 6 trạng thái độc lập, Konva Canvas Editor, Actual 48×48 DPI preview, draft/revision/compare/approve/lock.
- [x] CG-504: Animation Studio (Dynamic Motion Parameter Inspector từ capabilities, continuous/step timeline, decoded ANI playback).
- [x] CG-505: QC Studio (17-role grid, comparison sheet, issue navigation, warning ack) + Export Center (preflight, snapshot ZIP download).
- [x] CG-506: Unit/component tests (10/10 pass), production build code-split (`244.76 kB` entry), Browser E2E với Uvicorn thật tạo & verify Full Pack ZIP 29 files, 11 screenshots nghiệm thu; NVDA & Windows OS gates giữ mở.

**Gate P5:** Workflow từ concept → 17 PNG → 3 ANI → QC → Full Pack ZIP đã chạy thật qua Browser UI và Backend API v1 (`frontend/acceptance/`). Chờ người dùng nghiệm thu Phase 5 trước khi mở Phase 6.

## P6 — Local Web Deployment & Personal Workspace (chuyển hướng từ Desktop Packaging)

- [x] CG-601 (DEFERRED — Desktop Packaging): Đã cài Rust (`1.100.1` trên `E:\DevTools\Rust`) và PyInstaller (`6.22.3`); Desktop Packaging (Tauri/Windows SDK/Installer) chuyển sang **Deferred** theo quyết định chuyển sang Local Web Application.
- [x] CG-602: PyInstaller Sidecar (`release/sidecar/cursor-backend/cursor-backend.exe`, `71.41 MB`) đã build & kiểm thử; chế độ mặc định Local Web chạy trực tiếp từ `.venv-pack` để dễ cập nhật.
- [x] CG-603: Unified Local Server (`backend.serve --web-dir frontend/dist` tại `127.0.0.1:8765`, SPA fallback không đè `/api/`) + Automatic Local Auth (`POST /local-auth/bootstrap` kiểm tra `Sec-Fetch-Site: same-origin` / `Origin`).
- [x] CG-604: One-click Launchers (`Start-Cursor-Generator.bat`, `Stop-Cursor-Generator.bat`, `Build-Frontend.bat`, `scripts/launcher.py` hỗ trợ Edge/Chrome App Mode, workspace cá nhân `personal-workspace/`) + Restore Backup UI.
- [x] CG-605: E2E Local Web (`e2e_local_web.mjs`): kiểm tra cross-site `403`, unauth `401`, auto-auth không cần nhập token, SPA reload `/roles`, tạo concept thứ 2 (`pixel`), start/stop sạch.
- [ ] CG-606 (Compatibility Gates mở): Windows ANI automatic playback, Windows cursor DPI thực tế, và Cursor Studio Full Import (theo dõi riêng).

**Gate P6:** bản cài chạy trên Windows thực, đủ bằng chứng test; nếu môi trường thiếu, ghi blocker và không gọi release hoàn chỉnh.

## P7 — Optional sau MVP

- [ ] CG-701: AI Provider Adapter cho planning/asset generation, explicit consent, budget, cache và fallback; so sánh chất lượng trước/sau.
- [ ] CG-702: Custom motif/template/preset library, batch generation, color variations.
- [ ] CG-703: Full 17 animation, advanced keyframes, plugin API.
- [ ] CG-704: Import/publish bridge với Cursor Studio chỉ khi dự án riêng đã ổn định và có yêu cầu mới được duyệt.

## Task report template

ID / status / phạm vi / dependencies / file thay đổi / commands và kết quả test / artifact path / lỗi & giới hạn / quyết định cần duyệt / next task. Ước lượng công sức và chi phí chỉ sau spike P0; ghi giả định, không hứa lịch chưa có dữ liệu.

## Cập nhật theo phê duyệt Phase 0

- [~] CG-SPIKE-RENDER — mẫu Crystal, Maple Leaf, Midnight Smoke, Chibi Link và precision.
- [~] CG-SPIKE-PACKAGING — sidecar và launcher kỹ thuật, phối hợp Antigravity.

Phase 0 đã được người dùng duyệt. P1 đã được phê duyệt có điều kiện. Gate P1 vẫn chờ nghiệm thu của người dùng. Resize đại diện dùng resize_horizontal.

## Backend First Development

Backend First Development. Trình tự bắt buộc sau gate POC: Core Rendering → 17-role Generator → Style/Motif → Animation → ANI → Project Management → Revision/Storage → QC → Export → Backend API → Backend E2E → Frontend Handoff → Frontend production. Trong P2, thực hiện CG-201/202/205/206 trước CG-203/207, rồi CG-204. Chuyển CG-208 sang P4 sau persistence. Trong P4 làm project management và storage trước QC/export, rồi chốt API và E2E. P5 production phụ thuộc nghiệm thu Backend E2E và handoff. P6 Packaging chạy độc lập khi có dependency; giữ gate riêng cho phát hành desktop. P1 dùng một pipeline chung và giữ 7 role × 3 concept, chibi và bài thử hẹp alternate/location/person.

Spike ANI và Render đã có revision 2 và bằng chứng DrawIconEx. Overlay thời gian Windows tự động và full import giữ gate riêng. Packaging chờ dependency và không chặn backend. Xem docs/spikes/backend-first-followup.md.

P1 có bộ bàn giao tại poc/delivery. Test A–E, 21 PNG chính, bốn mẫu bổ sung và bốn ANI đã chạy. CG-105 chờ đánh giá nghệ thuật và baseline công thao tác tay. Xem docs/poc/phase1.md.

## P1.1 — Refinement và generalization

- [x] P1.1-01: Working Smoke v2, ANI/preview/GIF/frame sheets, hotspot/mask regression.
- [x] P1.1-02: Rà 25 asset ở 1× và 4×, thẻ ẩn nhãn, tách technical, visual và user approval.
- [x] P1.1-03: Concept Input v1, image analyzer, rule planner, override và Emerald Vine mới.
- [x] P1.1-04: Regression A–E sạch, ZIP và checksum khóa Phase 1, kiểm Windows/validator theo gate độc lập.
- [x] P1.1-05: Mẫu Windows read-only cho Alternate/Location/Person/Move/Precision và đề xuất mở rộng 17 role.

**Gate P1.1:** chờ người dùng nghiệm thu nghệ thuật và phạm vi Planner. Phase 2 đã được duyệt ở lượt tiếp theo. Tài liệu docs/poc/phase11.md và artifact poc/phase11-final.

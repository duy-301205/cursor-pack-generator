# TASKS — Roadmap có gate

Trạng thái: `[ ]` chưa làm, `[~]` đang làm (ghi bằng text IN_PROGRESS nếu renderer không hỗ trợ), `[x]` hoàn tất có bằng chứng, BLOCKED ghi lý do. Thực hiện tuần tự theo dependencies. Không bắt đầu phase sau nếu gate chưa duyệt. Mỗi task cập nhật PROGRESS.md.

## P0 — Feasibility đã duyệt, Technical Spike được phép

- [x] CG-001: Khảo sát máy Windows, Python/Node/GPU, workspace mới, license/dependency. Báo cáo môi trường và lựa chọn stack; không sửa dự án cũ.
- [x] CG-002: Đọc validator/import contract Cursor Studio ở chế độ read-only nếu được cấp quyền. Ghi commit/path, accepted PNG/ANI/manifest; nếu thiếu access ghi blocker.
- [~] CG-003: Spike ANI: tạo fixture 48×48 với alpha và hotspot; đối chiếu stride DWORD-aligned 384 vs legacy 288, anih fields, bytesInRes; decode độc lập, thử validator cũ/Windows nếu có. Gate: profile được xác minh hoặc xung đột được ghi và quyết định được duyệt.
- [ ] CG-004: Tìm và đọc `ui-ux-pro-max` trong Antigravity, chạy workflow theo skill, lưu design-system và brief UI; báo thiếu skill nếu không có.
- [~] CG-005: ADR lựa chọn renderer, canvas, local architecture, desktop packaging, AI adapter; phân tích cost và quality risk.

**Gate P0:** feasibility, MVP và kế hoạch spike đã duyệt. Kết quả spike và ADR chờ duyệt trước POC.

## P1 — POC chất lượng (depends P0)

- [ ] CG-101: Khởi tạo repo độc lập, dev/test scripts và fixture assets hợp pháp; domain role enums, schema DesignSpec tối thiểu.
- [ ] CG-102: Prototype 7 role đại diện pointer, precision, text, link, resize_horizontal, busy, working bằng vector/layer; export PNG thật.
- [ ] CG-103: Tạo biến thể concept Crystal, Maple Leaf, Midnight Smoke; thử custom raster/chibi để đánh giá giới hạn. Không chỉ đổi palette.
- [ ] CG-104: Render actual 48px, comparison sheet light/dark, hotspot overlay, visual normalization thử nghiệm; đo visual mass và alpha.
- [ ] CG-105: So sánh kết quả với thiết kế thủ công tham chiếu, ghi thao tác cần sửa, thời gian render và đánh giá của người dùng. Báo cáo go/no-go cho từng strategy.

**Gate P1:** artifact thật cho các concept đại diện, người dùng duyệt chất lượng; nếu fail, sửa strategy trước khi mở rộng 17 role.

## P2 — Core 17-role engine (depends P1)

- [ ] CG-201: Hoàn thiện schema Project/Asset/DesignSpec/RoleRevision/Layer và validation.
- [ ] CG-202: Asset importer PNG/SVG, alpha cleanup, reference vs motif, sanitized SVG, provenance.
- [ ] CG-203: Geometry/template library đủ 17 ID; nhiều biến thể hình học; xác minh alternate/location/person.
- [ ] CG-204: Style tokens, vector path, masks, compositing, motif placements; role-specific strategy và custom raster import.
- [ ] CG-205: Supersampling/alpha-aware downsample và pixel-art mode; safe area, functional mask, visual normalization.
- [ ] CG-206: Hotspot anchors, transform, integer quantization, manual override; test toàn bộ role.
- [ ] CG-207: Planner rule-based + editable spec; analyzer palette/alpha/edge, không cần AI để core chạy.
- [ ] CG-208: Revisions/lock và regenerate riêng; test no overwrite, seed/cache, stale job.

**Gate P2:** đủ 17 PNG cho ba concept, test geometry/alpha/hotspot pass, role khóa giữ nguyên hash, visual review đạt.

## P3 — Animation & ANI (depends P2 và CG-003)

- [ ] CG-301: Layer track model, periodic/keyframe interpolation, static functional lock, motion bounds.
- [ ] CG-302: Orbit, sway, pulse, path-following; smoke và spider constraints; 12 frame loop.
- [ ] CG-303: Render busy/working/link, kiểm tra static layer, fixed hotspot, seam, frame bounds.
- [ ] CG-304: ANI encoder theo profile đã duyệt; independent decoder; unit test RIFF, stride, offsets, flags, rate/seq, malformed files.
- [ ] CG-305: Decode preview frame đầu, so pixel PNG, tạo 3 QC sheets.
- [ ] CG-306: Kiểm thử validator cũ và Windows smoke test nếu có môi trường; ghi rõ phần chưa thể test.

**Gate P3:** 3 ANI mỗi concept, binary tests pass, preview khớp pixel, visual loop được duyệt; không gọi tương thích nếu chưa test.

## P4 — Persistence, QC, export (depends P3)

- [ ] CG-401: SQLite metadata + filesystem immutable asset; save/load/duplicate, backup/restore, schema migration.
- [ ] CG-402: Local jobs/cancel/retry, concurrency giới hạn, atomic write, crash recovery, cache.
- [ ] CG-403: QC technical rules và visual warnings, dependency invalidation, approval snapshot.
- [ ] CG-404: Cover 512×512 từ asset thật, transparent/minimal option; comparison 17 role.
- [ ] CG-405: Manifest schema/hash, export single/subset/full/source, ZIP staging và verify reopen; không CUR riêng.
- [ ] CG-406: E2E CLI tạo pack, save/reload/export; thử lỗi file, permission, interrupted job.

**Gate P4:** core chạy offline, export đầy đủ và tái tạo được từ project, lỗi kỹ thuật chặn final export.

## P5 — Studio UI (depends P1 design approval, core APIs từng phần)

- [ ] CG-501: Duyệt output ui-ux-pro-max; design tokens và component states, AppShell, panels, locale.
- [ ] CG-502: Project Library + Concept Studio + editable 17-role plan.
- [ ] CG-503: Role Studio grid, actual-size preview, canvas, layer inspector, revisions, lock, compare.
- [ ] CG-504: Animation Studio timeline, controls, keyframe, decoded playback, frame inspector.
- [ ] CG-505: QC Studio issue navigation + visual approval, Export Center real jobs/files.
- [ ] CG-506: Keyboard/accessibility, contrast, layout/scaling, empty/loading/error states; E2E workflows.

**Gate P5:** người dùng hoàn thành workflow từ concept đến ZIP bằng UI, không fake data, thiết kế được duyệt.

## P6 — Desktop distribution và release (depends P4/P5)

- [ ] CG-601: Spike/implement desktop shell đã duyệt, bundled backend startup/shutdown, loopback security.
- [ ] CG-602: Windows packaging/installer, local storage paths, log, update strategy không auto deploy.
- [ ] CG-603: Clean-machine install, offline workflow, import thủ công vào Cursor Studio trên môi trường test được phép.
- [ ] CG-604: README vận hành, troubleshooting, backup, known limitations; release candidate và acceptance checklist.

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

Phase 0 đã được người dùng duyệt. Chỉ chuyển POC đầy đủ sau khi người dùng duyệt artifact, bằng chứng và ADR của spike. Resize đại diện dùng resize_horizontal.

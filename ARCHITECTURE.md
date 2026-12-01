# ARCHITECTURE — Cursor Pack Generator

**Trạng thái:** kiến trúc lõi đã duyệt, Pillow baseline và profile ANI DWORD đã duyệt cho POC. Đọc PRD.md và RULES.md trước.

## 1. Quyết định nền tảng

Local-first, Windows-first, single-user, repository độc lập. Đề xuất React + TypeScript + Vite cho editor; Python + FastAPI cho orchestration/render; Pillow + NumPy, SVG renderer (CairoSVG/resvg/Skia chọn sau spike), OpenCV nếu có nhu cầu CV; SQLite quản lý metadata và filesystem lưu asset. Konva hoặc Fabric cho canvas, chọn một sau POC layer/hotspot. **Quyết định Phase 6 (2026-12-01):** Chuyển sang **Unified Local Web Application** (`backend.serve --web-dir frontend/dist` tại `http://127.0.0.1:8765`, tự động xác thực cùng origin qua `POST /local-auth/bootstrap`, khởi động một chạm bằng `Start-Cursor-Generator.bat`); hoãn (Deferred) Desktop Packaging (Tauri/Windows SDK/Installer). Không cài đồng thời mọi thư viện. Pin phiên bản sau khảo sát môi trường và license.

## 2. Boundary và luồng

```mermaid
flowchart TD
 A[Concept + references + motifs] --> B[Analyzer / Design Planner]
 B --> C[Versioned Design Specification]
 C --> D[Role builder + renderer]
 D --> E[Role Studio / approval]
 E --> F[Layered Animation Engine]
 F --> G[ANI encoder + independent decoder]
 G --> H[QC technical + visual]
 H --> I[Export staging + atomic ZIP]
 I --> J[Manual import Cursor Studio]
 K[Optional AI provider adapter] --> B
 K --> D
```

UI không phải nguồn chân lý cho PNG/ANI. Backend render quyết định final; preview UI phải hiển thị artifact thực hoặc ghi rõ bản nháp. AI chỉ tạo plan/asset ứng viên, không được tự xuất binary hoặc thay role đã khóa. Render engine độc lập với HTTP và SQLite, gọi được bằng CLI để test.

## 3. Cấu trúc repository đề xuất

```text
cursor-pack-generator/
  PRD.md ARCHITECTURE.md DESIGN.md RULES.md TASKS.md PROGRESS.md
  frontend/src/{app,features,components,editor,api,styles}/
  backend/app/{api,domain,services,storage,jobs,providers}/
  backend/engine/{planning,roles,styling,rendering,animation,hotspots,ani,qc,export}/
  backend/engine/templates/
  backend/tests/{unit,integration,golden,fixtures}/
  contracts/          # JSON Schema, versioned API/output contracts
  design-system/      # kết quả skill ui-ux-pro-max
  scripts/            # bootstrap, dev, test, package
  docs/               # ADR, spike, QC reports
  sample-projects/    # asset mẫu có quyền sử dụng
```

Runtime data ngoài source (thư mục người dùng chọn hoặc AppData), không commit SQLite, secrets, project cá nhân hoặc export. Không nhúng đường dẫn ổ đĩa tuyệt đối vào manifest.

## 4. Domain model và contract

- Project: UUID, title, slug, schema_version, revision, timestamps, trạng thái.
- Asset: content hash, relative path, format/dimensions, provenance/license, loại reference/motif/texture, alpha info.
- DesignSpec: style tokens, concept, seed, role plans, renderer version, reference IDs.
- RoleRevision: role ID, parent revision, render params, layer graph, hotspot anchor, final hotspot, asset hash, approval/lock state.
- AnimationSpec: role ID, base revision, layers/tracks, loop timing, seed, motion bounds.
- Job: id, input revision, state, progress, cancel flag, error, artifact IDs.
- QCResult: revision/export hash, rule ID, severity, measured data, status, visual approval.
- Export: immutable snapshot of approved revisions, format version, checksum.

Ví dụ DesignSpec (minh họa, schema đầy đủ phải được version hóa; danh sách roles dưới đây chỉ là trích đoạn):

```json
{
  "schema_version": 1,
  "slug": "midnight-smoke",
  "concept": "Dark organic smoke with sharp readable silhouettes",
  "seed": 42,
  "style": {"palette": ["#282733", "#A6A3BA", "#E1DFEB"], "outline_px": 1.5, "pixel_art": false},
  "roles": {
    "pointer": {"template": "organic-arrow", "anchor": "tip", "layers": []},
    "working": {"template": "organic-arrow", "anchor": "tip", "animation": "smoke-sway", "layers": []}
  }
}
```

Layer có ID ổn định, type (path/raster/group/effect), asset ref, transform, opacity, z-order, mask, semantic tag (functional/decorative), locked, optional animation track. Tọa độ canonical 48×48, pixel origin top-left, hotspot integer zero-based 0..47; lưu anchor float trong thiết kế và chuyển đổi sau final transform. Validate schema đầu vào; migration version có backup, không tự hủy dữ liệu.

## 5. Rendering và sáng tạo

Planner chọn strategy theo role: procedural/vector, layered compositing, custom raster/AI-assisted. Template là constraint hình học và anchor, không phải bắt buộc dùng cùng silhouette. Có thể tạo nhiều biến thể, lưu seed và actual generated asset. Analyzer màu/alpha/edge bằng thuật toán; semantic/style nhận từ người dùng hoặc provider. Không tuyên bố deterministic đối với AI; cache output gốc. Render vector ở 4× hoặc 8× rồi downsample alpha-aware; pixel art dùng lưới phù hợp và nearest-neighbor. Tách functional mask khỏi decorative mask; normalize dựa trên visual mass, alpha coverage, bbox main object, không scale toàn bộ vì một hạt trang trí xa. Duy trì transform cho anchor. Đo chất lượng ở 48 px, không chỉ ảnh zoom. Duy trì anchor nối vật lý giữa layer (sợi tơ, cành, khói).

## 6. Animation

Render từng frame từ cùng một scene bất biến, dùng phase `2π*i/12` với i=0..11; không lặp frame 0 ở cuối. Track periodic/keyframe, easing, Bézier và motion constraint. Static functional layer giữ nguyên transform và pixel; nếu effect phủ lên vùng chức năng, kiểm tra mask/layer và tránh che hotspot. Busy có lõi cố định nếu có; motif phụ có thể orbit theo concept. Working pointer và Link hand đứng yên. Preview playback dùng đúng timing xuất. Kiểm tra mọi frame và seam 11→0; so sánh seam với bước lân cận, không yêu cầu 11 bằng 0. Mặc định 12 frame, 6 jiffies/frame (100 ms). Full 17 animation là extension, không MVP.

## 7. ANI binary contract

Dùng little-endian. RIFF size = tổng file trừ 8, type ACON. Chunk length không tính padding; padding 1 byte nếu lẻ. `anih` payload 36 byte (9 DWORD): cbSizeOf=36, cFrames=12, cSteps=12, cx/cy/bitCount/planes theo profile được validator chấp nhận, JifRate=6, flags AF_ICON=1 (không AF_SEQUENCE nếu không seq). Kiểm tra profile anih thực tế trước khi chốt các trường còn lại; không đoán tương thích. `LIST` type `fram` chứa 12 `icon` chunks với CUR nội bộ. Không seq/rate nếu phát tuần tự tốc độ chung; nếu có seq/rate phải khớp cSteps, index hợp lệ, flags đúng.

Mỗi CUR nội bộ theo profile DWORD-aligned đã duyệt cho POC: ICONDIR reserved=0, type=2, count=1; ICONDIRENTRY width=48 height=48, colorCount=0 reserved=0, hotspot x/y WORD, bytesInRes=9640, imageOffset=22. DIB BITMAPINFOHEADER 40 byte, width=48, height=96 (XOR+AND), planes=1, bitCount=32, BI_RGB=0, biSizeImage=9600; XOR stride=192, 48 dòng bottom-up BGRA =9216 byte; AND stride=((48+31)//32)*4=8, 48 dòng bottom-up MSB-first=384 byte. AND bit=1 khi alpha=0, padding zero.

**Profile POC đã duyệt.** DWORD stride 8, AND 384, biSizeImage 9600 và bytesInRes 9640. Các số legacy 288/9504 đã bị loại khỏi profile POC. Preview giải mã bước phát đầu tiên, canonical RGBA đặt RGB=0 khi alpha=0. Windows Automatic Playback, cursor DPI, Cursor Studio Full Import và desktop packaging vẫn chưa xác minh. Không xuất CUR riêng.

## 8. API và job

API đề xuất (local, versioned): `/api/v1/projects` CRUD; `/projects/{id}/plan`; `/roles/{role}/generate` và `/revisions/{id}/approve|lock`; `/animations/{role}/render`; `/qc`; `/exports`; `/jobs/{id}` status/cancel. Định danh project trong mọi truy cập tài nguyên; generation/exports trả job ID, UI polling hoặc SSE sau spike. Trạng thái queued/running/succeeded/failed/canceled; snapshot input revision; kết quả stale không ghi đè revision mới. Retry idempotent theo input hash; cache theo source hash + spec + seed + renderer version. MVP worker local giới hạn concurrency, không cần Redis/Celery khi chưa có chứng cứ. Atomic write temp→rename; crash recovery và dọn temp an toàn.

## 9. Storage, bảo mật, AI

SQLite transaction cho metadata, immutable files theo hash, workspace backup/restore và schema migration có test. Local API bind loopback; token phiên local nếu cần, CORS allowlist, không mở LAN mặc định. Kiểm tra file magic, kích thước, decompression limits; sanitize SVG (không script/external resource), chống path traversal/ZIP slip, không shell interpolate input. AI adapter nhận tài liệu được chọn, có explicit consent và ngân sách; secrets qua OS credential store/env phù hợp, không lưu key trong manifest/log. Offline core render/import/export luôn hoạt động; AI unavailable phải có fallback rõ ràng.

## 10. QC và export

QC deterministic: schema, role count, dimensions, alpha, safe bounds, hotspot semantic anchor (không bắt mọi tâm phải opaque), animation timing/stride/offset/chunk length, independent decode, preview pixel equality, archive names/checksum. Visual QC hỗ trợ warnings + human approval; không dùng threshold cứng duy nhất cho mọi hình. Export snapshot phải còn khớp revision đã duyệt; staging → validate → ZIP → verify reopen → publish atomic. Manifest ghi role, hotspot, PNG/ANI paths, timing, schema version, hashes, source revision. Không tự động truyền sang Cursor Studio. Đối chiếu validator cũ read-only khi có quyền; ghi exact commit và fixture result.

## 11. Test và ADR

Unit cho geometry, alpha, transforms, path/masks, RIFF, stride; property test bounds và encode/decode; malformed input fixtures; golden image test có tolerance được giải thích; integration job/lock/save/export; UI keyboard và preview; Windows smoke test bằng artifact thực khi môi trường có sẵn. ADR bắt buộc cho renderer, shell, ANI profile, AI integration, storage, canvas editor. Không coi POC đạt nếu chỉ chạy một concept hoặc chỉ tạo mockup.

## Cập nhật theo phê duyệt Phase 0

Polling ưu tiên, SSE tùy nhu cầu. Approval và acknowledgement gắn revision, artifact và rule version. Role khóa vẫn sinh candidate riêng, giữ nguyên revision đang dùng. Timeline liên tục, 12 × 6 chỉ là profile export mặc định. Decoded playback phân biệt index frame vật lý, step và thời lượng. Contract production chờ hai Agent thống nhất.

## Backend First Development

Backend First: kiểm thử engine qua CLI/harness và API thật. Sau POC được duyệt phát triển theo thứ tự Core Rendering → 17-role Generator → Style/Motif → Animation → ANI → Project Management → Revision/Storage → QC → Export → Backend API → E2E → Handoff. API versioned OpenAPI và JSON Schema cần ví dụ, lỗi, conflict, progress, draft/committed, URL asset, sáu trục role, timeline có physical frames và playback steps, QC và export manifests. Giữ contract UI mở cho đến khi đối chiếu báo cáo UX và kiểm chứng backend. Tauri là ứng viên độc lập với gate backend.

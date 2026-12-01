# Phase 4 — Backend ứng dụng local

## Bàn giao

Project Crystal đi từ PNG reference/motif, DesignSpec và 17 RolePlan đến 17 PNG, ba animation và ZIP 29 file. Cùng workflow kiểm Arcade với SVG motif và export một role. Sample database và kho object nằm trong workspace backup phục hồi được. Bản Full Pack là **fixture tích hợp**. Các quyết định visual trong fixture do actor integration-test-fixture ghi để kiểm policy. Người dùng chưa duyệt nghệ thuật.

## Tổ chức code

- backend/service.py quản lý Project, asset, revision, draft, lock và approval.
- backend/store.py là SQLite v1 với migration từ schema 0 trong transaction, WAL, FK, BEGIN IMMEDIATE cho mutation và ID UUID. Artifact lớn ở filesystem theo SHA-256, không lưu BLOB lớn trong SQLite. File được ghi, fsync và rename trước khi metadata commit. Quá trình lỗi có thể để file không tham chiếu, song không commit revision thiếu file.
- backend/jobs.py là Application facade dùng chung CLI và API tương lai. Job có input snapshot, target slots, progress theo số role/stage thật, timeline events, cancellation và retry tạo snapshot mới. SQLite chỉ cho một job running tại thời điểm claim. Recovery là thao tác explicit khi đã xác nhận worker cũ dừng.
- backend/quality.py có QC registry versioned, blocking errors và warning, measured values, revision/hash và evidence từ engine. Visual review riêng. QC freshness kết hợp concept, các revision trong scope và rule versions. Warning acknowledgement gắn report, issue, revision, artifact hash và rule version.
- backend/export.py tạo snapshot, thumbnail và sheet từ asset thật, lưu export history và publish ZIP đã reopen verify. backend/backup.py backup online SQLite và object SHA, restore sang workspace mới sau validation.
- Role/Animation Engine được gọi trực tiếp từ Application, không có SQLite trong engine. CLI là adapter JSON. HTTP production và frontend thuộc gate sau.

## Trạng thái và scope

- Project có 17 slot ban đầu, cho phép chưa render hoặc còn lỗi. Create, list, open, update/rename, duplicate, archive và soft delete. Duplicate sao chép current content sang revision mới cùng blob immutable; quyết định approval/lock không được chuyển sang bản sao.
- Asset import kiểm magic/decode, budget PNG 1024px và SVG whitelist. Lưu provenance và hash, asset ID ổn định. Thay asset qua key không đổi file nguồn. Lịch sử revision giữ references cũ. Dọn blob orphan xác nhận explicit từng hash qua service, loại bỏ metadata trước, sau đó chỉ xóa file dưới write lock nếu blob chưa được đăng ký lại. Crash staging thư mục tạm là dữ liệu không tham chiếu, không xóa tự động khi recover.
- Revision bất biến. Restore chỉ đổi con trỏ current về revision đã có, history vẫn giữ. Role thay đổi thì clear con trỏ animation nếu base không còn phù hợp. Approval ràng buộc hash và actor; candidate không tự kế thừa. Draft có base và version, hỗ trợ override hoặc scene JSON và animation spec. Preview draft tạo candidate; commit thành công mới xóa draft. Giữ draft qua restart.
- Job xuất bản revision kiểm lại project version/draft version; nếu khác, giữ candidate với conflict reason. Project version là guard bảo thủ, bao gồm thay đổi metadata và lock. Hủy hoặc fail giữ nguyên current. Export luôn dùng snapshot cố định đã kiểm khi enqueue, không tự đổi sang node mới.
- Single/Selected xuất PNG với QC tươi, không cần đủ 17 role. Animation xuất ANI, PNG role trùng decoded preview và sheet. Full yêu cầu 17 role, ba ANI bắt buộc, QC tươi, không blocking errors, warning đã xác nhận và quyết định visual cho các revision được dùng. Source scope gồm config và snapshot revision đang chọn với asset; workspace backup là định dạng phục hồi cả SQLite/history. Source ZIP không phải file upload Cursor Studio.
- Full naming dùng slug-role-48.png, slug-role-compatible.ani, role-preview.png, slug-cover-512.png, slug-comparison-17-cursors.png và slug-role-animation-qc.png. Bundle 29 file chưa kèm tài liệu nghiệm thu. Role động dùng decoded first-step cho PNG cuối. Reopen check CRC, membership, paths, hash, PNG, ANI sequence, preview/hotspot, timing 12×6 và CUR prohibition.
- Cover vector dựng trực tiếp từ scene ở kích thước cover, hỗ trợ span, position, padding, nền và title. Custom raster chức năng cần user-supplied artwork đủ độ phân giải. Profile cover hiện xử lý vector fills/outline/opacity cơ bản; texture/gradient phong cách chưa tái hiện đầy đủ. Sheet dùng pixel thật và ghi tên role / playback step.

## Chạy lại

```powershell
python -B -m backend.verify --out backend/reproduce4
python -B -m backend --workspace backend/reproduced-workspace restore backend/acceptance/sample-workspace-backup.zip
python -B -m backend --workspace backend/reproduced-workspace list
python -B -m backend --workspace backend/reproduced-workspace integrity
python -B -m backend --workspace backend/reproduced-workspace verify-export backend/acceptance/crystal-17-roles-complete.zip
python -B -m animation.verify --out backend/regression-replay --scratch backend/regression-work --regression
```

Tạo project: CLI create với tên và engine/samples/crystal.json, asset để đăng ký PNG/SVG, plan để xem đề xuất. enqueue generate, sau đó run theo job ID. Các lệnh draft/draft-save/draft-preview, approval, lock, qc, ack, enqueue export và download dùng cùng ID ứng dụng. Chạy python -m backend --help và help theo subcommand. Tham khảo backend/verify.py để thấy toàn bộ workflow thực, gồm job payload cho animation/export.

## Kiểm thử và gate

E2E có duplicate, import, plan, draft reopen ở tiến trình khác, revision, candidate lock, approve, 3 animation, decoded playback, warning acknowledgement, 5 export scopes, full ZIP reopen, SQLite reopen và backup restore. Failure paths có blocking missing blob, SVG sai, revision conflict, write error thật trong filesystem, stale job/QC, cancel queued/running, cancel sau khi ZIP đã verify, worker process dừng trước commit, migration collision rollback và backup thiếu object. Regression Phase 1–3 chạy riêng, giữ checksum artifact.

Kích thước workspace backup hiện giới hạn 256 MiB. Restore cần đích mới; không merge hai workspace đang tồn tại. Đích export ngoài workspace dùng hardlink atomic no-overwrite trên filesystem local hỗ trợ hardlink như NTFS. CLI cần chạy run riêng sau enqueue; HTTP worker, batch import background và transactional publish qua server chưa thuộc gate này.

Ba ANI trong Full Pack được thử với Windows LoadImageW/GetIconInfo, DrawIconEx từng step và Cursor Studio validator harness read-only. Không khẳng định Full Import. Windows Automatic Playback, Windows loop timing, Cursor DPI, Cursor Studio Full Import và Desktop Packaging chưa xác minh. Duyệt kỹ thuật Phase 4 và quyết định nghệ thuật vẫn chờ người dùng.

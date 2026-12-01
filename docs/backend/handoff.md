# Handoff ứng dụng local cho Antigravity

Application facade tại backend.jobs.Application. CLI và integration test gọi cùng service. HTTP/OpenAPI production chờ gate Backend API & E2E.

- **Projects/Assets**. IDs opaque UUID, version cho update, status active/archived/deleted, schema_version, created/updated và thumbnail blob ID. Object content là SHA-256, không đưa path nội bộ ra UI. Asset declarations phân biệt reference và render kinds. plan trả DesignSpec/RolePlan thực.
- **Role states**. Mỗi slot có current và animation revision IDs độc lập với lock. Candidate và stale state thuộc revision/job. Approval theo revision + artifact hash, visual status/actor/at. Restore bằng select revision với optimistic project version; animation phải cùng base.
- **Drafts**. Có id, role, kind, base, version và data. Update/discard dùng version; chỉ commit job thành công và không stale mới dọn draft. UI undo/redo local tiếp tục dùng patch hoặc snapshot scene. Draft preview là candidate không cập nhật current.
- **Polling**. enqueue trả ID, run do worker local, job trả state/stage/done/total/events/error. Chuyển cancel tại checkpoint. retry tạo job ID và snapshot mới. Mẫu error là {code, message, details, retryable}. Một số lỗi filesystem từ API thô còn cần normalize tại HTTP boundary.
- **QC/Export**. Report theo scope, revision, asset, rule version. Freshness, warning reason, approval độc lập. Full invokes strict policy, preview/subset không cần đủ pack. Export history giữ snapshot và content ID; file destination native local, không nhận đường dẫn tùy ý từ UI web. Decoded ANI giữ physical frames, playback steps, duration và hotspot.
- **Backup/Recovery**. Backup online gồm SQLite và kho object; restore workspace mới. Explicit confirm worker cũ đã dừng trước recovery. Không tự xóa dữ liệu khi phát hiện metadata/file thiếu.

Sample workspace phục hồi từ backend/acceptance/sample-workspace-backup.zip. Visual decisions trong đó có actor integration-test-fixture. Xem docs/backend/phase4.md và backend/verify.py cho workflow, lỗi thực và lệnh tái lập. Frontend production giữ nguyên gate đang tạm dừng.

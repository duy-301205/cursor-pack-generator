# Animation Studio handoff — Phase 3

Đây là contract backend/CLI dự kiến cho Antigravity. Chưa khóa OpenAPI hoặc triển khai frontend. JSON Schema tại animation/schemas/animation-spec.json. Motion metadata xuất từ CLI metadata. Scene dùng schema v2 Phase 2.

- AnimationSpec giữ schema_version, id, role, base_revision, duration_jiffies, profile, loop, sampling và tracks theo stable layer ID. Có refs khóa, functional IDs, attachments, variants, seed và lựa chọn hotspot. Thay preset/parameter là chỉnh dữ liệu revision.
- Motion Registry cung cấp channels, parameters với default, range/type, layer_types, constraints, loop/seed metadata. UI dựng control dựa trên metadata. Với preset, UI mở constituent behavior và gửi overrides theo behavior ID. Keyframes dùng normalized t trong [0,1]. Hỗ trợ linear, ease-in/out/in-out, sine và step. Phase là vòng, speed là multiplier, transform là delta do track thêm vào pose gốc, scale/opacity kết hợp bằng tích.
- Draft request đề xuất pack revision, AnimationSpec và phase. CLI draft trả PNG và preview_kind=draft. FrameSet là kết quả lấy mẫu chưa phát hành, giữ stable physical ID, phase, durations/sequence qua steps, mask chung đã kiểm và hotspot. Render requests cần revision mới, candidate và locked status. Role scene hoặc các input đã thay đổi so với snapshot gốc bị từ chối.
- Decoded playback trả header, physical_frames và steps. Mỗi step có index của physical frame, jiffies, cumulative timestamp_jiffies, timestamp_ms, duration_ms và hotspot. CLI decode có thể xuất PNG mỗi physical frame. Preview PNG của bản phát hành lấy từ steps[0].frame. Không giả định len(steps)==len(physical_frames).
- ConstraintError gồm rule, layer và detail (có frame context). Adapter HTTP sau này ánh xạ status và error code. QC JSON có role, base và animation revision, metrics từng frame, delta loop, vùng bảo vệ và events. Approval state pending. Tách blocking error khỏi warning và quyết định duyệt.
- Lock ở Phase 3 là input của workflow, không phải persistence. Candidate luôn dùng đường dẫn revision mới, không thay đổi bản đang dùng. Phase 4 chịu trách nhiệm khóa/publish bền vững và giao dịch đồng thời.
- Attachment có parent và anchor/point trong local coordinate của Scene v2, thêm local point trên con để gắn. Parent-child kế thừa offset, uniform scale, rotation, opacity/visibility/style. Tâm quay là layer center. Chưa có spline GUI, physics/simulation hoặc keyframe Bézier tangent.

Ví dụ decoded fixture sequenced có 8 physical frame, 9 playback step, 39 jiffies. Step 0 hiển thị frame 2 trong 3 jiffies, nên decoded preview khác frame vật lý 0. Xem animation/acceptance/fixtures/sequenced/playback.json.

```powershell
python -B -m animation metadata --out motion-controls.json
python -B -m animation plan --pack engine/delivery/maple-leaf-r1 --role working --out proposed-animation.json
python -B -m animation draft --pack engine/delivery/crystal-r1 --spec animation/samples/crystal-working.json --phase 0.42 --out draft.png
python -B -m animation decode animation/acceptance/fixtures/sequenced/crystal-working-compatible.ani --out decoded-sequence
```

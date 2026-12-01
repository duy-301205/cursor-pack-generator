# Phase 3 — Universal Animation & ANI Engine

## Deliverable

Bốn concept × ba role Busy/Working/Link theo cùng timeline engine, 12 ANI chính và 12 PNG preview. Mỗi animation có ảnh sheet 1× trên nền sáng/tối/caro, spec, frame set metadata, functional mask, QC và playback JSON. Hai GIF tập trung Maple Busy/Working để duyệt nhịp. Fixture Precision 7 frame minh chứng core dùng được với role khác. Candidate Working và fixture có seq/rate được tách khỏi 12 ANI chính. Source ZIP gồm code, schema, configs và base scene cần thiết cho các lệnh render. Full regression cần workspace có các artifact Phase 1/1.1/2 đã khóa.

## Kiến trúc và phạm vi

- AnimationSpec v1 serialize/deserialize. Timeline liên tục theo phase, hỗ trợ loop repeat/pingpong, keyframe nội suy, transform, opacity, visibility và variant raster/vector. Playback profile độc lập với channels. FrameSampler lấy phase đầu mỗi thời điểm, không thêm endpoint trùng của chu kỳ mặc định. Uniform hoặc positive rates per step; explicit sequences có thể dùng lại physical frame.
- Motion Registry có orbit, oscillation/sway, rotation, pulse, bounce, polyline path-follow và extension deform. Presets là dữ liệu phối hợp behaviors. Transform numeric cộng theo kênh vị trí/góc và nhân opacity/scale. Path-follow dùng độ dài từng đoạn và pingpong hoặc đường khép kín. Seed được truyền có chủ đích cho extension; built-ins không dùng randomness. Không có particle physics; frame step và variant có thể làm nhịp sprite đơn giản. SVG mutation tổng quát, path spline và nonuniform scale chưa có.
- Chuyển động không phân nhánh theo role hay concept trong evaluator. Rule planner chọn preset theo shape family và chọn decorative layer được phép. Mẫu nghiệm thu khai báo bổ sung các decorative layer thủ công bằng JSON. Planner báo rõ khi scene chưa có layer phù hợp; free text vẫn là metadata. Extension authored-plumes giữ Smoke Working gốc, đăng ký bên ngoài timeline.
- Constraints bảo vệ layer chức năng và ancestor, fixed hotspot, functional mask, vùng pixel opaque và vùng quanh điểm chọn. Attachment parent/local-resolve kế thừa transform và cho phép gắn named anchor. QC kiểm mọi frame về alpha, padding, geometry, variation/holds, loop delta, visual mass range, preview pixel equality và profile. Technical errors chặn công bố revision. Warning seam là tín hiệu để xem vận động thực tế. User approval pending.
- Codec tái sử dụng encoder và decoder độc lập của các phase trước, wrapper giới hạn RIFF/chunk/order/count/step/rate/seq và mục tiêu DWORD48. DIB BGRA bottom-up, XOR stride 192, AND DWORD stride 8, XOR = 9.216, AND = 384, biSizeImage = 9.600, bytesInRes = 9.640. Không nhúng PNG hoặc xuất CUR riêng.
- Bảo toàn revision cũ. --locked từ chối cập nhật; --candidate tạo đường dẫn revision mới để review. Phase 4 phụ trách lock/store/publish bền vững và backend API.

## Art direction và các mẫu

| Concept | Busy | Working | Link |
|---|---|---|---|
| Crystal | Mảnh tinh thể dịch vòng và xoay lệch | Mảnh phụ chuyển động bên phải, mũi tên tĩnh | Mặt tinh thể đung và đổi độ sáng |
| Maple Leaf | Bốn lá có phase lệch quanh hạt, không quay toàn bộ bố cục | Một lá theo đường dẫn ngắn cạnh mũi tên | Lá lướt, hạt sáng gắn neo theo lá |
| Midnight Smoke | Hai dải khói dao động lệch pha | Profile và ANI giữ giống Phase 2 từng byte | Dải nhỏ biến đổi vị trí và opacity cạnh ngón |
| Arcade Signal | Khối vuông nhảy theo nhịp step | Mẫu đèn bậc thời gian rời rạc | Dấu bậc cạnh bàn tay, không biến dạng hand |

Duyệt sheet để kiểm chức năng ở 48px. Maple Busy có nhóm lá dễ thấy hơn một cụm hạt tĩnh, Maple Working có hiệu ứng rõ hơn Pointer, nhưng chuyển động vẫn cần người dùng đánh giá trên GIF/ANI thật. Location và Person giữ nguyên artifact Phase 2; badge nhỏ cần duyệt trong ngữ cảnh thật. Không đặt trạng thái art pass. Windows automatic playback chưa được quan sát.

## Kiểm thử

- A–J chạy qua đổi preset, tham số, target layer, compose, timing, custom raster, attachment/path, scope hash, candidate lock và JSON round-trip. Fixture không đều có 8 physical frame, 9 step, 39 jiffies, step đầu frame 2 và preview khác frame 0. Precision 7 frame / 42 jiffies. Test chặn track functional, geometry ngoài canvas, RIFF hỏng và planner thiếu decorative layer.
- Tái chạy engine.verify từ Phase 2, gồm bốn pack 68 PNG, role lock, style/mask/import/schema, regression A–E, 94 payload P1, 218 file đã khóa P1 và ba manifest P1.1. Manifest và hashes artifact Phase 2 được kiểm trước/sau. Smoke Working giữ ANI giống byte của Phase 2.
- 15 file gồm 12 ANI chính và 3 fixture/candidate đã qua Windows LoadImageW/GetIconInfo, DrawIconEx từng step trên hai nền và Cursor Studio validator harness đọc source cũ, so PNG frame đầu. Xem compatibility.txt. DrawIconEx không kiểm nhịp scheduler con trỏ Windows. Chưa xác minh **Windows Automatic Playback, Windows loop timing/DPI, Cursor Studio Full Import hoặc Desktop Packaging**.

## Tái lập

Phiên bản Python 3.13 và Pillow từ poc/requirements.txt. Full harness schema dùng jsonschema có trong engine/requirements-test.txt. Dùng thư mục mới cho mỗi lần chạy.

```powershell
python -B -m animation render --pack engine/delivery/maple-leaf-r1 --spec animation/samples/maple-leaf-busy.json --out animation/replay
python -B -m animation.verify --out animation/phase3-replay --scratch animation/phase3-check --regression
$ani = @(Get-ChildItem animation/phase3-replay -Recurse -Filter *.ani | Select-Object -Expand FullName)
python -B spikes/ani/windows_probe.py @ani
python -B spikes/ani/windows_frames.py @ani
python -B spikes/ani/studio_probe.py E:/cursor-studio @ani
python -B -m animation.package --out animation/phase3-replay
```

Code mới trong animation/, cùng hai tài liệu docs/animation. TASKS.md và PROGRESS.md ghi tiến độ. Phase 4, Cursor Studio cũ và frontend production giữ ngoài phạm vi.

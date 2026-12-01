# Phase 1 — Bàn giao nghiệm thu

## Phạm vi và bằng chứng

Bản chạy tại poc/delivery có 21 PNG chính (7 role × 3 concept), 4 PNG bổ sung (Soot Spirit Link, Alternate, Location, Person), 4 ANI chính và preview giải mã từng bước bắt đầu. Dữ liệu test biến thể có thêm ANI Working 10 frame. Các manifest liệt kê hotspot, normalization scale, nguồn asset và SHA-256. QC ghi alpha bounds, functional bounds, visual mass theo alpha, functional mass và sai khác giữa mọi cặp frame liên tiếp, kể cả điểm nối loop. Mỗi gói concept kiểm CRC, membership và checksum khi mở lại. Gói review gom các concept, biến thể, ảnh so sánh và log tương thích.

Thứ tự cột ma trận chính: pointer, precision, text, link, resize_horizontal, busy, working. Mỗi concept có ba hàng nền sáng, tối và caro. Ba nhóm lần lượt là Crystal, Maple Leaf, Midnight Smoke. Sheet đối chiếu spike đặt mẫu vẽ trực tiếp từ spike ở cột trái và lần sinh qua engine ở cột phải, theo thứ tự Crystal Pointer, Maple Pointer và Smoke Busy. Có sheet hotspot 4× và silhouette không màu riêng. Reviewer xem sheet 48 px ở tỷ lệ hiển thị 100%.

## Điểm kiểm chứng khả năng dùng lại

Một CLI đọc JSON concept, tạo DesignSpec, hợp nhất RolePlan mặc định và override rồi đưa cùng dữ liệu qua Scene và renderer. Các họ hình học chia sẻ ngữ pháp chức năng của role. Crystal dùng các cạnh gãy, mặt cắt và tinh thể chuyển động kiểu rocking/pulse. Maple dùng đầu lá có gân và các mảnh lá tại Busy/Working. Smoke dùng path bo hoặc lệch trục và plume thay đổi độ cong. Scene server-side có stable layer IDs, primitives vector, raster nhập, scale, rotation raster, offset, opacity, stacking và functional mask bảo vệ phần chọn. Renderer Protocol tách dựng scene và pixel output. Normalization dùng vùng có alpha hữu hiệu và độ phủ của functional mask, giữ anchor áp cùng transform. Busy/Working dùng footprint đã bố trí theo role.

| Bài | Thay đổi | Bằng chứng |
|---|---|---|
| A | Palette, outline, highlight và motif scale cùng đổi trong JSON | PNG khác pixel, functional mask đổi cùng style. Có input và ảnh A-before/A-after. |
| B | Đổi motif đã vẽ từ soot-face sang star, vị trí [28,29], scale 1,2, xoay 31° | PNG đổi, functional mask giữ nguyên. |
| C | Working slender, tắt layer effect, anchor [6,7] | Chỉ sinh Working. Mask và hotspot đổi đúng theo plan. |
| D | Working orbit, amplitude 2,7, phase 0,25, speed 1,5 và 10 frame | 10 physical frame, 4 jiffies mỗi step, functional mask/hotspot khớp bản gốc, frame đầu đổi. |
| E | Moonstone từ family Crystal hiện có, pointer broad, text slender | Hai functional mask thay đổi. Core Engine giữ cùng checksum trong quá trình thay cấu hình. |

Tái lập Crystal Busy cùng dữ liệu cho PNG, ANI và preview giống từng byte. Tất cả bảy role có ba mask alpha khác nhau trên ba họ. Harness phát hiện ZIP bị sửa pixel payload dù ZIP đã được ghi lại với CRC hợp lệ. Lần chạy bàn giao ghi khoảng 18 giây cho cả ma trận và các lần chạy CLI biến thể trên máy này. Chưa đo thời gian art thủ công theo từng role.

## Tương thích và giới hạn nghiệm thu

- **Internal Decoder** xác minh cả bốn ANI chính và ANI biến thể. Profile DWORD 48 px đã duyệt. CUR nhúng dùng DIB 40, width 48, height 96, BGRA32 BI_RGB, XOR stride 192 và 9216 byte, AND stride 8 và 384 byte, biSizeImage 9600, bytesInRes 9640.
- **Windows Load** nạp được cả bốn ANI chính và đúng hotspot trên build 19045. **Windows DrawIconEx** vẽ đúng 12 bước cho từng ANI trên hai nền, sai số RGB tối đa 1. **Windows Automatic Playback** và **Windows cursor DPI** giữ trạng thái chưa xác minh.
- **Cursor Studio Validator** đọc được bốn ANI và frame phát đầu khớp PNG khi chạy hàm validator thực trong harness tách storage. **Cursor Studio Full Import** chưa chạy. **Desktop Packaging** hoãn độc lập. Không thay đổi dự án Cursor Studio cũ.
- QC đếm và so functional mask qua mọi frame, kiểm tra vùng pixel chức năng opaque, fixed hotspot, padding, decode RGBA và playback table. Working có cảnh báo seam khoảng 5,5% trên bước nội bộ lớn nhất. Hiệu ứng smoke ở Working và Link nhỏ khi xem 48 px. Đề nghị reviewer xem trực tiếp sheet trước khi duyệt độ rõ và chuyển động.
- Generated PNG/ANI đều do cùng pipeline cấu hình tạo. Primitives, rule tạo hình, motif PNG và mẫu spike tham chiếu ban đầu do người viết prototype thiết kế. Các pack có thể đổi style, geometry variant, layer, motif và motion bằng dữ liệu. Một silhouette mới ngoài họ hiện có, bàn tay nhiều nét biểu cảm, asset raster có chi tiết và art direction cuối vẫn cần custom art hoặc strategy mới. Text và resize giữ ngữ pháp hình học chặt để nhận diện. Spot check Precision có tâm rỗng và không có đầu mũi tên; cặp Precision/Move chưa qua thử nhận diện trực tiếp vì Move nằm ngoài bảy role.
- Chibi là hybrid với inlay raster tự tạo. Alternate/Location/Person chỉ là fixture kiểm tra hình dạng và anchor, còn chờ xác minh mapping Windows. Scene và schemas là prototype. Chưa có API production, SQLite, frontend, arbitrary SVG import, keyframe editor hay production 17 role. Track hiện dùng hàm tuần hoàn, transform, opacity và đường orbit procedural.

## Chạy lại

Yêu cầu Python 3.13.7 và Pillow 11.3.0 đã dùng trong lượt test. Chạy từ gốc workspace. Mỗi lần chọn thư mục output mới để giữ nguyên lần xuất trước.

```powershell
python -B -m poc.verify --out poc/replay
python -B -m poc generate --spec poc/samples/crystal.json --plans poc/samples/crystal-plans.json --roles pointer working --static --out poc/single
python -B -m poc generate --spec poc/samples/midnight-smoke.json --plans poc/samples/midnight-smoke-plans.json --roles busy working link --out poc/animated
python -B -m poc qc poc/animated/midnight-smoke-poc.zip
$ani = @(Get-ChildItem poc/replay/crystal,poc/replay/midnight-smoke -Filter *.ani | Select-Object -Expand FullName)
python -B spikes/ani/windows_probe.py @ani
python -B spikes/ani/windows_frames.py @ani
python -B spikes/ani/studio_probe.py E:/cursor-studio @ani
```

CLI generate dựng scene, chạy QC và xuất ZIP. qc mở lại ZIP đã xuất để kiểm toàn vẹn. Để sửa đầu vào, sao chép một bộ JSON và motif vào cùng thư mục mới, rồi truyền path tương ứng. Motif tham chiếu tương đối trong thư mục chứa DesignSpec. Xem poc/delivery/automation/inputs để dùng lại các bài A–E.

Nguồn gồm poc/model.py, geometry.py, render.py, motion.py, pipeline.py, __main__.py, verify.py, samples và codec đã kiểm chứng dưới spikes/ani. Hai probe spike được bổ sung đọc hotspot/preview từ manifest POC. **Nghiệm thu nghệ thuật và duyệt chuyển Phase 2 đang chờ người dùng.**

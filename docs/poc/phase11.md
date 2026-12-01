# Phase 1.1 — Nghiệm thu refinement và khả năng khái quát

## Kết quả và phạm vi

Backend First tiếp tục. Chỉ Working của Midnight Smoke được tinh chỉnh. Các file Phase 1 giữ nguyên checksum. Trong một lần replay sạch, test A–E pass và đối chiếu lại 94 payload từ bốn manifest gốc. 218 file trong bộ bàn giao Phase 1 có checksum giống trước và sau. Emerald Vine là concept mới chạy từ brief, có bốn role. Kết quả kỹ thuật đủ để trình nghiệm thu. Kết quả thị giác gần mức nguyên mẫu sản phẩm ở các role cơ bản, nhưng còn cần art direction cho Busy/Working, chữ ký hình học riêng hơn giữa các family và xác minh shape/hotspot ở role hiếm trước khi mở production.

## Working revision 2

Giữ functional layer gốc. Thêm ba plume Bézier có đầu neo ổn định, đường và độ dài riêng, độ dày thuôn, pha và gain khác nhau. Dùng ba lớp màu sắc nét. Không blur/glow. Animation là uốn và lan dọc vệt khói từ bên phải, không quay tròn quanh tâm. So liên tục 12 pose cho thấy các đầu plume tiến/lùi lệch nhịp; hướng luồng còn đọc được trên nền tối. Vân màu nhạt ở cuối plume mềm đi trên nền sáng. GIF side-by-side dùng chính các frame đã decode với 100 ms/frame để reviewer duyệt nhịp thực. Việc kiểm tra frame sheet và GIF không xác minh Windows Automatic Playback.

- Hotspot (5,6) trên mọi frame v1/v2. Mask v1/v2 giống từng byte. Các pixel chức năng opaque và toàn bộ cửa sổ quanh đầu chọn giống qua 24 frame v1/v2.
- Mean effect alpha area tăng 25,06 → 77,06 pixel tương đương. Bounding box alpha frame đầu (1,2,46,46); QC kiểm mọi frame không chạm biên.
- Seam v2 là 42.734 đơn vị delta. Các bước nội bộ nằm trong 38.682–51.202, trong khi v1 vượt bước nội bộ lớn nhất khoảng 5,5%. Số đo phản ánh silhouette động có thay đổi lớn hơn, không phải mục tiêu giảm tổng delta.
- ZIP có ANI, PNG first-step, frame sheets, GIF trước/sau, sheet mask/diff và QC. Phần trái của GIF là v1, phần phải là v2.

## Visual Quality Audit

**Technical QC:** 25/25 file được đọc và kiểm đúng RGBA 48×48, safe padding, RGB canonical ở alpha 0, manifest/hotspot và functional mask. QC mọi ANI so pixel preview và hotspot. Không đo độ đẹp bằng kiểm kỹ thuật.

**Visual QC:** rà 25 thẻ trộn không nhãn ở 48px và đối chiếu key sau đó. Xem 4× để kiểm nét outline và viền, đối chiếu nền sáng, tối, caro và silhouette. Đây là review nội bộ định tính. Không có điểm nhận diện từ người dùng độc lập.

| Nhóm | Quan sát |
|---|---|
| Pointer và Working | Crystal và Smoke có đầu NW dễ đọc. Maple dùng silhouette lá, dễ nhìn ra family nhưng thẻ Working gần Pointer vì mảnh lá nhỏ. Working Smoke revision mới phân biệt rõ hơn. Functional mass Pointer 542–563 pixel tương đương, cùng bậc với Text và Resize, thấp hơn Link khoảng 13–19% nhưng không thấy bị thu nhỏ quá mức. |
| Link, Soot Spirit | Ngón chọn tách được trên cả hai nền. Soot motif nằm trong lòng tay; chi tiết mặt nhỏ ở 1×, vẫn đọc chức năng. |
| Precision và Text | Precision có tâm rỗng rõ và các đầu nhánh phẳng. Move Windows tham chiếu có đầu mũi tên, giúp phân biệt hai ngữ pháp. Text giữ I-beam, bo mềm hơn ở Smoke. Chưa test nhận diện Precision/Move với asset Move do engine tạo. |
| Resize | Cả ba cặp đọc được phương ngang. Maple và Smoke có đầu mũi bo, ít sắc hơn Crystal. |
| Busy | Smoke đọc theo chuyển động khói; Crystal giống các mảnh tinh thể chờ chuyển động; Maple dễ bị nhìn thành cụm hạt khi chỉ xem frame tĩnh, do khối lượng hiện khoảng 115 px tương đương. Maple chưa có loop trong phạm vi POC. |
| Nét, halo và motif | Không thấy halo rõ trên sheet; các viền tối ở Dark Charcoal có độ tương phản thấp hơn viền sáng. Outline cùng token trong từng pack, nhưng độ dày nhìn thấy thay đổi theo cạnh chéo và tỷ lệ normalization. Nét mảnh ở Smoke/Preset botanical cần review trong ngữ cảnh thật. |
| Alternate, Location, Person | Alternate POC đọc được hướng lên. Hai thẻ Location/Person đọc được ký hiệu, nhưng hình pin/người độc lập chưa thể hiện ngữ pháp hand-select của bộ Aero. Giữ dưới dạng fixture. |

**User approval:** chờ nghiệm thu. Trong đợt refinement giới hạn này chỉ sửa Working Smoke. Giữ các quan sát trên làm tiêu chí Phase 2, tránh churn các asset khác.

## Planner và thử Emerald Vine

| Module | Trạng thái thật |
|---|---|
| Concept Input | JSON Schema version 1 và CLI. Bắt buộc nhập tên, mô tả, family, style, detail, animation; palette và PNG motif tùy chọn. |
| Concept Analyzer | Prototype local đo kích thước, alpha bounds/coverage, hash, màu dominant theo bins RGB. Không suy diễn ngữ nghĩa từ hình hoặc diễn giải mô tả tự do; mô tả được lưu. |
| StyleSpec | Prototype. Màu cơ sở/mực/điểm sáng từ family preset. Body có thể pha một phần màu motif đầu nếu người dùng không chọn body. Style điều khiển outline/highlight, detail điều khiển motif scale. |
| Design Planner | Prototype rule-based cho 7 role. Chọn geometry theo family/role, đề xuất variant từ detail, chọn vị trí motif inlay ở Link và preset animation cho Working/Busy. Có override JSON cho design hoặc per-role. |
| RolePlan | Đã hoạt động trong prototype. Plan xuất variant, anchor, layer overrides, motif, animation và giới hạn chức năng. Anchor lấy từ điểm geometry được đặt tên, rồi renderer áp transform. |
| Scene và Engine | Đã chạy thống nhất. Snapshot xuất geometry/layer, raster path tương đối, scale, anchor, transform và opacity. PNG/ANI/QC/ZIP dùng chung Phase 1 Engine. |
| Hiểu ý tưởng nghệ thuật tự do | Chưa triển khai. Không gọi AI. |

Emerald Vine cung cấp brief một đoạn, family leaf, natural, detail medium, animation subtle và một motif PNG 12×12 do người viết prototype tạo. Không cung cấp palette hoặc RolePlan. Analyzer lấy màu chủ đạo #60d080 và alpha coverage 43,75%. Planner pha màu body, chốt palette nền leaf, giữ variant default ở mức medium, để anchor theo role, đặt motif trong lòng tay Link và thêm sway vào Working. Một lệnh sinh pointer, precision, link và working, bốn PNG và một ANI. Sau khi planner được triển khai, thêm concept này bằng brief và motif, không thêm code theo concept. Bộ override thử riêng đổi Pointer sang slender, giảm highlight và xoay motif Link, có output so sánh.

Kết quả Emerald có độ tương phản tốt và đọc được chức năng. Pointer vẫn dựa mạnh vào silhouette của Maple; Working dễ đọc là một lá có hạt phụ hơn là một thân dây leo. Không thể tuyên bố đã sinh ngôn ngữ dây leo riêng. Cần chiến lược dây leo dẫn hình hoặc custom art nếu brief yêu cầu tạo hình đó. Prototype phân tích tối đa bốn motif nhưng chỉ tự gán motif đầu cho Link, các motif sau được báo chưa dùng.

### Mức độ tự động hóa

- **Tự động hoàn toàn trong phạm vi strategy:** dựng layer và điểm chọn theo hình học, render, chuẩn hóa, lấy mẫu animation, encode/decode, technical QC và export.
- **Tự động có điều kiện:** trích màu/alpha từ PNG, chọn preset dựa trên family đã chọn, chọn độ chi tiết/variant, đặt motif theo vai trò đã có chỗ an toàn.
- **Cần người dùng cung cấp cấu hình:** ý đồ, family, style và animation, các override khi mặc định không đủ, duyệt hình ảnh và hotspot trước khi phát hành.
- **Cần custom asset:** motif có bản sắc, bàn tay nhân vật, chất liệu phức tạp hoặc chính xác theo thương hiệu.
- **Cần strategy mới:** silhouette dây leo thật, hình học chức năng ngoài prototype, motion có ràng buộc riêng.
- **AI-assisted trong tương lai:** gợi ý family từ brief tự do, đánh giá ngữ nghĩa motif, đề xuất silhouette và artwork. Đầu ra vẫn cần ràng buộc chức năng và người dùng duyệt.

## Đối chiếu Windows và Cursor Studio

Đọc mapping repository cũ tại commit fe2d225e873d7b43788c3aa6d99a86f82a61bee4, backend/app/services/inf_builder.py. So Win32 ID và mẫu local Windows, build 19045. LoadCursorW phản ánh scheme đang bật và có thể trả artwork tùy biến. Vì thế đã nạp thêm file Aero read-only ở kích thước yêu cầu 32×32, đo GetIconInfo, vẽ DrawIconEx và đánh dấu hotspot. Không áp scheme hệ thống.

| Role | Slot và ID | Aero tham chiếu 32 px | Quyết định đề xuất |
|---|---|---|---|
| Alternate | UpArrow, IDC_UPARROW 32516 | Mũi tên lên, hotspot (4,0) | Dùng đỉnh mũi tên của artwork thực. Không sao chép tọa độ tham chiếu. |
| Location | Pin, IDC_PIN 32671 | Tay chỉ + pin badge, hotspot (6,0) trên tay | Tách shared hand với badge; kiểm thử điểm ngón tay trên scene. |
| Person | Person, IDC_PERSON 32672 | Tay chỉ + person badge, hotspot (6,0) trên tay | Shared hand; badge khác Location cả khi bỏ màu. |
| Move và Precision | SizeAll 32646 và Crosshair 32515 | Move có đầu mũi rõ; Precision là đường ngắm giao nhau | Contract kiểm tra đầu mũi vs tâm ngắm, tránh chỉ đổi palette giữa hai role. |

Scheme đang dùng trả hotspot khác. Các file Aero là bằng chứng nhận diện và điểm chọn tham chiếu, không phải tọa độ mặc định cho asset 48 px. [Microsoft Win32 cursor map](https://learn.microsoft.com/windows/win32/menurc/about-cursors) · [Microsoft CoreCursorType](https://learn.microsoft.com/en-us/uwp/api/windows.ui.core.corecursortype)

Profile ANI DWORD giữ nguyên. Working v2 và Emerald Working đều qua decoder nội bộ, Windows LoadImageW và từng step DrawIconEx ở hai nền với max RGB delta 1, cùng hàm Cursor Studio validator ở harness tách storage. Windows Automatic Playback, Windows cursor DPI, Cursor Studio Full Import và Desktop Packaging vẫn chưa xác minh.

## Đề xuất Phase 2

1. Chốt đủ 17 functional geometry contracts và fixture trước khi chuyển theming. Giữ scene, renderer, normalization và hotspot boundary hiện tại. Thay danh sách điều kiện theo role bằng registry có factory, ràng buộc và anchor. Không cần thay format ANI hoặc thiết kế lại pipeline.
2. Mở rộng từ các primitive dùng lại. Pointer/Working dùng arrow, Help thêm badge dấu hỏi. Busy giữ preset theo family. Precision giữ reticle, Text giữ I-beam. Handwriting dùng ngòi và điểm tiếp xúc riêng. Unavailable dùng vòng/gạch rõ. Bốn Resize dùng chung family đối xứng với hướng và raster tests riêng. Move dùng bốn đầu mũi. Alternate dùng up-arrow có anchor. Link/Location/Person dùng hand + badge slots với negative spaces cụ thể.
3. Tách Shape Family Registry khỏi Role Registry. Style System gồm token versioned và độ dày outline theo footprint. Motif Library lưu nguồn/alpha/scale/attachment. Scene Builder resolve strategy, margin và vùng cấm. Extension nhận dữ liệu hữu hạn, shape factory hoặc motion preset, ghi version để tái tạo.
4. Planner nâng từ rule cố định sang bảng đề xuất có reasons, motif placement theo role và khả năng override. Hotspot Engine phân biệt tip, center, axis và điểm chọn xuyên rõ. Normalization so functional mass, aspect, bbox, hiệu ứng và DPI preview ở bước xác minh riêng.
5. Nghiệm thu bằng 17 role qua nhiều family, golden PNG/ANI, regression A–E, thử lại concept brief, phép nhận diện ẩn nhãn, mapping/hotspot và kiểm soát file khóa. Art approval từng concept trước bước phát hành. Các task Phase 2 chưa triển khai.

## Tái lập và file thay đổi

```powershell
python -B -m poc.phase11_verify --out poc/recheck11 --replay poc/replay1
python -B -m poc concept --input poc/samples/emerald-vine.concept.json --roles pointer precision link working --out poc/emerald-recheck
python -B -m poc generate --spec poc/samples/midnight-smoke.json --plans poc/samples/midnight-smoke-working-r2.json --roles working --out poc/working-recheck
python -B spikes/ani/windows_stock_roles.py poc/recheck11/windows-reference/active
python -B spikes/ani/windows_stock_roles.py poc/recheck11/windows-reference/aero --aero
$ani = @(Get-ChildItem poc/recheck11/revision/midnight-smoke,poc/recheck11/generalization/emerald-vine -Filter *.ani | Select-Object -Expand FullName)
python -B spikes/ani/windows_probe.py @ani
python -B spikes/ani/windows_frames.py @ani
python -B spikes/ani/studio_probe.py E:/cursor-studio @ani
python -B -m poc.phase11_package --out poc/recheck11
```

Mã: poc/concept.py, refinement.py, phase11_verify.py, phase11_package.py, geometry.py, __main__.py, samples và spikes/ani/windows_stock_roles.py. Profile codec giữ nguyên. Output và manifest tại poc/phase11-final. ZIP chứa source, config, Phase 1 baseline dùng để chạy lại regression, báo cáo và evidence. Tài liệu trạng thái cập nhật TASKS.md và PROGRESS.md.

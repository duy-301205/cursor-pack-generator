# Phase 2 — Universal 17-role Engine

## Bàn giao và nghiệm thu

Có bốn pack 17 role, tổng 68 PNG chính, theo thứ tự trong Role Registry. Crystal, Maple Leaf và Midnight Smoke là concept hồi quy. Arcade Signal dùng family pixel với mũi tên bậc, I-beam vuông, reticle rời và nearest-neighbor. ZIP từng pack có snapshot v2, scene theo role, input/asset, mask, PNG, sheet 48 px và phóng lớn, overlay hotspot, manifest hash và QC. Có thêm variant Maple Pointer và custom raster Link, ngoài 68 PNG chính. Không xuất CUR độc lập.

| Pack | Tạo hình | Điều còn cần duyệt |
|---|---|---|
| Crystal | Procedural, faceted pointer và tinh thể chờ, khung geometry theo role | Các badge nhỏ cần xác nhận trên nội dung thật. |
| Maple Leaf | Procedural botanical, gân lá, Working có chồi bên phải, Busy có bốn lá chạy quanh hạt | Lá đủ khác Pointer hơn ở 48 px; contrast của gân và chuyển động Busy cần duyệt. |
| Midnight Smoke | Procedural flowing. Working giữ đúng ANI Phase 1.1 từng byte | Các role có quy ước mạnh như I-beam vẫn tương đồng về ngữ pháp với các family khác. |
| Arcade Signal | Pixel geometry, nearest-neighbor, Link hybrid inlay SVG. Bảy vai trò hình trục và mũi tên giữ dấu hiệu chức năng | Hiệu ứng Busy tĩnh tối giản hơn các family khác, cần art review; chưa có thử loop Arcade trong Phase 2. |
| Custom Soot Link | Demo riêng, raster chức năng do Phase 1 thiết kế, người dùng chỉ rõ anchor | Người thiết kế chịu trách nhiệm silhouette và chức năng của asset nhập. |

Location và Person dùng cùng hình bàn tay với Link, bố trí badge pin/người riêng và đặt điểm chọn ở đầu ngón. Alternate chọn đỉnh mũi tên thẳng đứng. Bốn Resize dựng mũi tên từ vector primitives và xoay trong tọa độ hình học trước rasterization. Move có bốn đầu mũi và tâm đặc; Precision giữ tâm rỗng. Đã rà sheet 48 px trên nền sáng, tối và caro. Tính nhất quán nghệ thuật, khả năng nhận diện badge nhỏ và chuyển động ở ngữ cảnh thực chờ người dùng duyệt.

## Kiến trúc và capability

- **Registry** có 17 Role Contract gồm mục đích, geometry, components, hotspot, trục, mask, animation, visual span, decoration và rule QC. Shape Family phân biệt adapter hình học, token style, roles, variants, strategy, motif formats, anchors và motion capabilities. Thêm theme trong family đã có qua JSON; thêm hình học mới đăng ký geometry callable và family. Family/strategy không hỗ trợ thì báo lỗi, yêu cầu explicit override hoặc custom artwork. Không fallback âm thầm.
- **Planner v2** nhận tên, brief, family, preferences, asset declarations, style và per-role overrides. Mô tả lưu metadata, không hiểu ngữ nghĩa tự do. Family mặc định style và geometry. Rule đề xuất variant, thụt motif vào lòng bàn tay nếu phù hợp, motion preset và ràng buộc. Có thể đề xuất màu body từ motif PNG khi bật derive_palette. Tách provenance user, preset, image extraction, rule và role override. Planner Protocol cho phép thay adapter trong tương lai. Không có AI.
- **Style** hợp nhất defaults → style preset → family → pack → role → layer; palette merge theo token. Custom fill, gradient hai màu theo thân, shadow gain, outline/stroke/highlight, density, visual weight, corner chamfer, texture và pixel mode hoạt động trong giới hạn nêu dưới. Material và shape language là metadata cùng family adapter. Global change không sửa snapshot cũ; lock skip tại scope mới.
- **Asset và scene** import PNG local và SVG whitelist solid primitives polygon/polyline/circle/rect; provenance và SHA-256 kèm bản sao input. Reference-only khai báo và phân tích, không dùng để vẽ. Member types tách reference, decorative, functional, texture, character-part và animated. Animated slot chỉ là contract metadata trong Phase 2; APNG và vector animation bị từ chối. Raster/vector motif có vị trí, scale, góc, alpha, mask, layer ordering và attachment metadata. Groups truyền offset, opacity, visibility và style. Layer functional có stable ID; motif inlay được giới hạn bằng mask alpha. Asset URI dùng relative path. SVG script, link ngoài, CSS, element/attribute ngoài whitelist và declarations bị từ chối. Arbitrary SVG path, SVG gradient, external font và group scale/rotation không thuộc tập con này.
- **Renderer** giữ Pillow baseline, tách scene, rasterize từng layer, composite, resample và export. Normalization vector dùng bounds của mask hữu hiệu, alpha-weighted mass và stroke proxy. Pixel giữ grid; Busy/Working giữ footprint layout và hiệu ứng để không làm thu nhỏ phần chức năng. QC ghi decorative mass và safe padding. Hotspot quantization đi theo cùng scale scene và round-half-up; tip kiểm lân cận mask, center được phép rỗng. Manual override vẫn qua kiểm bounds/geometry.
- **Workflow** sinh toàn bộ hoặc --roles, --locked bỏ qua role trước planning/build, --revision tạo thư mục mới và tránh ghi đè, snapshot giữ toàn bộ input. Biến thể là JSON khác + revision khác. Tạo asset trong staging rồi công bố sau khi ZIP đã mở lại và kiểm SHA-256. Rerender dùng scene JSON, style JSON và assets đã lưu. Workflow chưa có database, transaction đa tiến trình, màn hình editor, API production hoặc approvals persistence.

## Chạy lại, chỉnh đầu vào và giới hạn

Yêu cầu Python 3.13, Pillow theo poc/requirements.txt; harness schema cần jsonschema theo engine/requirements-test.txt. Chạy từ thư mục giải nén/gốc. Dùng output mới cho mỗi lần chạy.

```powershell
python -B -m engine generate --concept engine/samples/arcade-signal.json --out engine/my-runs
python -B -m engine generate --concept engine/samples/maple-leaf.json --out engine/my-runs --animate busy working
python -B -m engine generate --concept engine/samples/custom-link.json --out engine/my-runs --roles link --revision demo
python -B -m engine qc engine/my-runs/maple-leaf-r1/maple-leaf-r1.zip
python -B -m engine.verify --out engine/phase2-replay --scratch engine/replay-scratch
```

Để tạo concept mới, sao chép một sample JSON sang thư mục mới, đặt slug/name/description, chọn family, style và motion preference. Có thể bỏ asset hoàn toàn như Crystal hoặc thêm PNG/SVG trong cùng thư mục và gắn loại. Đổi palette hoặc thêm roles.pointer.variant, roles.pointer.anchor hay roles.link.motif để override. Tăng --revision và chọn --roles để kiểm từng role. Nếu asset là hình học chức năng, khai báo kind functional và cung cấp anchor trong tọa độ scene 48 sau placement mặc định. Schema v2 ở engine/schemas. Mẫu biến thể đã sinh có input tại engine/delivery/maple-leaf-r2/inputs.

## Kiểm thử và gate

Harness kiểm schema input/output, registry, trục resize trên raster, Move/Precision, tip bounds, hierarchy/mask/style, re-render byte-identical, reject SVG ngoài whitelist, unsupported family/strategy, khóa role, ZIP, xác định tính lặp lại cho cả bốn pack, regression Phase 1/1.1 và artifact checksum. Đã chạy A–E của Phase 1, 94 payload byte-identical, 218 file Phase 1 khóa, ba manifest Phase 1.1 tái tạo và bộ Phase 1.1 giữ hash. Smoke Working Phase 2 ANI giống từng byte Phase 1.1.

Prototype ANI Maple Busy, Maple Working và Smoke Working kiểm đúng 12×6, preview frame first-step, mask và hotspot cố định. Cả ba nạp được qua Windows LoadImageW build 19045, DrawIconEx theo từng bước trên hai nền max RGB delta 1 và Cursor Studio validator tách storage kiểm first-step. Windows Automatic Playback, Windows cursor DPI, Cursor Studio Full Import và Desktop Packaging vẫn chưa xác minh. Phase 3 sẽ tập trung timeline, motion, codec và tương thích, chờ nghiệm thu riêng.

Mã thêm trong engine/, dùng lại primitive/rasterizer POC và codec spike. TASKS.md và PROGRESS.md cập nhật Phase 2. Không sửa Cursor Studio cũ, không sửa các artifact lock hoặc thêm production frontend.

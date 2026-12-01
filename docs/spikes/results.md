# Kết quả Technical Spike

## Lệnh tái lập từ workspace

```powershell
python -B spikes/ani/check.py
python -B spikes/render/render.py
python -B spikes/ani/studio_probe.py E:/cursor-studio
python -B spikes/ani/windows_probe.py
python -B spikes/packaging/sidecar.py spikes/out/fixture-default.ani spikes/out/sidecar-evidence.json
```

## ANI

| Gate | Kết quả |
|---|---|
| Internal Decoder | PASS với default 12/12 và sequenced 3 frame/4 step, timing 3/6/9/12, preview bắt đầu từ frame 2. Kiểm tra offset, biSizeImage, AND padding, chunk padding, alpha và pixel, cũng như từ chối fixture bị cắt/có mask sai. Smoke round-trip khớp 12 frame. |
| Windows | PASS nạp và hotspot với ba ANI, Windows 10 build 19045. Chưa quan sát frame order, tốc độ, DPI và alpha bằng cửa sổ tương tác. |
| Cursor Studio | PASS khi chạy hàm validator thực tại commit fe2d225e873d7b43788c3aa6d99a86f82a61bee4 trong harness tách storage. Preview đã khớp pixel của step đầu. Chưa chạy HTTP upload/import hoặc DB. |

Fixture mặc định 116.136 byte; sequenced 29.154 byte; smoke 116.136 byte. Hash toàn bộ file xem spikes/out/SHA256SUMS.txt. CUR chỉ tồn tại trong payload ANI.

## Render

So sheet comparison-actual.png trên sáng và tối, dùng comparison-4x.png để phân tích viền. Các path và motif raster do spike tạo. Chưa có đánh giá người dùng. Các vùng dưới đây là alpha bounds theo Pillow, cạnh phải và đáy loại trừ.

| Mẫu | Phương pháp và kết quả | Việc cần chỉnh |
|---|---|---|
| Crystal Pointer | Polygon có mặt cắt, bounds (4,3,40,45). Đầu chọn đọc rõ trên hai nền. | Khi so renderer cần xác nhận nét chéo và độ dày outline. |
| Maple Leaf Pointer | Đường bao lá bất đối xứng và gân, bounds (3,4,42,47). Silhouette khác Crystal. | Đuôi lá gần mép và có thể hút mắt về đầu sai. Thu đuôi và làm rõ điểm chọn NW trong POC. |
| Midnight Smoke Busy | Quỹ đạo procedural và layer lõi, bounds frame đầu (3,8,45,40). Pha tuần hoàn 12 frame. | Hình hiện nghiêng về spinner cách điệu. Cần thử plume hoặc taper tạo liên tưởng khói rõ hơn và duyệt playback. |
| Chibi Link | So raster nền với hybrid có layer chi tiết rời. Bounds (5,3,44,45). | Ngón trỏ đọc được; mắt nhỏ trên nền tối. Kiểm tra độ rõ khi dùng trên nội dung thật. |
| Precision | Geometry thuần với stroke kép và tâm rỗng, bounds (6,6,42,42). | Cần so căn lưới trực tiếp với supersampling ở iteration tiếp theo. |

Một lỗi round-trip được quan sát trước khi chuẩn hóa RGB ở alpha 0. Sau chỉnh, smoke và preview khớp toàn bộ pixel. Chưa đo thời gian thao tác thủ công theo từng mẫu; không dùng đợt này làm baseline công sức. resvg chưa thử.

## Packaging

Python sidecar nhận file ANI và ghi bytes/SHA-256 bằng thư viện chuẩn. Artifact sidecar-evidence.json được tạo trong môi trường hiện tại. Thử pip với target trong workspace trả No matching distribution found for pyinstaller. Không tìm thấy rustc, cargo hoặc cl trên PATH. Chưa build launcher, bundle, đo dung lượng, điều khiển lifecycle qua Tauri hay thử clean install.

## Thay đổi và gate

Sáu file gốc được đồng bộ. File thêm gồm docs/handoff/antigravity.md, docs/adr/001-spike-candidates.md, báo cáo trong docs/spikes, mã thử nghiệm trong spikes/ani, spikes/render và spikes/packaging, raster nguồn spikes/fixtures/chibi-hand.png và output có checksum. Có thể dùng kết quả để duyệt hướng art và profile ứng viên. Giữ gate kết thúc spike và gate POC ở trạng thái chờ vì còn packaging, resvg, kiểm Windows tương tác và Assessment đầy đủ.

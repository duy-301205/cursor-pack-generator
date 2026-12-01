# CG-002 — Đối chiếu Cursor Studio

Commit đọc được fe2d225e873d7b43788c3aa6d99a86f82a61bee4 qua git -c safe.directory=E:/cursor-studio -C E:/cursor-studio rev-parse HEAD. Không đổi git config.

- backend/app/services/admin_assets.py giới hạn upload 2 MiB, xác thực PNG/WebP đầy đủ, preview vuông 32 hoặc 48, chuẩn hóa thành PNG RGBA. ANI có MIME application/x-navi-animation và key managed theo UUID. CUR nhúng yêu cầu DIB 40 byte, BGRA32, biSizeImage XOR+AND chính xác, AND DWORD stride và mask khớp alpha bằng 0.
- backend/app/services/ani_validator.py yêu cầu kích thước RIFF đúng, chunk có padding, anih trước playback data, cùng geometry và hotspot. Giới hạn 60 frame, 120 step, tổng delay tối đa 30 giây. Trường width/height có thể bằng 0 hoặc khớp frame, depth 0/32 và planes 0/1. Preview theo step đầu.
- backend/app/services/pack_validator.py đối chiếu preview và cursor theo geometry, hotspot và pixel nhìn thấy, kể cả alpha. Không tìm thấy parser manifest.json trong backend/frontend bằng rg. Naming và manifest của ZIP Generator chưa có bằng chứng là giao diện import trực tiếp. Xác minh quy trình Admin thủ công trước production.

Stride legacy 288 không khớp validator hiện tại theo code. Kết quả chạy fixture, nếu có, được ghi riêng trong báo cáo binary.

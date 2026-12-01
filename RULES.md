# RULES — Quy tắc bắt buộc cho Coding Agent

## 1. Cách bắt đầu mỗi phiên

Đọc PRD.md, ARCHITECTURE.md, DESIGN.md, RULES.md, TASKS.md, PROGRESS.md. Xác nhận task đang mở, dependencies, scope và acceptance criteria. Nếu mâu thuẫn, an toàn dữ liệu và yêu cầu người dùng ưu tiên; ghi xung đột, đề xuất giải pháp, không tự chọn hợp đồng binary hoặc thay đổi scope quan trọng. Tài liệu hiện tại là baseline đề xuất, không phải chứng cứ đã triển khai.

## 2. Boundary dự án

- - Đây là repository mới, phần mềm độc lập, local-first Windows (Local Web Application trên `127.0.0.1`). Không sửa Cursor Studio cũ, database, production, migration, server hay deploy. Chỉ đọc validator/hợp đồng cũ khi được phép. Không tự tạo API publish. Không vô hiệu hóa local auth/origin/host security khi dùng chế độ Local Web.
- Không cài dependency, chạy lệnh destructive, tải model lớn, gọi AI API tính phí hay gửi asset ra ngoài khi chưa được phép. Không hard-code secrets, đường dẫn máy cá nhân, token hoặc commit dữ liệu riêng.
- Không mở local server ra LAN/Internet mặc định. Validate input, sanitize SVG, giới hạn kích thước giải nén, chống traversal, bảo vệ local workspace.

## 3. Quy trình triển khai

Mỗi lần chỉ thực hiện một task hoặc nhóm nhỏ cùng scope đã duyệt. Trước khi code: nêu plan, file dự kiến sửa, test. Sau code: chạy test thật, ghi file thay đổi, commands, kết quả, lỗi còn lại, bước tiếp theo vào PROGRESS.md và cập nhật TASKS.md. Không đánh dấu DONE nếu chưa đạt acceptance. Không rewrite unrelated code, không xóa test để pass, không bypass validator. Mọi thay đổi kiến trúc quan trọng có ADR và approval. Không hứa làm sau khi phiên kết thúc.

## 4. Chất lượng code

TypeScript strict, Python typing cho domain/public API, tên rõ ràng, module nhỏ theo trách nhiệm. Tách engine khỏi UI/HTTP/storage; render pure khi khả thi. Version schema, pin dependencies, fixture có nguồn/license. Xử lý lỗi có cấu trúc, không nuốt exception; log không chứa secrets/asset nhạy cảm. Test unit/integration/golden; không dùng mock thay test binary thật. Reproducible setup, linter/formatter theo stack đã duyệt. Không over-engineer microservices/queue cloud trước khi cần.

## 5. Quy tắc asset

- 17 role ID đúng PRD. Hình học chức năng phải dễ nhận diện, không gắn sticker giống nhau lên toàn bộ pack. Cho phép biến thể concept và thiết kế thủ công cho role khó.
- 48×48 RGBA alpha thật, main object thường 36–40px, safe padding, outline và visual mass cân bằng; không ép bbox giống nhau. Pointer không nhỏ rõ rệt. Không clipping, blur/glow quá mức. Pixel art nearest-neighbor. Kiểm tra trên sáng/tối và actual 48×48.
- Hotspot theo hình học, integer zero-based, transform cùng asset. Tâm crosshair có thể trong suốt hợp lệ. Không hard-code tọa độ mẫu. Cover 512×512 từ asset thật; không mockup thay asset.
- Không đổi concept đã duyệt, không thay role khóa. Regenerate tạo revision mới, cache theo inputs, không overwrite source. Thay đổi shared style phải preview impact và xin phép unlock nếu cần.

## 6. Quy tắc animation và binary

Busy/Working/Link mặc định 12 frame, 48×48, 6 jiffies/frame. Static functional layer không dịch/chuyển hình; Working arrow, Link hand và hotspot cố định. Motion theo concept, đảm bảo anchor nối vật lý, seam loop tự nhiên, không duplicate endpoint vô cớ. Kiểm tra tất cả frame.

RIFF/ACON, anih, LIST/fram, internal CUR 32-bit BGRA DIB, không PNG embedded theo profile dự án. Không xuất CUR độc lập. Không lặp lỗi `Invalid CUR bitmap header or stride` hoặc `ANI playback without a sequence must visit each frame`. Profile POC đã duyệt dùng DWORD-aligned stride 8, AND 384 byte và biSizeImage 9600 tại width 48. Loại quy cách legacy 288/9504 (ARCHITECTURE §7). Nếu không tương thích, dừng gate ANI, báo rõ, không tự sửa server cũ. Preview decode frame phát đầu tiên, so pixel. Test round-trip bằng decoder độc lập, malformed fixtures, actual validator nếu có. Không tuyên bố đã test Windows/Admin khi chưa làm.

## 7. Quy tắc UI

Bắt buộc sử dụng skill `ui-ux-pro-max` đã cài trong Antigravity theo DESIGN.md trước khi tạo UI chính thức. Đọc skill thật, ghi output và version, không bịa command. Nếu thiếu skill, báo blocker. Không dùng generic dashboard thay creative editor, không dùng emoji làm icon, không fake preview/download/progress. UI state phải nối dữ liệu thật. Keyboard, focus, contrast, tiếng Việt, light/dark asset preview là acceptance.

## 8. Quy tắc AI và QC

AI tùy chọn; không tự nhận ra mọi style chính xác; ghi provenance, provider, seed (nếu hỗ trợ), model và raw asset. Không cam kết deterministic cho AI. Human approval cho visual QC; technical blocking error chặn final export. Warning không tự sửa role đã khóa. Không gán Passed nếu chỉ mới kiểm tra mockup. Không dùng model đánh giá thẩm mỹ làm nguồn quyết định duy nhất.

## 9. Definition of Done

Code chạy được; test đúng scope pass có log; artifact thật được kiểm tra; không regression đã biết; docs/TASKS/PROGRESS cập nhật; lỗi chưa xử lý ghi rõ. Full pack có 17 PNG, 3 ANI, 3 preview, cover, 4 QC sheets, manifest, ZIP; không CUR độc lập. ZIP verify reopen và manifest hashes. Không auto deploy. Báo cáo cuối phân biệt đã làm, chưa làm, giả định và quyết định cần duyệt.

## Cập nhật theo phê duyệt Phase 0

Codex sở hữu backend, engine, ANI, QC, export và điều phối API. Antigravity sở hữu frontend và Design System. Hai Agent ghi task/file đang giữ trong handoff trước khi sửa vùng chung, phối hợp trước khi sửa cùng file và không ghi đè công việc bên kia. Contract production cần đồng thuận. Technical Spike nằm ở spikes/, POC cần gate riêng, production cần gate POC.

## Backend First Development

Backend First Development. Dùng CLI hoặc test harness chạy workflow với engine/API thật. Tách gate Internal Decoder, Windows Load Test, Windows Playback Test, Cursor Studio Validator và Cursor Studio Full Import Test. Packaging không chặn backend độc lập. Duyệt spike trước POC và duyệt POC trước production. Codex sở hữu backend/core, Antigravity sở hữu frontend production sau nghiệm thu backend.

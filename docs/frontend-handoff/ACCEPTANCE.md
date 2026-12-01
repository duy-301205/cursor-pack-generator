# Backend API & HTTP E2E acceptance

Bằng chứng tại backend/api-final. HTTP harness khởi động Uvicorn thật trên TCP loopback với workspace sạch, dùng httpx offline để thực hiện toàn bộ workflow. Có Crystal Full Pack 17 role/3 ANI và Arcade family pixel với SVG, motion preset override. Job, artifacts, candidate, playback đúng sequence/rate, QC warning policy và approval đi qua network. Đã dừng, mở lại, restore và sửa draft. Visual approvals fixture ghi actor http-test-fixture.

Failure-path HTTP gồm invalid JSON/schema/ID, missing asset, PNG/SVG hỏng, upload quá giới hạn, unsafe archive/path, token/origin/host, scoped cross-project reads, lock, stale draft/role, idempotency, cancel, missing blob, stale QC, invalid acknowledgement, export preflight và lỗi filesystem thật. http_recovery_verify tạo một export job từ sample backup, chạy worker thật trong tiến trình riêng và dừng đột ngột sau ZIP verify. Khi Uvicorn khởi động lại, recovery endpoint thấy interrupted_job và export history không đổi.

Hồi quy Phase 1–3 chạy qua animation.verify --regression. Phase 4 chạy lại backend.verify. Backup Phase 4 schema v1 được restore và migrate lên v2. Live OpenAPI trùng bản handoff tại thời điểm chạy, 51 paths. TypeScript được sinh lại và kiểm strict bằng TypeScript đã có trong workspace.

Ba ANI Full Pack qua Windows LoadImageW/GetIconInfo, DrawIconEx từng bước và hàm validator Cursor Studio read-only. **Windows Automatic Playback, Windows loop timing, Cursor DPI, Cursor Studio Full Import và Desktop Packaging: not run.** Windows test tương tác cần máy/phiên được phép đo con trỏ. Full Import cần staging Cursor Studio biệt lập. Packaging cần Windows toolchain và máy sạch. Các gate còn mở không phải bằng chứng release.

Backend HTTP sẵn sàng để người dùng nghiệm thu. Frontend production, visual approval và release chưa được duyệt.

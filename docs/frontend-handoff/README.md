# Frontend handoff — Local API v1

Backend triển khai FastAPI trên 127.0.0.1. FastAPI dùng Application Services và SQLite/immutable storage hiện có. HTTP không dựng lại engine. Frontend production, Antigravity acceptance, và visual approval vẫn có gate riêng.

- openapi.json sinh từ implementation. api.generated.ts dùng bản OpenAPI này, không có interfaces độc lập.
- Schema engine tại engine/schemas, AnimationSpec tại animation/schemas. Response scene/plan và spec giữ schema version tương ứng. DTO HTTP đánh version qua /api/v1.
- docs/frontend-handoff/WORKFLOW.md ghi mapping sáu workspace. Backend API E2E xem backend/http_verify.py. Output HTTP thật tại backend/api-final gồm ZIP, backup, examples.json và bằng chứng.
- Version policy: thêm field/endpoint theo v1, tránh đổi nghĩa field hiện có. Breaking fields hoặc semantics cần API version mới. Không dùng pathname filesystem làm public identifier.

## Chạy local

Cài trong virtual environment, theo backend/requirements-http.txt. Test dùng httpx. Regression engine dùng thêm engine/requirements-test.txt.

```powershell
$env:CURSOR_API_TOKEN = python -c "import secrets; print(secrets.token_urlsafe(32))"
python -B -m backend.serve --workspace backend/local-workspace --port 8765 --origin http://127.0.0.1:5173
```

- Bootstrap native launcher cung cấp URL và token cho phiên. Vite dùng explicit loopback origin khớp địa chỉ browser. Không nhúng token vào VITE_* build hoặc lưu token vào URL/log. Trusted origin có thể khai báo nhiều lần. Browser direct fetch với Authorization bearer token, hoặc dev proxy chỉ chạy loopback và không phát tán token ra ngoài.
- /health phản ánh process, /ready cần bearer và phản ánh migration/worker. Workspace lock cho một HTTP runtime, không chạy CLI worker song song trên workspace server. Dừng bằng Ctrl+C thông thường để worker kết thúc an toàn. Restore trả slot ID. Để dùng slot, dừng server và chạy lại với cùng workspace gốc và --restored-slot ID. Không cho HTTP client cung cấp đường dẫn máy.
- Binary không base64. Fetch với Authorization rồi dùng Blob/object URL và revoke sau khi đổi revision. Server gửi Content-Type, Content-Length, ETag và Content-Disposition theo loại artifact; không bật Range hoặc cache bền. SVG gốc tải dạng attachment và preview PNG là raster do backend tạo. Token không dùng trực tiếp trong img src.
- Allowlist exact origins, bearer token, loopback Host, body budget 5 MiB bình thường, asset 4 MiB, backup archive tối đa 256 MiB trước unzip. Backup được buffer trong bộ nhớ ở adapter local. Không dùng để phục vụ nhiều client ngoài local. Server log lỗi kỹ thuật, client nhận code/message/details/retryable/request_id.

```powershell
python -B -m backend.serve --workspace backend/ignored --openapi docs/frontend-handoff/openapi.json
python -B -m backend.contract_types docs/frontend-handoff/openapi.json docs/frontend-handoff/api.generated.ts
python -B -m backend.http_verify --out backend/reproduce-http
python -B -m backend.verify --out backend/reproduce-application
python -B -m animation.verify --out backend/reproduce-animation --scratch backend/reproduce-regression --regression
```

CT thực tế dùng Python 3.13, Pillow 11.3.0, FastAPI 0.115.6, Starlette 0.41.3, Uvicorn 0.32.1, Pydantic 2.10.3, python-multipart 0.0.19 và httpx 0.28.1.

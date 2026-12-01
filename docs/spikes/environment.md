# CG-001 — Kiểm kê môi trường

Windows x64 build 19045 theo platform, Python 3.13.7, SQLite 3.50.4, Node 22.17.1, npm 10.9.2. Pillow 11.3.0 (MIT-CMU), NumPy 2.2.6 (BSD-3-Clause, có license thành phần đi kèm), FastAPI 0.115.6 có metadata cài đặt. Rà license bản phân phối đầy đủ khi pin bundle.

Không tìm thấy rustc, cargo, cl và resvg trên PATH. PyInstaller chưa import được. Thư mục WebView2 tồn tại. Build toolchain chưa xác minh. WMIC/CIM không được cấp quyền, dùng Python platform thay thế.

Tái lập bằng python --version, node --version, npm --version, python -m pip show Pillow numpy fastapi pyinstaller, Get-Command rustc,cargo,cl,resvg và python -c "import platform,sqlite3; print(platform.platform(),sqlite3.sqlite_version)".

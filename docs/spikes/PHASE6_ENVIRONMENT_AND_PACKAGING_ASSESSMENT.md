# Phase 6 — Rà soát Phase 5 & Kiểm tra Môi trường Packaging (`CG-601`)

**Ngày:** 2026-12-01  
**Trạng thái:** **BLOCKED (Chờ phê duyệt cài đặt toolchain hệ thống hoặc chọn phương án Desktop Shell)**

---

## 1. Rà soát Nghiệm thu Phase 5 (Phân loại trung thực)

### Passed
- `tsc -b && vite build` pass (0 lỗi, initial entry `244.76 kB`, local WOFF2 fonts).
- `vitest run`: 4 suites / 10 tests pass.
- Browser E2E (`e2e_cdp.mjs`) với `backend.serve` thật: Tạo project `Crystal Phase5 UI`, Plan, Generate 17/17 PNG, Render & Decoded Playback 3 ANI (`busy`, `working`, `link`), QC, Export Preflight, tải & verify độc lập Full Pack ZIP (`29` files, `0` CUR).
- Dark & Light theme, 11 screenshots `1440×900`, DOM A11y (`59` buttons `0` unlabeled, `17` imgs `0` missing alt).

### Partial (Có code nhưng chưa test hết kịch bản tương tác)
- **Role Studio:** Draft override/Undo/Redo/Save/Render/Commit/Discard/Compare/Restore đã có UI & API binding, nhưng chưa chạy Browser E2E từng thao tác Compare/Restore/Draft recovery sau reload.
- **Responsive Desktop:** Đã kiểm tra `1440×900`; chưa kiểm tra `1280×720`, `1366×768`, `1920×1080` trên production build.
- **Error Handling:** Đã unit test `formatApiErrorVi` và gặp `stale_qc` thật; chưa chạy kịch bản mất mạng/invalid token/autosave conflict trên browser.

### Not Run
- Browser E2E với concept thứ 2 (`leaf`/`pixel` + import SVG/custom raster qua UI).
- Browser UI playback với fixture `frame != 12` / `first_step != 0` / variable timing (mới unit test ở `animationSpecBuilder.test.ts`).
- Backup Restore workflow hoàn chỉnh qua UI (hiện mới có nút tạo Backup).
- Kiểm thử `axe-core` CLI & NVDA screen reader.

### Blocked (Gates ngoài phạm vi web/browser)
- Windows Automatic Playback, Windows loop timing, Windows cursor DPI thực tế, Cursor Studio Full Import, Desktop Packaging.

---

## 2. Kết quả Kiểm tra Môi trường Windows (Thực tế)
- **OS & Arch:** `Windows-10-10.0.19045-SP0` (`AMD64`)
- **Python:** `3.13.7` (`FastAPI 0.115.6`, `Uvicorn 0.32.1`, `Pillow 11.3.0`, `Pydantic 2.10.3`, `NumPy 2.2.6` đã có)
- **Node.js / npm:** `v22.17.1` / `10.9.2` (`D:\NodeJS\`)
- **WebView2 Runtime:** **`158.0.4370.45` (Đã cài sẵn)**
- **MSVC Build Tools:** `C:\Program Files (x86)\Microsoft Visual Studio\2019\BuildTools` (`VC.Tools.x86.x64` đã có)
- **Dung lượng trống:** `C:\` = **`11.47 GB`**, `E:\` = **`14.91 GB`**
- **Thành phần THIẾU (chưa có trên máy):**
  1. **Windows 10 SDK (`Include` & `Lib`):** Không tìm thấy trong `C:\Program Files (x86)\Windows Kits\10\` (chỉ có `Catalogs` và `Redist\ucrt`).
  2. **Rust toolchain (`rustc` / `cargo` / `rustup`):** Không có trên máy.
  3. **PyInstaller:** Chưa cài (`No module named PyInstaller`).
  4. **Tauri CLI:** Chưa cài.

---

## 3. Đề xuất phương án & Xin phê duyệt cài đặt
Do máy **đã có sẵn WebView2 Runtime `158.0.4370.45` và MSVC 2019 BuildTools**, chỉ thiếu **Windows 10 SDK + Rust + PyInstaller** để build **Tauri v2 + Python Sidecar**:

- **Phương án A (Khuyên dùng — Tauri v2 + Python Sidecar):**
  1. Cài **Windows 10 SDK** qua Visual Studio Installer (cần quyền Admin, `~2.5–3.0 GB` trên `C:\`).
  2. Cài **Rust (`rustup`)** (`~1.5 GB`, không cần Admin): `winget install Rustlang.Rustup` hoặc tải `rustup-init.exe`.
  3. Cài **PyInstaller** (`~35 MB` trong Python/venv): `python -m pip install pyinstaller`.
  4. Cài **`@tauri-apps/cli`** (`~50 MB` devDependency trong `desktop/`).
  - *Lưu ý dung lượng:* Tổng cài đặt `~4.5 GB`, ổ `C:\` còn `11.47 GB` vẫn đủ nhưng cần lưu ý không gian trống khi build (`target/` nên đặt ở `E:\`).

- **Phương án B (Không cần cài Rust / Windows 10 SDK — Electron hoặc `pywebview` + PyInstaller):**
  - Chỉ cần cài **PyInstaller** (`~35 MB`) + **`pywebview`** (`~5 MB`, dùng sẵn WebView2 `158.0.4370.45`) hoặc **Electron** (`~150 MB` bundle). Không cần quyền Admin hay chỉnh Visual Studio Installer.

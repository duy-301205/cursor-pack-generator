"""One-click Local Web Launcher & Process Manager for Cursor Pack Generator."""
import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT / "personal-workspace"
WEB_DIR = ROOT / "frontend" / "dist"
PID_FILE = WORKSPACE / ".server.json"
LOG_DIR = WORKSPACE / "logs"


def port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def check_health(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("status") == "live" and data.get("api_version") == "v1"
    except Exception:
        return False


def pid_alive(pid: int) -> bool:
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        return str(pid) in out and "INFO:" not in out
    except Exception:
        return False


def open_browser(url: str) -> None:
    candidates = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    ]
    for exe in candidates:
        if exe.is_file():
            subprocess.Popen([str(exe), f"--app={url}"], close_fds=True)
            return
    webbrowser.open(url)


def start_app(no_browser: bool = False) -> int:
    if not (WEB_DIR / "index.html").is_file():
        print("[ERROR] Chưa có Frontend production build tại frontend/dist/index.html.")
        print("Hãy chạy Build-Frontend.bat trước khi khởi động.")
        return 1

    WORKSPACE.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    # Check if already running
    if PID_FILE.is_file():
        try:
            meta = json.loads(PID_FILE.read_text(encoding="utf-8"))
            pid = int(meta.get("pid", 0))
            port = int(meta.get("port", 8765))
            if pid and pid_alive(pid) and check_health(port):
                url = f"http://127.0.0.1:{port}"
                print(f"[OK] Cursor Pack Generator đang chạy sẵn tại {url} (PID {pid}).")
                if not no_browser:
                    open_browser(url)
                return 0
        except Exception:
            pass

    port = 8765
    while port_in_use(port):
        port += 1
        if port > 8785:
            print("[ERROR] Không tìm thấy cổng loopback trống trong dải 8765-8785.")
            return 1

    venv_pyw = ROOT / ".venv-pack" / "Scripts" / "pythonw.exe"
    venv_py = ROOT / ".venv-pack" / "Scripts" / "python.exe"
    py_exe = str(venv_pyw if venv_pyw.is_file() else venv_py if venv_py.is_file() else Path(sys.executable))

    token = secrets.token_urlsafe(32)
    env = os.environ.copy()
    env["CURSOR_API_TOKEN"] = token

    log_path = LOG_DIR / "server.log"
    log_file = log_path.open("ab")

    cmd = [
        py_exe,
        "-B",
        "-m",
        "backend.serve",
        "--workspace",
        str(WORKSPACE),
        "--port",
        str(port),
        "--web-dir",
        str(WEB_DIR),
    ]
    flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    proc = subprocess.Popen(
        cmd,
        cwd=str(ROOT),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=log_file,
        stderr=subprocess.STDOUT,
        creationflags=flags,
    )
    log_file.close()

    # Wait for health + ready
    ready = False
    for _ in range(40):
        if check_health(port):
            try:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/ready",
                    headers={"Authorization": f"Bearer {token}"},
                )
                with urllib.request.urlopen(req, timeout=1) as resp:
                    if json.loads(resp.read().decode("utf-8")).get("ready"):
                        ready = True
                        break
            except Exception:
                pass
        time.sleep(0.25)

    if not ready:
        print(f"[ERROR] Backend không sẵn sàng sau 10s. Kiểm tra log tại {log_path}")
        try:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
        except Exception:
            pass
        return 1

    PID_FILE.write_text(json.dumps({"pid": proc.pid, "port": port}), encoding="utf-8")
    url = f"http://127.0.0.1:{port}"
    print(f"[OK] Đã khởi động Cursor Pack Generator tại {url} (PID {proc.pid}).")
    if not no_browser:
        open_browser(url)
    return 0


def stop_app() -> int:
    if not PID_FILE.is_file():
        print("[INFO] Không tìm thấy phiên Cursor Pack Generator đang chạy.")
        return 0
    try:
        meta = json.loads(PID_FILE.read_text(encoding="utf-8"))
        pid = int(meta.get("pid", 0))
        if pid and pid_alive(pid):
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], check=False, capture_output=True)
            print(f"[OK] Đã dừng Cursor Pack Generator (PID {pid}).")
        else:
            print("[INFO] Tiến trình đã kết thúc trước đó.")
    finally:
        PID_FILE.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["start", "stop", "restart"])
    p.add_argument("--no-browser", action="store_true")
    args = p.parse_args()
    if args.action == "stop":
        raise SystemExit(stop_app())
    if args.action == "restart":
        stop_app()
        time.sleep(0.5)
    raise SystemExit(start_app(no_browser=args.no_browser))

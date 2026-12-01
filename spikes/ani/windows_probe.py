"""Probe valid generated ANI files without applying system cursors."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import sys
import json

class IconInfo(c.Structure):
    _fields_ = [("is_icon", w.BOOL), ("x", w.DWORD), ("y", w.DWORD),
                ("mask", w.HBITMAP), ("color", w.HBITMAP)]

user = c.WinDLL("user32", use_last_error=True)
gdi = c.WinDLL("gdi32", use_last_error=True)
user.LoadImageW.argtypes = [w.HINSTANCE, w.LPCWSTR, w.UINT, c.c_int, c.c_int, w.UINT]
user.LoadImageW.restype = w.HANDLE
user.GetIconInfo.argtypes = [w.HANDLE, c.POINTER(IconInfo)]
user.GetIconInfo.restype = w.BOOL
user.DestroyCursor.argtypes = [w.HANDLE]
gdi.DeleteObject.argtypes = [w.HANDLE]
paths = [Path(argument).resolve() for argument in sys.argv[1:]]
for path in paths or sorted((Path(__file__).resolve().parents[1] / "out").glob("*.ani")):
    handle = user.LoadImageW(None, str(path), 2, 48, 48, 0x10)
    if not handle:
        raise c.WinError(c.get_last_error())
    try:
        info = IconInfo()
        if not user.GetIconInfo(handle, c.byref(info)):
            raise c.WinError(c.get_last_error())
        try:
            assert not info.is_icon
            manifest = path.parent / "manifest.json"
            if manifest.exists():
                entry = next(item for item in json.loads(manifest.read_text(encoding="utf-8"))["roles"].values()
                             if item.get("ani") == path.name)
                expected = tuple(entry["hotspot"])
            else:
                expected = (24,24) if path.name == "midnight-smoke-busy.ani" else (11,19)
            assert (info.x, info.y) == expected
            print(f"{path.name}: LoadImageW and hotspot {(info.x, info.y)} pass")
        finally:
            for bitmap in (info.mask, info.color):
                if bitmap:
                    gdi.DeleteObject(bitmap)
    finally:
        user.DestroyCursor(handle)

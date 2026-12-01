"""Verify explicitly indexed Windows drawing on opaque DIB backgrounds."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
from PIL import Image
from decode import decode

user = c.WinDLL("user32", use_last_error=True)
gdi = c.WinDLL("gdi32", use_last_error=True)

class BitmapInfo(c.Structure):
    _fields_ = [("size", w.DWORD), ("width", w.LONG), ("height", w.LONG),
                ("planes", w.WORD), ("depth", w.WORD), ("compression", w.DWORD),
                ("bytes", w.DWORD), ("xppm", w.LONG), ("yppm", w.LONG),
                ("used", w.DWORD), ("important", w.DWORD)]

def api(dll, name, result, *args):
    function = getattr(dll, name)
    function.restype = result
    function.argtypes = args
    return function

load = api(user, "LoadImageW", w.HANDLE, w.HINSTANCE, w.LPCWSTR, w.UINT,
           c.c_int, c.c_int, w.UINT)
draw = api(user, "DrawIconEx", w.BOOL, w.HDC, c.c_int, c.c_int, w.HANDLE,
           c.c_int, c.c_int, w.UINT, w.HBRUSH, w.UINT)
destroy = api(user, "DestroyCursor", w.BOOL, w.HANDLE)
new_dc = api(gdi, "CreateCompatibleDC", w.HDC, w.HDC)
del_dc = api(gdi, "DeleteDC", w.BOOL, w.HDC)
new_bitmap = api(gdi, "CreateDIBSection", w.HBITMAP, w.HDC, c.POINTER(BitmapInfo),
                 w.UINT, c.POINTER(c.c_void_p), w.HANDLE, w.DWORD)
select = api(gdi, "SelectObject", w.HANDLE, w.HDC, w.HANDLE)
delete = api(gdi, "DeleteObject", w.BOOL, w.HANDLE)
flush = api(gdi, "GdiFlush", w.BOOL)

def verify(path):
    frames, steps = decode(path.read_bytes())
    cursor = load(None, str(path.resolve()), 2, 48, 48, 0x10)
    if not cursor:
        raise c.WinError(c.get_last_error())
    dc = new_dc(None)
    pointer = c.c_void_p()
    bitmap = new_bitmap(dc, c.byref(BitmapInfo(40,48,-48,1,32)), 0, c.byref(pointer), None, 0)
    if not bitmap:
        del_dc(dc)
        destroy(cursor)
        raise c.WinError(c.get_last_error())
    original = select(dc, bitmap)
    largest = 0
    try:
        for shade in (24, 238):
            background = Image.new("RGBA", (48,48), (shade, shade, shade, 255))
            for step, (index, _) in enumerate(steps):
                c.memmove(pointer, background.tobytes("raw", "BGRA"), 9216)
                if not draw(dc,0,0,cursor,48,48,step,None,3):
                    raise c.WinError(c.get_last_error())
                flush()
                actual = Image.frombytes("RGBA",(48,48),c.string_at(pointer,9216),"raw","BGRA").convert("RGB")
                expected = Image.alpha_composite(background, frames[index][0]).convert("RGB")
                diff = max(abs(a-b) for a,b in zip(actual.tobytes(),expected.tobytes(),strict=True))
                assert diff <= 2, (path.name, shade, step, index, diff)
                largest = max(largest, diff)
    finally:
        select(dc, original)
        delete(bitmap)
        del_dc(dc)
        destroy(cursor)
    print(f"{path}: {len(steps)} steps x 2 backgrounds; max RGB delta {largest}")

if __name__ == "__main__":
    import sys
    for filename in sys.argv[1:]:
        verify(Path(filename))

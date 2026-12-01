"""Read reference cursor geometry from Win32 without applying a scheme."""
import ctypes as c
from ctypes import wintypes as w
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw
from windows_frames import (BitmapInfo,api,user,new_dc,del_dc,new_bitmap,
                            select,delete,draw,flush,load,destroy,gdi)

class IconInfo(c.Structure):
    _fields_ = [("icon",w.BOOL),("x",w.DWORD),("y",w.DWORD),
                ("mask",w.HBITMAP),("color",w.HBITMAP)]

class Bitmap(c.Structure):
    _fields_ = [("type",w.LONG),("width",w.LONG),("height",w.LONG),
                ("stride",w.LONG),("planes",w.WORD),("depth",w.WORD),("bits",c.c_void_p)]

load_cursor = api(user,"LoadCursorW",w.HANDLE,w.HINSTANCE,c.c_void_p)
get_info = api(user,"GetIconInfo",w.BOOL,w.HANDLE,c.POINTER(IconInfo))
get_object = api(gdi,"GetObjectW",c.c_int,w.HANDLE,c.c_int,c.c_void_p)

def probe(directory, reference_files=False):
    directory.mkdir(parents=True,exist_ok=True)
    slots = {"alternate":32516,"location":32671,"person":32672,"move":32646,
             "precision":32515}
    page = Image.new("RGB",(48*len(slots),48),"#f4f4f4")
    records = {}
    filenames = {"alternate":"aero_up.cur","location":"aero_pin.cur","person":"aero_person.cur",
                 "move":"aero_move.cur","precision":"cross_r.cur"}
    for i,(role, id_) in enumerate(slots.items()):
        reference = Path("C:/Windows/Cursors")/filenames[role]
        handle = (load(None,str(reference),2,32,32,0x10) if reference_files
                  else load_cursor(None,c.c_void_p(id_)))
        if not handle:
            records[role] = {"id":id_,"load_error":c.get_last_error()}
            continue
        info = IconInfo()
        if not get_info(handle,c.byref(info)):
            raise c.WinError(c.get_last_error())
        try:
            bitmap = Bitmap()
            if not get_object(info.color or info.mask,c.sizeof(bitmap),c.byref(bitmap)):
                raise c.WinError(c.get_last_error())
            height = bitmap.height if info.color else bitmap.height//2
            records[role] = {"id":id_,"native_size":[bitmap.width,height],"hotspot":[info.x,info.y],
                             "source":reference.name if reference_files else "active_system_scheme"}
            dc = new_dc(None)
            pixels = c.c_void_p()
            dib = new_bitmap(dc,c.byref(BitmapInfo(40,48,-48,1,32)),0,c.byref(pixels),None,0)
            if not dib:
                del_dc(dc)
                raise c.WinError(c.get_last_error())
            old = select(dc,dib)
            try:
                c.memset(pixels,244,9216)
                if not draw(dc,0,0,handle,bitmap.width,height,0,None,3):
                    raise c.WinError(c.get_last_error())
                flush()
                raster = Image.frombytes("RGB",(48,48),c.string_at(pixels,9216),"raw","BGRX")
                page.paste(raster,(i*48,0))
                mark = ImageDraw.Draw(page)
                x,y = i*48+info.x,info.y
                mark.ellipse((x-2,y-2,x+2,y+2),outline="#ed3262")
            finally:
                select(dc,old)
                delete(dib)
                del_dc(dc)
        finally:
            for object_ in (info.mask,info.color):
                if object_:
                    delete(object_)
            if reference_files:
                destroy(handle)
    page.save(directory/"windows-stock-cursors.png")
    page.resize((page.width*4,page.height*4),Image.Resampling.NEAREST).save(directory/"windows-stock-cursors-4x.png")
    (directory/"windows-stock-cursors.json").write_text(json.dumps(records,indent=2)+"\n")
    print(json.dumps(records))

if __name__ == "__main__":
    probe(Path(sys.argv[1]), "--aero" in sys.argv[2:])


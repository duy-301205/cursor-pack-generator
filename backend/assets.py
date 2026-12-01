"""Bounded user asset import; external files remain read-only."""
from io import BytesIO

from PIL import Image, UnidentifiedImageError
from engine.assets import vector
from .store import DomainError

KINDS={"reference","decorative","texture","character-part","functional","cover"}
LIMIT=4*1024*1024

def inspect_input(path,kind):
    if kind not in KINDS:
        raise DomainError("invalid_asset","Unsupported asset kind")
    with path.open("rb") as stream:
        raw=stream.read(LIMIT+1)
    if not raw or len(raw)>LIMIT:
        raise DomainError("invalid_asset","Input exceeds asset budget")
    try:
        if raw.startswith(b"\x89PNG\r\n\x1a\n"):
            with Image.open(BytesIO(raw),formats=["PNG"]) as image:
                if image.width*image.height>1024**2 or max(image.size)>1024 or image.n_frames!=1:
                    raise ValueError("PNG dimensions or frame count unsupported")
                image.verify()
            with Image.open(BytesIO(raw),formats=["PNG"]) as image:
                image.load()
            return raw,"image/png",".png"
        if raw.lstrip().startswith(b"<") and kind!="cover":
            vector(raw)
            return raw,"image/svg+xml",".svg"
        raise ValueError("expected PNG or supported SVG")
    except (ValueError,KeyError,SyntaxError,OSError,UnidentifiedImageError) as error:
        raise DomainError("invalid_asset",str(error)) from error

def mime_for(path):
    return {".png":"image/png",".svg":"image/svg+xml",".ani":"application/x-navi-animation",
            ".zip":"application/zip",".json":"application/json"}.get(path.suffix,"application/octet-stream")


"""Run unmodified validator functions read from Cursor Studio in isolation."""
import ast
import json
from dataclasses import dataclass
from pathlib import Path
from struct import Struct, unpack_from
from types import ModuleType
from unittest.mock import patch
import sys

studio = Path(sys.argv[1]).resolve() / "backend/app/services"
assets = ModuleType("app.services.admin_assets")
assets.__dict__.update(dataclass=dataclass, unpack_from=unpack_from, Struct=Struct)

def load_selected(file, names, namespace):
    tree = ast.parse(file.read_text(encoding="utf-8"), filename=str(file))
    selected = []
    for node in tree.body:
        targets = getattr(node, "targets", ())
        if getattr(node, "name", None) in names or any(
            getattr(target, "id", None) in names for target in targets
        ):
            selected.append(node)
    header = ast.parse("from __future__ import annotations").body
    exec(compile(ast.Module(body=header+selected, type_ignores=[]), str(file), "exec"), namespace)

with patch.dict(sys.modules, {assets.__name__: assets}):
    cur = studio / "cur_encoder.py"
    tree = ast.parse(cur.read_text(encoding="utf-8"))
    names = {"inspect_cur_header"}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names.update(target.id for target in node.targets if isinstance(target, ast.Name))
    load_selected(cur, names, assets.__dict__)
    load_selected(studio / "admin_assets.py",
                  {"MAX_UPLOAD_BYTES", "InvalidAsset", "AssetBytes", "_validate_cursor"},
                  assets.__dict__)
    ani = ModuleType("studio_ani")
    with patch.dict(sys.modules, {ani.__name__: ani}):
        file = studio / "ani_validator.py"
        exec(compile(file.read_text(encoding="utf-8"), str(file), "exec"), ani.__dict__)
        paths = [Path(argument).resolve() for argument in sys.argv[2:]]
        for path in paths or sorted((Path(__file__).resolve().parents[1] / "out").glob("*.ani")):
            result = ani.validate_ani_cursor(path.read_bytes())
            assert (result.width, result.height) == (48, 48)
            manifest = path.parent / "manifest.json"
            if manifest.exists():
                entry = next(item for item in json.loads(manifest.read_text(encoding="utf-8"))["roles"].values()
                             if item.get("ani") == path.name)
                expected = tuple(entry["hotspot"])
                preview_path = path.with_name(entry["preview"])
            else:
                expected = (24,24) if path.name == "midnight-smoke-busy.ani" else (11,19)
                preview_path = path.with_name(path.stem + "-preview.png")
            assert (result.hotspot_x, result.hotspot_y) == expected
            from decode import read_frame
            from PIL import Image
            first, _ = read_frame(result.first_frame)
            with Image.open(preview_path) as preview:
                assert first.tobytes() == preview.tobytes()
            print(path.name, "Cursor Studio validator and first playback frame pass")

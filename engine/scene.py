"""Scene records and JSON round trip; group transforms stay explicit."""
from dataclasses import asdict, dataclass, field, replace

from poc.model import Layer, Shape
from .contracts import ROLES

@dataclass(frozen=True)
class Node:
    layer: Layer
    parent: str | None = None
    visible: bool = True
    style: dict = field(default_factory=dict)
    attachments: dict = field(default_factory=dict)
    mask: str | None = None

@dataclass(frozen=True)
class Scene:
    role: str
    nodes: tuple[Node,...]
    anchor: tuple[float,float]
    semantics: str
    scale: float = 1
    schema_version: int = 2

    def to_dict(self, root):
        result = asdict(self)
        for node in result["nodes"]:
            if node["layer"]["raster"] is not None:
                node["layer"]["raster"] = node["layer"]["raster"].resolve().relative_to(root.resolve()).as_posix()
        return result

    @classmethod
    def from_dict(cls, data, root):
        if data["schema_version"]!=2:
            raise ValueError("unknown scene schema")
        contract = ROLES.get(data["role"])
        if not contract or data["semantics"]!=contract.anchor or not .5 <= data["scale"] <= 2:
            raise ValueError("scene disagrees with role or scale contract")
        nodes = []
        for record in data["nodes"]:
            args = dict(record["layer"])
            args["shapes"] = tuple(Shape(x["kind"],tuple(map(tuple,x["points"])),x["color"],x["width"])
                                   for x in args["shapes"])
            if args["raster"]:
                path = (root/args["raster"]).resolve()
                if not path.is_relative_to(root.resolve()) or path.suffix.lower()!=".png":
                    raise ValueError("invalid raster slot")
                args["raster"] = path
            for key in ("center","offset"):
                args[key] = tuple(args[key])
            nodes.append(Node(Layer(**args),record["parent"],record["visible"],record["style"],
                              {key:tuple(value) if isinstance(value,list) else value
                               for key,value in record["attachments"].items()},record["mask"]))
        return cls(data["role"],tuple(nodes),tuple(data["anchor"]),data["semantics"],data["scale"])

    def flattened(self):
        slots = {}
        if len({node.layer.id for node in self.nodes})!=len(self.nodes):
            raise ValueError("duplicate layer IDs")
        for node in self.nodes:
            layer = node.layer
            if not 0<=layer.opacity<=1:
                raise ValueError("invalid layer opacity")
            if node.parent is not None:
                parent = slots.get(node.parent)
                if parent is None or parent.layer.functional or parent.layer.shapes or parent.layer.raster:
                    raise ValueError("group must precede child and use empty nonfunctional geometry")
                px,py = parent.layer.offset
                x,y = layer.offset
                layer = replace(layer,offset=(px+x,py+y),opacity=layer.opacity*parent.layer.opacity)
                node = replace(node,layer=layer,visible=node.visible and parent.visible,
                               style={**parent.style,**node.style})
            slots[layer.id] = node
        return tuple(node for node in slots.values() if node.visible and (node.layer.shapes or node.layer.raster))


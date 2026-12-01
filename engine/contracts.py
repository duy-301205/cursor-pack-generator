"""Phase 2 role and family capability registries."""
from dataclasses import dataclass

@dataclass(frozen=True)
class RoleContract:
    id: str
    purpose: str
    geometry: str
    components: tuple[str, ...]
    anchor: str
    axis: str | None = None
    animated: bool = False
    visual_span: int = 37
    strategies: tuple[str, ...] = ("procedural","hybrid","custom")
    decorative_rule: str = "preserve functional silhouette and hotspot clearance"
    functional_mask_rule: str = "include semantic select shape; track decorative coverage separately"
    geometry_rule: str = "preserve semantic components at 48 px"
    validation: tuple[str, ...] = ("safe-padding","functional-mask","semantic-hotspot")

    @property
    def hotspot_rule(self):
        return "near functional coverage" if self.anchor == "tip" else "allow empty semantic center"

    @property
    def animation_rule(self):
        return "fixed anchor and functional layers" if self.animated else "static geometry"

def contract(id_, purpose, geometry, components, anchor="center", **options):
    return RoleContract(id_,purpose,geometry,tuple(components.split()),anchor,**options)

ROLES = {role.id:role for role in (
    contract("pointer","Normal select","arrow", "arrow","tip"),
    contract("help","Help select","arrow", "arrow question","tip",visual_span=35),
    contract("working","Background progress","arrow", "arrow waiting_effect","tip",animated=True,visual_span=35),
    contract("busy","Wait","wait", "wait_core waiting_effect",animated=True,visual_span=36),
    contract("precision","Precise select","reticle", "four_branches"),
    contract("text","Text insert","ibeam", "stem caps"),
    contract("handwriting","Write","pen", "barrel nib","tip"),
    contract("unavailable","Operation denied","prohibition", "ring slash"),
    contract("resize_vertical","Resize vertically","resize", "shaft arrowheads",axis="vertical"),
    contract("resize_horizontal","Resize horizontally","resize", "shaft arrowheads",axis="horizontal"),
    contract("resize_diagonal_nwse","Resize NW to SE","resize", "shaft arrowheads",axis="nwse"),
    contract("resize_diagonal_nesw","Resize NE to SW","resize", "shaft arrowheads",axis="nesw"),
    contract("move","Move in four directions","move", "cross four_arrowheads"),
    contract("alternate","Alternate select","up", "up_arrow","tip"),
    contract("link","Follow link","hand", "hand index","tip",animated=True),
    contract("location","Select location","hand", "hand index pin","tip",visual_span=35),
    contract("person","Select person","hand", "hand index person_badge","tip",visual_span=35),
)}

@dataclass(frozen=True)
class ShapeFamily:
    id: str
    geometry: str
    style: dict
    roles: frozenset[str]
    variants: tuple[str, ...] = ("default","slender","broad")
    strategies: tuple[str, ...] = ("procedural","hybrid","custom")
    motif_types: tuple[str,...] = ("png","svg")
    anchors: tuple[str,...] = ("tip","center")
    animation_capabilities: tuple[str,...] = ("working","busy","link")
    fallback: tuple[str,...] = ("explicit-family-override","custom-art")

FAMILIES: dict[str,ShapeFamily] = {}

def register_family(family):
    if family.id in FAMILIES or not family.roles or not family.roles <= ROLES.keys():
        raise ValueError(f"invalid or duplicate family {family.id}")
    FAMILIES[family.id] = family

for name, geometry, colors, surface in (
    ("crystal","crystal",("#70d9f2","#337da4","#e7fbff","#192d48"),"faceted"),
    ("leaf","leaf",("#ee854a","#a43f33","#ffe0a0","#412333"),"botanical"),
    ("flowing","flowing",("#ac92d5","#665184","#e6d6ff","#30223e"),"ribbon"),
    ("pixel","pixel",("#ffcf56","#d76c42","#fff2ae","#38294c"),"8-bit enamel"),
):
    register_family(ShapeFamily(name,geometry,{"palette":dict(zip(("body","shade","glint","ink"),colors)),
                    "material":surface,"shape_language":geometry,"pixel_art":name=="pixel"},frozenset(ROLES)))


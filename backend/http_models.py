"""Versioned request/response DTOs. Nested engine JSON has separate schemas."""
from typing import Annotated,Any,Literal
from pydantic import BaseModel,ConfigDict,Field,StringConstraints

Id=Annotated[str,StringConstraints(pattern=r"^[a-f0-9]{32}$")]
Version=Annotated[int,Field(ge=1)]
Title=Annotated[str,StringConstraints(strip_whitespace=True,min_length=1,max_length=120)]
Slot=Annotated[str,StringConstraints(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")]
Role=Literal["pointer","help","working","busy","precision","text","handwriting","unavailable",
             "resize_vertical","resize_horizontal","resize_diagonal_nwse","resize_diagonal_nesw",
             "move","alternate","link","location","person"]
Kind=Literal["reference","decorative","texture","character-part","functional","cover"]
Scope=Literal["single","selected","animation","full","source"]
JsonObject=dict[str,Any]

class Model(BaseModel):
    model_config=ConfigDict(extra="forbid")

class Problem(Model):
    code:str
    message:str
    details:JsonObject
    retryable:bool
    request_id:str

class Concept(Model):
    schema_version:Literal[2]
    slug:Annotated[str,StringConstraints(pattern=r"^[a-z][a-z0-9-]{0,63}$")]
    name:Title
    family:Slot
    description:str=Field(default="",max_length=8000)
    style:JsonObject=Field(default_factory=dict)
    roles:dict[Role,JsonObject]=Field(default_factory=dict)
    preferences:JsonObject=Field(default_factory=dict)
    assets:dict[Slot,dict[Literal["asset_id"],Id]]=Field(default_factory=dict)
    seed:int|None=None

class Create(Model):
    name:Title
    concept:Concept

class Update(Model):
    version:Version
    name:Title|None=None
    concept:Concept|None=None
    state:Literal["active","archived"]|None=None

class Name(Model):
    name:Title

class Confirm(Model):
    confirm:bool

class Versioned(Model):
    version:Version

class Delete(Versioned):
    confirm:bool

class Reference(Versioned):
    asset_id:Id

class Selection(Model):
    roles:list[Role]=Field(default_factory=list,max_length=17)

class Generate(Selection):
    candidate:bool=False
    override:JsonObject|None=None

class Animate(Model):
    spec:JsonObject|None=None
    candidate:bool=False

class Draft(Model):
    role:Role
    kind:Literal["role","animation"]
    data:JsonObject

class Save(Versioned):
    data:JsonObject

class Approval(Model):
    actor:Title
    approved:bool

class Lock(Versioned):
    locked:bool

class Warning(Model):
    reason:Title

class Cover(Model):
    background:str|None="#241b32"
    span:float=Field(default=290,ge=32,le=464)
    position:tuple[float,float]=(256,244)
    padding:int=Field(default=12,ge=0,le=96)
    role:Role="pointer"
    title:str|None=None
    asset_id:Id|None=None

class Thumbnail(Versioned):
    cover:Cover

class Export(Selection):
    scope:Scope="full"
    report:Id|None=None
    cover:Cover=Field(default_factory=Cover)

class Job(Model):
    id:Id
    project:Id
    kind:str
    state:Literal["queued","running","succeeded","failed","canceled"]
    stage:str
    done:int
    total:int
    progress:float|None
    can_cancel:bool
    can_retry:bool
    created:str
    started:str|None
    finished:str|None
    result:JsonObject|None
    error:JsonObject|None
    events:list[JsonObject]


class AssetInfo(Model):
    dimensions:tuple[float,float]|None=None
    alpha:bool|None=None
    alpha_bounds:tuple[int,int,int,int]|None=None

class AssetView(Model):
    id:Id
    project:Id
    hash:str
    kind:Kind
    created:str
    provenance:str
    mime:str
    bytes:int
    info:AssetInfo
    usage:list[Id]
    preview_url:str
    download_url:str

class ProjectView(Model):
    id:Id
    name:str
    state:str
    version:int
    concept:JsonObject
    created:str
    updated:str
    thumbnail:str|None
    schema_version:int
    roles:dict[Role,JsonObject]

class Summary(Model):
    id:Id
    name:str
    state:str
    version:int
    slug:str
    thumbnail:bool
    thumbnail_url:str|None=None
    created:str
    updated:str
    schema_version:int
    complete_roles:int
    approved_roles:int
    locked_roles:int
    complete_animations:int
    qc:JsonObject
    latest_export:Id|None

class RoleView(Model):
    role:Role
    contract:JsonObject
    current_revision:Id|None
    animation_revision:Id|None
    approval:JsonObject|None
    locked:bool
    draft_dirty:bool
    job:JsonObject|None
    qc:str
    export_id:Id|None
    hotspot:tuple[int,int]|None
    family:str|None
    variants:list[str]
    artifacts:dict[str,str]

class DraftView(Model):
    id:Id
    project:Id
    role:Role
    kind:Literal["role","animation"]
    base:Id|None
    version:int
    data:JsonObject
    updated:str

class PhysicalFrame(Model):
    index:int
    hotspot:tuple[int,int]
    url:str

class PlaybackStep(Model):
    step:int
    frame:int
    jiffies:int
    timestamp_jiffies:int
    timestamp_ms:float
    duration_ms:float
    hotspot:tuple[int,int]

class Playback(Model):
    preview_kind:Literal["decoded_ani"]
    header:dict[str,int]
    physical_frames:list[PhysicalFrame]
    steps:list[PlaybackStep]
    duration_jiffies:int
    preview_url:str
    frame_set_url:str
    sheet_url:str
    spec_url:str

class ReportView(Model):
    id:Id
    project:Id
    roles:list[Role]
    issues:list[JsonObject]
    visual_review:str
    fingerprint:str
    created:str
    stale:bool

class ExportView(Model):
    id:Id
    name:str
    created:str
    hash:str
    scope:Scope
    download_url:str
    verification:Literal["passed"]
    manifest:JsonObject

class Page(BaseModel):
    total:int
    offset:int
    limit:int

class ProjectPage(Page):
    items:list[Summary]

class AssetPage(Page):
    items:list[AssetView]

class JobPage(Page):
    items:list[Job]


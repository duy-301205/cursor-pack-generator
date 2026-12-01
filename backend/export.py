"""Frozen export snapshots, actual art sheets and independently verified ZIPs."""
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageDraw, ImageFilter
from animation.codec import decode_playback
from engine.contracts import ROLES
from engine.scene import Scene
from .quality import png
from .store import DomainError,dump,load,now,relative,uid

DYNAMIC=("busy","working","link")
ZLIMIT=64*1024*1024

def png_bytes(image):
    stream=BytesIO()
    image.save(stream,format="PNG")
    return stream.getvalue()

def sheet(entries):
    count=len(entries)
    width=112
    page=Image.new("RGB",(width*min(8,count),180*((count+7)//8)),"#ebe8ec")
    brush=ImageDraw.Draw(page)
    for i,(label,image) in enumerate(entries):
        x,y=(i%8)*width,(i//8)*180
        brush.text((x+3,y+3),label,fill="#271f2b")
        for j,color in enumerate(("#f9f7f1","#211f28","#b6b6b6")):
            ox,oy=x+32,y+21+50*j
            brush.rectangle((ox,oy,ox+47,oy+47),fill=color)
            if j==2:
                for xx in range(0,48,8):
                    for yy in range(0,48,8):
                        if (xx+yy)//8%2:
                            brush.rectangle((ox+xx,oy+yy,ox+xx+7,oy+yy+7),fill="#e0e0e0")
            page.paste(image,(ox,oy),image)
    return page

def cover(scene,style,options,source=None):
    background=options.get("background","#241b32")
    canvas=Image.new("RGBA",(512,512),background if background is not None else (0,0,0,0))
    span=float(options.get("span",290))
    center=tuple(options.get("position",(256,244)))
    padding=int(options.get("padding",12))
    if len(center)!=2 or not 32<=span<=464 or not 0<=padding<=96 or not all(padding+span/2<=x<=512-padding-span/2 for x in center):
        raise DomainError("invalid_cover","Cover scale or placement exceeds canvas")
    if source is not None:
        art=png(source).convert("RGBA")
        if min(art.size)<256:
            raise DomainError("invalid_cover","Use cover artwork at least 256 px in each dimension")
        art.thumbnail((round(span),round(span)),Image.Resampling.LANCZOS)
        canvas.alpha_composite(art,(round(center[0]-art.width/2),round(center[1]-art.height/2)))
    else:
        factor=span/48
        # Render in cover coordinates rather than resampling cursor pixels.
        count=0
        for node in scene.flattened():
            layer=node.layer
            if layer.raster:
                if layer.functional:
                    raise DomainError("invalid_cover","Custom raster pointer needs high-resolution cover artwork")
                continue
            temp=Image.new("RGBA",(512,512))
            draw=ImageDraw.Draw(temp)
            palette={**style["palette"],**node.style.get("palette",{})}
            if style.get("fill"):
                palette["body"]=style["fill"]
            for shape in layer.shapes:
                points=[(center[0]+factor*(x+layer.offset[0]-24),center[1]+factor*(y+layer.offset[1]-24))
                        for x,y in shape.points]
                ink=palette.get(shape.color,shape.color)
                if shape.kind=="polygon":
                    draw.polygon(points,fill=ink)
                elif shape.kind=="line":
                    draw.line(points,fill=ink,width=max(1,round(factor*shape.width)),joint="curve")
                elif shape.kind=="dot":
                    x,y=points[0]
                    r=shape.width*factor
                    draw.ellipse((x-r,y-r,x+r,y+r),fill=ink)
                count+=1
            if layer.functional and style["outline"]:
                radius=max(1,round(style["outline"]*factor))
                silhouette=temp.getchannel("A").filter(ImageFilter.MaxFilter(2*radius+1))
                stroke=Image.new("RGBA",temp.size,palette["ink"])
                stroke.putalpha(silhouette)
                stroke.alpha_composite(temp)
                temp=stroke
            if layer.opacity!=1:
                temp.putalpha(temp.getchannel("A").point(lambda a:round(a*layer.opacity)))
            canvas.alpha_composite(temp)
        if not count:
            raise DomainError("invalid_cover","No vector artwork for cover")
    title=options.get("title")
    if title:
        ImageDraw.Draw(canvas).text((256,480),str(title)[:60],fill="#f8f4ff",anchor="mm")
    return canvas

def verify_zip(raw):
    with ZipFile(BytesIO(raw)) as archive:
        info=archive.infolist()
        names=[entry.filename for entry in info]
        if not info or sum(entry.file_size for entry in info)>ZLIMIT or len(names)!=len({name.casefold() for name in names}):
            raise DomainError("invalid_zip","ZIP budget or duplicate path")
        for name in names:
            relative(name)
            if name.lower().endswith(".cur"):
                raise DomainError("invalid_zip","Standalone CUR is forbidden")
        if archive.testzip():
            raise DomainError("invalid_zip","ZIP CRC failed")
        m=load(archive.read("manifest.json"))
        if set(m["sha256"])|{"manifest.json"}!=set(names):
            raise DomainError("invalid_zip","Membership disagrees with manifest")
        for name,digest in m["sha256"].items():
            if sha256(archive.read(name)).hexdigest()!=digest:
                raise DomainError("invalid_zip","File digest mismatch",{"name":name})
        if m["scope"]=="source":
            return m
        slug=m["slug"]
        if m["scope"]=="full" and (set(m["roles"])!=ROLES.keys() or m["cover"]!=f"{slug}-cover-512.png"
            or m["comparison"]!=f"{slug}-comparison-17-cursors.png"):
            raise DomainError("invalid_zip","Incomplete full pack")
        if m["scope"] in ("single","animation") and len(m["roles"])!=1:
            raise DomainError("invalid_zip","Scope requires exactly one role")
        expected={"manifest.json"}
        for role,entry in m["roles"].items():
            if role not in ROLES or len(entry["hotspot"])!=2 or any(type(x) is not int or not 0<=x<48 for x in entry["hotspot"]):
                raise DomainError("invalid_zip","Invalid role or hotspot")
            if m["scope"]=="full" and ((role in DYNAMIC)!=("ani" in entry)):
                raise DomainError("invalid_zip","Full export animation set is incorrect")
            if m["scope"]=="animation" and "ani" not in entry:
                raise DomainError("invalid_zip","Animation scope requires an ANI")
            if entry["png"]!=f"{slug}-{role}-48.png":
                raise DomainError("invalid_zip","Invalid cursor filename")
            expected.add(entry["png"])
            rendered=png(archive.read(entry["png"]))
            if rendered.mode!="RGBA" or rendered.size!=(48,48) or rendered.getchannel("A").getextrema()[0]!=0:
                raise DomainError("invalid_zip","Invalid cursor pixels")
            if "ani" in entry:
                if (entry["ani"],entry["preview"],entry["sheet"])!=(f"{slug}-{role}-compatible.ani",f"{role}-preview.png",f"{slug}-{role}-animation-qc.png"):
                    raise DomainError("invalid_zip","ANI naming mismatch")
                expected.update(entry[k] for k in ("ani","preview","sheet"))
                frames,steps,_=decode_playback(archive.read(entry["ani"]))
                if m["scope"]=="full" and (len(frames)!=12 or steps!=tuple((i,6) for i in range(12))):
                    raise DomainError("invalid_zip","Full export timing must be 12×6")
                preview=png(archive.read(entry["preview"]))
                if (preview.mode!="RGBA" or preview.size!=(48,48)
                    or rendered.tobytes()!=preview.tobytes()
                    or frames[steps[0][0]][0].tobytes()!=preview.tobytes()
                    or list(frames[0][1])!=entry["hotspot"]):
                    raise DomainError("invalid_zip","ANI preview or hotspot differs")
        for key in ("cover","comparison"):
            if key in m:
                expected.add(m[key])
                image=png(archive.read(m[key]))
                if key=="cover" and (image.mode!="RGBA" or image.size!=(512,512)):
                    raise DomainError("invalid_zip","Invalid cover")
        if expected!=set(names):
            raise DomainError("invalid_zip","Unexpected artifact for export scope")
        return m

class Export:
    def prepare_export(self,c,project,payload,roles):
        scope=payload.get("scope","full")
        if scope not in ("full","single","selected","animation","source"):
            raise DomainError("invalid_scope","Unknown export scope")
        roles=tuple(ROLES) if scope=="full" else tuple(roles)
        if scope in ("single","animation") and len(roles)!=1:
            raise DomainError("invalid_scope","This scope requires one role")
        row=self.project(c,project,True)
        slots={role:dict(self.role(c,project,role)) for role in roles}
        concept=load(row["concept"])
        from re import fullmatch
        if not fullmatch(r"[a-z][a-z0-9-]{0,63}",concept["slug"]):
            raise DomainError("invalid_project","Invalid pack slug")
        ids={}
        for role,slot in slots.items():
            if slot["current"]:
                ids[role]={"role":self.revision(c,project,slot["current"])}
            elif scope!="source":
                raise DomainError("missing_role",f"Role {role} is missing")
            include=scope=="full" and role in DYNAMIC or scope=="animation" or scope=="source" and slot["animation"]
            if include:
                if not slot["animation"]:
                    raise DomainError("missing_animation",f"Animation {role} is missing")
                anim=self.revision(c,project,slot["animation"])
                if anim["base"]!=slot["current"]:
                    raise DomainError("stale_animation","Animation and role base differ")
                ids[role]["animation"]=anim
        approvals=[]
        qc_report=None
        if scope!="source":
            fingerprint=self.fingerprint(c,project,roles,slots)
            report=c.execute("SELECT * FROM reports WHERE id=? AND project=?",(payload.get("report"),project)).fetchone()
            if not report or report["fingerprint"]!=fingerprint:
                raise DomainError("stale_qc","Run QC on the current export scope")
            qc_report=load(report["data"])
            if any(issue["severity"]=="blocking" for issue in qc_report["issues"]):
                raise DomainError("blocking_qc","Resolve technical QC issues before exporting")
            if scope=="full":
                for issue in qc_report["issues"]:
                    if issue["severity"]=="warning" and not c.execute(
                        "SELECT 1 FROM acknowledgements WHERE report=? AND issue=? AND hash=? AND version=?",
                        (report["id"],issue["id"],issue["hash"],issue["version"])).fetchone():
                        raise DomainError("unacknowledged_warning","A full pack needs a warning decision")
            for revisions in ids.values():
                for item in revisions.values():
                    approval=c.execute("SELECT * FROM approvals WHERE revision=? AND scope='visual' AND hash=?",
                                       (item["id"],item["files"][item["data"]["artifact"]])).fetchone()
                    if scope=="full" and (not approval or approval["status"]!="approved"):
                        raise DomainError("approval_required","A full pack requires explicit visual approval",
                                          {"role":item["role"],"revision":item["id"]})
                    if approval:
                        approvals.append(dict(approval))
        cover_options=payload.get("cover",{})
        cover_hash=None
        if cover_options.get("asset_id"):
            found=c.execute("SELECT hash FROM assets WHERE project=? AND id=? AND kind='cover'",
                            (project,cover_options["asset_id"])).fetchone()
            if not found:
                raise DomainError("invalid_cover","Cover asset is unavailable")
            cover_hash=found["hash"]
        return {"id":uid(),"project":project,"scope":scope,"version":row["version"],
                "slug":concept["slug"],"concept":concept,"created":now(),
                "roles":ids,"report":qc_report,"approvals":approvals,"profile":"dword48",
                "cover":cover_options,"cover_hash":cover_hash,
                "assets":self.input_assets(c,project,concept)[1] if scope=="source" else {}}

    def export_bytes(self,snapshot,root):
        slug=snapshot["slug"]
        scope=snapshot["scope"]
        files={}
        manifest={"schema_version":1,"scope":scope,"slug":slug,"roles":{},
                  "snapshot":snapshot["id"],"profile":snapshot["profile"]}
        if scope=="source":
            files["project.json"]=dump(snapshot).encode()
            for name,digest in snapshot["assets"].items():
                files[relative(name)]=self.store.read(digest)
            for revisions in snapshot["roles"].values():
                for rev in revisions.values():
                    files.update({f"revisions/{rev['id']}/{relative(name)}":self.store.read(digest)
                                  for name,digest in rev["files"].items()})
        else:
            rows=[]
            for role,revisions in snapshot["roles"].items():
                rev=revisions["role"]
                data=rev["data"]
                name=f"{slug}-{role}-48.png"
                image=self.store.read(rev["files"][data["artifact"]])
                entry={"png":name,"hotspot":data["hotspot"],"role_revision":rev["id"]}
                if "animation" in revisions:
                    anim=revisions["animation"]
                    d=anim["data"]
                    content=self.store.read(anim["files"][d["artifact"]])
                    frames,steps,_=decode_playback(content)
                    idx=steps[0][0]
                    if list(frames[idx][1])!=data["hotspot"]:
                        raise DomainError("hotspot_conflict","Animation hotspot differs from base revision")
                    preview=f"{role}-preview.png"
                    image=self.store.read(anim["files"][d["preview"]])
                    if png(image).tobytes()!=frames[idx][0].tobytes():
                        raise DomainError("preview_conflict","Decoded preview changed")
                    files[preview]=image
                    ani=f"{slug}-{role}-compatible.ani"
                    files[ani]=content
                    sheet_name=f"{slug}-{role}-animation-qc.png"
                    files[sheet_name]=png_bytes(sheet([(f"{i+1:02} f{physical} {rate}j",frames[physical][0])
                                                        for i,(physical,rate) in enumerate(steps)]))
                    entry.update(ani=ani,preview=preview,sheet=sheet_name,animation_revision=anim["id"])
                files[name]=image
                manifest["roles"][role]=entry
                rows.append((role,png(image)))
            if scope=="full":
                cover_options=snapshot["cover"]
                role=cover_options.get("role","pointer")
                rev=snapshot["roles"][role]["role"]
                info=rev["data"]
                scene=Scene.from_dict(load(self.store.read(rev["files"][info["scene"]])),root)
                style=load(self.store.read(rev["files"][info["plan"]]))[role]["style"]
                source=self.store.read(snapshot["cover_hash"]) if snapshot["cover_hash"] else None
                manifest["cover"]=f"{slug}-cover-512.png"
                manifest["comparison"]=f"{slug}-comparison-17-cursors.png"
                files[manifest["cover"]]=png_bytes(cover(scene,style,cover_options,source))
                files[manifest["comparison"]]=png_bytes(sheet(rows))
        manifest["sha256"]={name:sha256(raw).hexdigest() for name,raw in files.items()}
        stage=root/"export.zip"
        with ZipFile(stage,"x",ZIP_DEFLATED) as archive:
            for name,raw in files.items():
                archive.writestr(name,raw)
            archive.writestr("manifest.json",dump(manifest))
        raw=stage.read_bytes()
        verify_zip(raw)
        return raw

    def publish_export(self,c,project,snapshot,raw):
        self.project(c,project)
        digest=self.store.put(c,raw,"application/zip")
        scope=snapshot["scope"]
        name=f"{snapshot['slug']}-{'17-roles-complete' if scope=='full' else scope}.zip"
        c.execute("INSERT INTO exports VALUES(?,?,?,?,?,?)",
                  (snapshot["id"],project,dump(snapshot),digest,name,now()))
        return {"id":snapshot["id"],"name":name,"hash":digest,"scope":scope}

    def exports(self,project):
        with self.store.connection() as c:
            self.project(c,project)
            return [{**dict(row),"snapshot":load(row["snapshot"])} for row in c.execute(
                "SELECT * FROM exports WHERE project=? ORDER BY rowid DESC",(project,))]

    def export_file(self,project,export,directory):
        with self.store.connection() as c:
            row=c.execute("SELECT name,hash FROM exports WHERE project=? AND id=?",(project,export)).fetchone()
            if not row:
                raise DomainError("unknown_export","Export not found")
        directory=Path(directory).resolve(strict=True)
        if not directory.is_dir():
            raise DomainError("invalid_directory","Export destination must be a directory")
        destination=directory/relative(row["name"])
        temporary=directory/f".{uid()}.part"
        try:
            raw=self.store.read(row["hash"])
            verify_zip(raw)
            with temporary.open("xb") as out:
                out.write(raw)
                out.flush()
                os.fsync(out.fileno())
            os.link(temporary,destination)  # Atomic no-overwrite publication on local NTFS.
        finally:
            temporary.unlink(missing_ok=True)
        return destination


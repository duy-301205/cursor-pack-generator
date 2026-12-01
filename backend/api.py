"""FastAPI v1 adapter. All workflow writes delegate to Application Services."""
from contextlib import asynccontextmanager
from hashlib import sha256
import logging
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory
from typing import Annotated
from zipfile import BadZipFile

from fastapi import APIRouter, Depends, FastAPI, File, Form, Header, Path as PathParam, Query, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse
from fastapi.security import HTTPBearer
from starlette.exceptions import HTTPException
from animation.motion import metadata
from animation.sample_extensions import install

from .assets import LIMIT
from .http_runtime import Admission,Runtime,exclusive_workspace,problem
from .http_models import (Animate,Approval,Confirm,Create,Delete,Draft,Export,Generate,Id,Job,Kind,Lock,
                         Name,Problem,Reference,Role,Save,Selection,Slot,Thumbnail,Update,Version,Versioned,Warning)
from .export import png_bytes,verify_zip
from .backup import verify_backup
from .http_models import AssetPage,AssetView,DraftView,ExportView,JobPage,Playback,ProjectPage,ProjectView,ReportView,RoleView,Summary
from .resources import Workspace,capabilities,missing,require_version
from .store import DomainError

LOG=logging.getLogger("cursor_api")
Offset=Annotated[int,Query(ge=0)]
Limit=Annotated[int,Query(ge=1,le=100)]
Idem=Annotated[str|None,Header(alias="Idempotency-Key",pattern=r"^[A-Za-z0-9._:-]{8,100}$")]

def service(request:Request)->Workspace:
    return request.app.state.runtime.workspace

App=Annotated[Workspace,Depends(service)]
router=APIRouter(prefix="/api/v1",dependencies=[Depends(HTTPBearer(auto_error=False))],
                 responses={code:{"model":Problem} for code in (400,401,403,404,409,413,422,423,500,503)})

def public_job(row):
    result=row["result"]
    return {"id":row["id"],"project":row["project"],"kind":row["kind"],
            "state":row["state"],"stage":row["stage"],"done":row["done"],"total":row["total"],
            "progress":row["done"]/row["total"] if row["total"] else None,
            "can_cancel":row["state"] in ("queued","running") and not row["cancel"],
            "can_retry":row["state"] in ("failed","canceled"),"created":row["created"],
            "started":row["started"],"finished":row["finished"],"result":result,
            "error":{**row["error"],"message":"Job failed while processing input"} if row["error"] else None,
            "events":[{"stage":e["stage"],"at":e["at"],"details":{
                k:v for k,v in e["details"].items() if k!="error"}} for e in row["events"]]}

def scoped_job(app,p,j):
    app.open(p)
    row=app.job(j)
    if row["project"]!=p:
        raise missing()
    return row

def blob_url(p,digest):
    return f"/api/v1/projects/{p}/artifacts/{digest}"

def binary(raw,mime,filename=None):
    digest=sha256(raw).hexdigest()
    headers={"ETag":f'"{digest}"'}
    if filename or mime in ("image/svg+xml","application/x-navi-animation","application/zip"):
        safe=re.sub(r"[^a-zA-Z0-9._-]","_",filename or ("asset.svg" if mime=="image/svg+xml" else "artifact.bin"))
        headers["Content-Disposition"]=f'attachment; filename="{safe}"'
    return Response(raw,media_type=mime,headers=headers)

def enqueue(app,p,kind,roles=(),payload=None,candidate=False,idem=None):
    id_=app.enqueue(p,kind,roles,payload,candidate,idem=idem)
    return public_job(app.job(id_))

def with_artifacts(app,p,id_):
    rev=app.get_revision(p,id_)
    rev["artifacts"]={name:{"hash":digest,"url":blob_url(p,digest)} for name,digest in rev.pop("files").items()}
    return rev

@router.get("/capabilities")
def get_capabilities():
    install()
    return {**capabilities(),"animation":metadata()}

@router.get("/projects",response_model=ProjectPage)
def project_list(app:App,offset:Offset=0,limit:Limit=30):
    page=app.page(app.summaries(),offset,limit)
    for item in page["items"]:
        if item["thumbnail"]:
            item["thumbnail_url"]=f"/api/v1/projects/{item['id']}/thumbnail"
    return page

@router.post("/projects",status_code=201,response_model=ProjectView)
def create_project(body:Create,app:App):
    return app.create(body.name,body.concept.model_dump(exclude_none=True))

@router.get("/projects/{p}",response_model=ProjectView)
def get_project(p:Id,app:App):
    return app.open(p)

@router.get("/projects/{p}/summary",response_model=Summary)
def summary(p:Id,app:App):
    data=app.summary(p)
    data["thumbnail_url"]=f"/api/v1/projects/{p}/thumbnail" if data["thumbnail"] else None
    return data

@router.patch("/projects/{p}",response_model=ProjectView)
def update_project(p:Id,body:Update,app:App):
    return app.update(p,body.version,name=body.name,state=body.state,
                      concept=body.concept.model_dump(exclude_none=True) if body.concept else None)

@router.post("/projects/{p}/duplicate",status_code=201)
def duplicate(p:Id,body:Name,app:App):
    return app.duplicate(p,body.name)

@router.delete("/projects/{p}")
def delete_project(p:Id,app:App,version:Annotated[int,Query(ge=1)],confirm:bool=False):
    return app.update(p,version,state="deleted",confirm=confirm)

@router.get("/projects/{p}/thumbnail",response_class=Response,responses={200:{"content":{"image/png":{}}}})
def read_thumbnail(p:Id,app:App):
    digest=app.open(p)["thumbnail"]
    if not digest:
        raise missing()
    return binary(*app.attached_blob(p,digest))

@router.put("/projects/{p}/thumbnail")
def render_thumbnail(p:Id,body:Thumbnail,app:App):
    digest=app.thumbnail(p,body.cover.model_dump(),body.version)
    return {"hash":digest,"url":blob_url(p,digest),"version":app.open(p)["version"]}

@router.get("/projects/{p}/comparison",response_class=Response,responses={200:{"content":{"image/png":{}}}})
def comparison(p:Id,app:App):
    return binary(app.comparison(p),"image/png")

@router.get("/projects/{p}/assets",response_model=AssetPage)
def asset_list(p:Id,app:App,offset:Offset=0,limit:Limit=30):
    page=app.page(app.assets(p),offset,limit)
    return {**page,"items":[asset_record(app,p,row["id"]) for row in page["items"]]}

def asset_record(app,p,asset):
    return {**app.asset_view(p,asset),"preview_url":f"/api/v1/projects/{p}/assets/{asset}/preview",
            "download_url":f"/api/v1/projects/{p}/assets/{asset}/download"}

@router.post("/projects/{p}/assets",status_code=201,response_model=AssetView)
def import_asset(p:Id,app:App,file:Annotated[UploadFile,File()],kind:Annotated[Kind,Form()],
                 key:Annotated[Slot|None,Form()]=None,provenance:Annotated[str,Form(max_length=120)]="api-user"):
    raw=file.file.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise DomainError("payload_too_large","Asset exceeds 4 MiB")
    with TemporaryDirectory(dir=app.store.root) as staging:
        path=Path(staging)/"upload"
        path.write_bytes(raw)
        result=app.import_asset(p,path,kind,key,provenance)
    return asset_record(app,p,result["id"])

@router.get("/projects/{p}/assets/{asset}",response_model=AssetView)
def get_asset(p:Id,asset:Id,app:App):
    return asset_record(app,p,asset)

@router.get("/projects/{p}/assets/{asset}/preview",response_class=Response,responses={200:{"content":{"image/png":{}}}})
def asset_preview(p:Id,asset:Id,app:App):
    return binary(app.asset_preview(p,asset),"image/png")

@router.get("/projects/{p}/assets/{asset}/download",response_class=Response)
def asset_download(p:Id,asset:Id,app:App):
    row=app.asset_view(p,asset)
    return binary(*app.attached_blob(p,row["hash"]),asset+(".svg" if row["mime"]=="image/svg+xml" else ".png"))

@router.delete("/projects/{p}/assets/{asset}")
def delete_asset(p:Id,asset:Id,app:App):
    app.asset_view(p,asset)
    app.delete_asset(p,asset)
    return {"deleted":asset}

@router.put("/projects/{p}/asset-references/{key}")
def replace_reference(p:Id,key:Slot,body:Reference,app:App):
    return app.replace_reference(p,key,body.asset_id,body.version)

@router.post("/projects/{p}/plan")
def plan(p:Id,body:Selection,app:App):
    return app.plan(p,body.roles)

@router.get("/projects/{p}/roles",response_model=list[RoleView])
def roles(p:Id,app:App):
    from engine.contracts import ROLES
    return [role_view(p,role,app) for role in ROLES]

@router.get("/projects/{p}/roles/{role}",response_model=RoleView)
def role_view(p:Id,role:Role,app:App):
    data=app.role_view(p,role)
    data["artifacts"]={name:blob_url(p,digest) for name,digest in data.pop("files").items()}
    data["variants"]=["default","slender","broad"]
    return data

@router.post("/projects/{p}/generate",status_code=202,response_model=Job)
def generate(p:Id,body:Generate,app:App,idem:Idem=None):
    return enqueue(app,p,"generate",body.roles,{"override":body.override},body.candidate,idem)

@router.post("/projects/{p}/roles/{role}/animation",status_code=202,response_model=Job)
def animate(p:Id,role:Role,body:Animate,app:App,idem:Idem=None):
    return enqueue(app,p,"animate",(role,),{"spec":body.spec},body.candidate,idem)

@router.put("/projects/{p}/roles/{role}/lock")
def lock(p:Id,role:Role,body:Lock,app:App):
    app.lock(p,role,body.locked,body.version)
    return {"locked":body.locked,"version":app.open(p)["version"]}

@router.get("/projects/{p}/roles/{role}/revisions")
def revisions(p:Id,role:Role,app:App,offset:Offset=0,limit:Limit=30,kind:str|None=None):
    return app.page([with_artifacts(app,p,row["id"]) for row in app.revisions(p,role)
                     if kind is None or row["kind"]==kind],offset,limit)

@router.get("/projects/{p}/revisions/{revision}")
def revision_details(p:Id,revision:Id,app:App):
    return with_artifacts(app,p,revision)

@router.get("/projects/{p}/revisions/{revision}/compare/{other}")
def compare(p:Id,revision:Id,other:Id,app:App):
    data=app.compare(p,revision,other)
    return {"first":with_artifacts(app,p,revision),"second":with_artifacts(app,p,other),
            "changed_files":data["changed_files"]}

@router.post("/projects/{p}/revisions/{revision}/select")
def select(p:Id,revision:Id,body:Versioned,app:App):
    app.select(p,revision,body.version)
    return app.open(p)

@router.get("/projects/{p}/revisions/{revision}/scene")
def scene(p:Id,revision:Id,app:App):
    from .store import load
    rev=app.get_revision(p,revision)
    if "scene" not in rev["data"]:
        raise missing()
    return load(app.store.read(rev["files"][rev["data"]["scene"]]))

@router.get("/projects/{p}/revisions/{revision}/approval")
def approval(p:Id,revision:Id,app:App):
    return {"approval":app.approval_for(p,revision)}

@router.put("/projects/{p}/revisions/{revision}/approval")
def set_approval(p:Id,revision:Id,body:Approval,app:App):
    app.approve(p,revision,body.actor,body.approved)
    return approval(p,revision,app)

@router.get("/projects/{p}/drafts",response_model=list[DraftView])
def drafts(p:Id,app:App):
    return app.drafts(p)

@router.post("/projects/{p}/drafts",status_code=201,response_model=DraftView)
def new_draft(p:Id,body:Draft,app:App):
    return app.get_draft(p,app.create_draft(p,body.role,body.kind,body.data))

@router.get("/projects/{p}/drafts/{draft}",response_model=DraftView)
def draft_detail(p:Id,draft:Id,app:App):
    return app.get_draft(p,draft)

@router.put("/projects/{p}/drafts/{draft}",response_model=DraftView)
def save_draft(p:Id,draft:Id,body:Save,app:App):
    app.save_draft(p,draft,body.version,body.data)
    return app.get_draft(p,draft)

@router.delete("/projects/{p}/drafts/{draft}")
def discard_draft(p:Id,draft:Id,app:App,version:Annotated[int,Query(ge=1)]):
    app.save_draft(p,draft,version,discard=True)
    return {"discarded":draft}

@router.post("/projects/{p}/drafts/{draft}/preview",response_model=Job,status_code=202)
def preview_draft(p:Id,draft:Id,body:Versioned,app:App,idem:Idem=None):
    return public_job(app.job(app.preview_job(p,draft,body.version,False,idem)))

@router.post("/projects/{p}/drafts/{draft}/commit",response_model=Job,status_code=202)
def commit_draft(p:Id,draft:Id,body:Versioned,app:App,idem:Idem=None):
    return public_job(app.job(app.preview_job(p,draft,body.version,True,idem)))


@router.get("/projects/{p}/jobs",response_model=JobPage)
def list_jobs(p:Id,app:App,offset:Offset=0,limit:Limit=30):
    page=app.page(app.list_job_ids(p),offset,limit)
    return {**page,"items":[public_job(app.job(id_)) for id_ in page["items"]]}

@router.get("/projects/{p}/jobs/{job}",response_model=Job)
def get_job(p:Id,job:Id,app:App):
    return public_job(scoped_job(app,p,job))

@router.post("/projects/{p}/jobs/{job}/cancel",response_model=Job)
def cancel_job(p:Id,job:Id,app:App):
    scoped_job(app,p,job)
    app.cancel(job)
    return get_job(p,job,app)

@router.post("/projects/{p}/jobs/{job}/retry",response_model=Job,status_code=202)
def retry_job(p:Id,job:Id,app:App):
    scoped_job(app,p,job)
    return public_job(app.job(app.retry(job)))

@router.get("/projects/{p}/revisions/{revision}/playback",response_model=Playback)
def playback(p:Id,revision:Id,app:App):
    rev=app.get_revision(p,revision)
    _,_,data=app.animation_data(p,revision)
    for frame in data["physical_frames"]:
        frame["url"]=f"/api/v1/projects/{p}/revisions/{revision}/frames/{frame['index']}"
    for key,file in (("frame_set_url","frame-set.json"),("sheet_url","frame-sheet.png"),("spec_url","animation-spec.json")):
        data[key]=blob_url(p,rev["files"][file])
    data["preview_url"]=blob_url(p,rev["files"][rev["data"]["preview"]])
    return data

@router.get("/projects/{p}/revisions/{revision}/frames/{index}",response_class=Response,
            responses={200:{"content":{"image/png":{}}}})
def frame(p:Id,revision:Id,index:Annotated[int,PathParam(ge=0,le=59)],app:App):
    frames,_,_=app.animation_data(p,revision)
    if index>=len(frames):
        raise missing()
    return binary(png_bytes(frames[index][0]),"image/png")

@router.post("/projects/{p}/qc",status_code=202,response_model=Job)
def run_qc(p:Id,body:Selection,app:App,idem:Idem=None):
    return enqueue(app,p,"qc",body.roles,idem=idem)

@router.get("/projects/{p}/qc")
def qc_list(p:Id,app:App,offset:Offset=0,limit:Limit=30):
    page=app.page(app.report_ids(p),offset,limit)
    return {**page,"items":[qc_report(p,id_,app) for id_ in page["items"]]}

@router.get("/projects/{p}/qc/{report}",response_model=ReportView)
def qc_report(p:Id,report:Id,app:App):
    data=app.report_view(p,report)
    for issue in data["issues"]:
        issue["evidence_url"]=blob_url(p,issue["hash"]) if issue["hash"] else None
    return data

@router.post("/projects/{p}/qc/{report}/issues/{issue}/ack")
def acknowledge(p:Id,report:Id,issue:Id,body:Warning,app:App):
    app.acknowledge(p,report,issue,body.reason)
    return qc_report(p,report,app)

@router.post("/projects/{p}/exports/preflight")
def preflight(p:Id,body:Export,app:App):
    return app.preflight(p,body.scope,body.roles,body.report,body.cover.model_dump())

@router.post("/projects/{p}/exports",status_code=202,response_model=Job)
def export(p:Id,body:Export,app:App,idem:Idem=None):
    return enqueue(app,p,"export",body.roles,body.model_dump(exclude={"roles"}),idem=idem)

@router.get("/projects/{p}/exports")
def list_exports(p:Id,app:App,offset:Offset=0,limit:Limit=30):
    page=app.page(app.exports(p),offset,limit)
    return {**page,"items":[export_record(p,row) for row in page["items"]]}

def export_record(p,row):
    return {key:row[key] for key in ("id","name","created","hash")} | {
        "scope":row["snapshot"]["scope"],"download_url":f"/api/v1/projects/{p}/exports/{row['id']}/download"}

@router.get("/projects/{p}/exports/{export_id}",response_model=ExportView)
def export_detail(p:Id,export_id:Id,app:App):
    row=app.export_view(p,export_id)
    raw,mime=app.attached_blob(p,row["hash"])
    return {**export_record(p,row),"verification":"passed","manifest":verify_zip(raw)}

@router.get("/projects/{p}/exports/{export_id}/download",response_class=Response,
            responses={200:{"content":{"application/zip":{}}}})
def download_export(p:Id,export_id:Id,app:App):
    row=app.export_view(p,export_id)
    return binary(*app.attached_blob(p,row["hash"]),row["name"])

@router.get("/projects/{p}/artifacts/{digest}",response_class=Response,responses={200:{"content":{
    "image/png":{},"application/json":{},"application/x-navi-animation":{},"application/zip":{}}}})
def artifact(p:Id,digest:Annotated[str,PathParam(pattern=r"^[a-f0-9]{64}$")],app:App):
    return binary(*app.attached_blob(p,digest))

@router.get("/workspace/integrity")
def integrity(app:App):
    return app.store.integrity()

@router.post("/workspace/backups",status_code=201)
def create_backup(app:App):
    id_=app.api_backup()
    return {"id":id_,"download_url":f"/api/v1/workspace/backups/{id_}"}

@router.post("/workspace/backups/import",status_code=201)
def import_backup(app:App,file:Annotated[UploadFile,File()]):
    return {"id":app.api_backup(file.file.read())}

@router.get("/workspace/backups/{id_}",response_class=Response,
            responses={200:{"content":{"application/zip":{}}}})
def get_backup(id_:Id,app:App):
    return FileResponse(app.backup_contents(id_),media_type="application/zip",filename=f"workspace-{id_}.zip")

@router.get("/workspace/backups/{id_}/validation")
def check_backup(id_:Id,app:App):
    result=verify_backup(app.backup_contents(id_))
    return {"valid":True,"format":result["format"],"files":len(result["sha256"])}

@router.post("/workspace/backups/{id_}/restore",status_code=201)
def restore_backup(id_:Id,body:Confirm,app:App):
    return {"slot":app.restore_slot(id_,body.confirm),"restart_required":True}

@router.get("/workspace/recovery")
def recovery(request:Request):
    return {"interrupted_jobs":request.app.state.runtime.recovered}

NOT_FOUND={"project_unavailable","unknown_job","unknown_revision","unknown_role","unknown_report",
           "unknown_export","unknown_draft","not_found"}
CONFLICT={"revision_conflict","idempotency_conflict","stale_qc","blocking_qc","missing_role",
          "missing_animation","approval_required","unacknowledged_warning","asset_in_use","stale_animation",
          "missing_blob","corrupt_blob","restore_exists","job_not_active","job_not_retryable","worker_busy"}

def create_app(workspace,token,origins=(),web_dir=None):
    web_root=Path(web_dir).resolve() if web_dir else None
    @asynccontextmanager
    async def startup(app):
        with exclusive_workspace(workspace):
            runtime=Runtime(workspace)
            app.state.runtime=runtime
            try:
                yield
            finally:
                runtime.close()
    app=FastAPI(title="Cursor Pack Generator Local API",version="1.0.0",
                lifespan=startup,openapi_url="/api/v1/openapi.json",docs_url=None,redoc_url=None)
    app.add_middleware(Admission,token=token,origins=origins,web_enabled=bool(web_root))
    app.include_router(router)

    @app.get("/health")
    def health():
        return {"status":"live","runtime":"1.0.0","api_version":"v1","engine_version":"phase4"}

    @app.get("/ready",dependencies=[Depends(HTTPBearer(auto_error=False))])
    def ready(request:Request):
        with request.app.state.runtime.workspace.store.connection() as c:
            version=c.execute("PRAGMA user_version").fetchone()[0]
        return {"ready":request.app.state.runtime.worker.is_alive(),"schema_version":version}

    if web_root and web_root.is_dir():
        @app.post("/local-auth/bootstrap",include_in_schema=False)
        def local_auth_bootstrap():
            return {"token":token,"api_version":"v1"}

        @app.get("/",include_in_schema=False)
        @app.get("/{full_path:path}",include_in_schema=False)
        def serve_spa(full_path:str=""):
            if full_path.startswith("api/") or full_path=="api":
                raise missing("not_found","Endpoint not found")
            candidate=(web_root/full_path).resolve() if full_path else (web_root/"index.html")
            if full_path and candidate.is_relative_to(web_root) and candidate.is_file():
                return FileResponse(candidate)
            index_file=web_root/"index.html"
            if index_file.is_file():
                return FileResponse(index_file,media_type="text/html")
            raise missing("not_found","Frontend build not found")

    @app.exception_handler(DomainError)
    async def domain(request,error):
        status=404 if error.code in NOT_FOUND else 409 if error.code in CONFLICT else (
            423 if error.code=="role_locked" else 413 if error.code=="payload_too_large" else 422)
        details={k:v for k,v in error.details.items() if k not in ("path","file")}
        message="Asset validation failed" if error.code=="invalid_asset" else str(error)
        return problem(error.code,message,request.state.request_id,details,error.retryable,status)

    @app.exception_handler(RequestValidationError)
    async def validation(request,error):
        fields=[{"field":".".join(map(str,e["loc"])),"type":e["type"]} for e in error.errors()]
        return problem("invalid_request","Request did not match the API schema",request.state.request_id,{"fields":fields},status=422)

    @app.exception_handler(HTTPException)
    async def http_error(request,error):
        return problem("not_found" if error.status_code==404 else "invalid_request",
                       "Endpoint not found" if error.status_code==404 else "Invalid HTTP request",
                       request.state.request_id,status=error.status_code)

    @app.exception_handler(BadZipFile)
    @app.exception_handler(ValueError)
    @app.exception_handler(KeyError)
    @app.exception_handler(TypeError)
    async def invalid(request,error):
        LOG.warning("Invalid payload %s: %s",request.state.request_id,error)
        return problem("invalid_input","Asset, configuration or archive data is invalid",
                       request.state.request_id,status=422)

    @app.exception_handler(OSError)
    @app.exception_handler(sqlite3.Error)
    async def storage(request,error):
        LOG.error("Storage error %s",request.state.request_id,exc_info=error)
        return problem("storage_failure","Workspace could not complete the operation",
                       request.state.request_id,retryable=True,status=503)

    @app.exception_handler(Exception)
    async def internal(request,error):
        LOG.error("Unhandled request %s",request.state.request_id,exc_info=error)
        return problem("internal_error","Unexpected backend error",request.state.request_id,status=500)

    return app


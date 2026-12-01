"""Real TCP loopback acceptance; no TestClient or mocked engine."""
import argparse
from contextlib import contextmanager
from io import BytesIO
import json
from hashlib import sha256
from pathlib import Path
import secrets
import socket
from threading import Thread
from time import monotonic,sleep
from zipfile import ZipFile

import httpx
from PIL import Image,PngImagePlugin
import uvicorn
from engine.contracts import ROLES
from poc.pipeline import read_json,write_json

from .api import create_app
from .export import verify_zip

ROOT=Path(__file__).resolve().parents[1]
ORIGIN="http://127.0.0.1:5173"

@contextmanager
def server(workspace,token):
    sock=socket.socket()
    sock.bind(("127.0.0.1",0))
    sock.listen()
    addr=f"http://127.0.0.1:{sock.getsockname()[1]}"
    app=create_app(workspace,token,[ORIGIN])
    service=uvicorn.Server(uvicorn.Config(app,log_level="warning",proxy_headers=False))
    thread=Thread(target=service.run,kwargs={"sockets":[sock]})
    thread.start()
    try:
        until=monotonic()+20
        while not service.started:
            if not thread.is_alive() or monotonic()>until:
                raise RuntimeError("HTTP listener did not start")
            sleep(.05)
        with httpx.Client(base_url=addr,timeout=30,trust_env=False,
                          headers={"Authorization":f"Bearer {token}","Origin":ORIGIN}) as client:
            yield client
    finally:
        service.should_exit=True
        thread.join(45)
        sock.close()
        assert not thread.is_alive()

class Client:
    def __init__(self,http):
        self.http=http

    def request(self,method,path,status=200,code=None,**kwargs):
        response=self.http.request(method,path,**kwargs)
        assert response.status_code==status,(method,path,response.status_code,response.text[:800])
        if code:
            body=response.json()
            assert body["code"]==code,(body,code)
            assert body["request_id"]==response.headers["x-request-id"]
        return response

    def get(self,path):
        return self.request("GET",path).json()

    def post(self,path,data,status=200,**kw):
        return self.request("POST",path,status,json=data,**kw).json()

    def wait(self,project,job,state="succeeded"):
        end=monotonic()+45
        while monotonic()<end:
            data=self.get(f"{project}/jobs/{job['id']}")
            if data["state"] not in ("queued","running"):
                assert data["state"]==state,data
                return data
            sleep(.10)
        raise AssertionError("job did not finish")

    def asset(self,project,file,kind,key):
        return self.request("POST",project+"/assets",201,files={"file":(file.name,file.read_bytes())},
                            data={"kind":kind,"key":key}).json()

def run(out):
    out.mkdir(parents=True,exist_ok=False)
    workspace=out/"workspace"
    token=secrets.token_urlsafe(32)
    example={}
    with server(workspace,token) as http:
        c=Client(http)
        assert c.get("/health")["status"]=="live" and c.get("/ready")["ready"]
        c.request("GET","/api/v1/projects",401,"invalid_session",headers={"Authorization":""})
        c.request("GET","/api/v1/projects",401,"invalid_session",headers={"Authorization":"Bearer bad"})
        c.request("GET","/api/v1/projects",403,"untrusted_origin",headers={"Origin":"https://outside.invalid"})
        c.request("GET","/api/v1/projects",403,"untrusted_host",headers={"Host":"outside.invalid"})
        assert c.request("OPTIONS","/api/v1/projects",204,
                         headers={"Access-Control-Request-Method":"POST","Authorization":""}).headers["access-control-allow-origin"]==ORIGIN
        c.request("POST","/api/v1/projects",422,"invalid_request",content=b"{",headers={"Content-Type":"application/json"})
        c.post("/api/v1/projects",{},422,code="invalid_request")
        c.request("GET","/api/v1/projects/bad-id",422,"invalid_request")
        concept=read_json(ROOT/"engine/samples/crystal.json")
        root="/api/v1/projects"
        project=c.post(root,{"name":"Crystal HTTP fixture","concept":concept},201)
        p=f"{root}/{project['id']}"
        assert c.get(p+"/summary")["complete_roles"]==0
        ref=c.asset(p,ROOT/"poc/samples/assets/soot-face.png","reference","reference")
        motif=c.asset(p,ROOT/"poc/samples/assets/star.png","decorative","motif")
        assert ref["info"]["alpha_bounds"] and motif["hash"]
        for name,raw in (("x.svg",b"<svg><script/></svg>"),("x.png",b"bad image")):
            c.request("POST",p+"/assets",422,"invalid_asset",files={"file":(name,raw)},data={"kind":"decorative"})
        c.request("POST",p+"/assets",413,"payload_too_large",files={"file":("large.png",b"x"*(5*1024*1024+128))},data={"kind":"decorative"})
        c.post(p+"/exports/preflight",{"scope":"full"},409,code="missing_role")
        plan=c.post(p+"/plan",{})
        assert len(plan["role_plans"])==17
        gen=c.post(p+"/generate",{},202,headers={"Idempotency-Key":"primary-generate"})
        same=c.post(p+"/generate",{},202,headers={"Idempotency-Key":"primary-generate"})
        assert same["id"]==gen["id"]
        c.post(p+"/generate",{"roles":["pointer"]},409,headers={"Idempotency-Key":"primary-generate"},code="idempotency_conflict")
        result=c.wait(p,gen)
        assert result["done"]==17 and len(result["result"]["revisions"])==17
        pointer=c.get(p+"/roles/pointer")
        assert pointer["current_revision"]
        artifact,pointer_url=next((key,value) for key,value in pointer["artifacts"].items() if key.endswith("-pointer-48.png"))
        Image.open(BytesIO(c.request("GET",pointer_url).content)).verify()
        rev=c.get(p+"/revisions/"+pointer["current_revision"])
        edited=c.get(p+"/revisions/"+pointer["current_revision"]+"/scene")
        edited["anchor"][0]+=.5
        draft=c.post(p+"/drafts",{"role":"pointer","kind":"role","data":{"scene":edited}},201)
        d=p+"/drafts/"+draft["id"]
        draft=c.request("PUT",d,json={"version":1,"data":{"scene":edited}}).json()
        c.request("PUT",d,409,"revision_conflict",json={"version":1,"data":{}})
        c.post(d+"/preview",{"version":1},409,code="revision_conflict")
        preview=c.wait(p,c.post(d+"/preview",{"version":draft["version"]},202))
        assert preview["result"]["candidate"]
        commit_headers={"Idempotency-Key":"commit-pointer-draft"}
        commit=c.post(d+"/commit",{"version":draft["version"]},202,headers=commit_headers)
        committed=c.wait(p,commit)["result"]["revisions"]["pointer"]
        assert c.post(d+"/commit",{"version":draft["version"]},202,headers=commit_headers)["id"]==commit["id"]
        c.request("PUT",p+"/revisions/"+committed+"/approval",json={"actor":"http-test-fixture","approved":True})
        c.request("PUT",p+"/roles/pointer/lock",json={"version":c.get(p)["version"],"locked":True})
        c.post(p+"/generate",{"roles":["pointer"]},423,code="role_locked")
        c.wait(p,c.post(p+"/generate",{"roles":["pointer","text"]},202))
        assert c.get(p+"/roles/pointer")["current_revision"]==committed
        assert c.wait(p,c.post(p+"/generate",{"roles":["pointer"],"candidate":True},202))["result"]["candidate"]
        anomalies=[]
        old=c.wait(p,c.post(p+"/qc",{},202))["result"]
        for role in ("busy","working","link"):
            spec=read_json(ROOT/f"animation/samples/crystal-{role}.json")
            if role=="working":
                spec["tracks"]["facet"]=[{"behavior":"orbit","parameters":{"radius_x":3,"radius_y":2},"speed":.5}]
            r=c.wait(p,c.post(f"{p}/roles/{role}/animation",{"spec":spec},202))["result"]["revisions"][role]
            anomalies.append(r)
            playback=c.get(f"{p}/revisions/{r}/playback")
            assert len(playback["steps"])==12 and playback["duration_jiffies"]==72
            first=playback["physical_frames"][playback["steps"][0]["frame"]]["url"]
            frame=c.request("GET",first).content
            preview=c.request("GET",playback["preview_url"]).content
            assert Image.open(BytesIO(frame)).tobytes()==Image.open(BytesIO(preview)).tobytes()
            example["playback"]=playback
        assert c.get(p+"/qc/"+old["id"])["stale"]
        c.post(p+"/exports/preflight",{"scope":"full","report":old["id"]},409,code="stale_qc")
        report=c.wait(p,c.post(p+"/qc",{},202))["result"]
        warnings=[i for i in report["issues"] if i["severity"]=="warning"]
        assert warnings and not [i for i in report["issues"] if i["severity"]=="blocking"]
        c.post(p+"/qc/"+report["id"]+"/issues/"+warnings[0]["id"]+"/ack",{"reason":""},422,code="invalid_request")
        request={"scope":"full","report":report["id"],"cover":{"title":"Crystal","span":310}}
        c.post(p+"/exports/preflight",request,409,code="unacknowledged_warning")
        for issue in warnings:
            c.post(p+"/qc/"+report["id"]+"/issues/"+issue["id"]+"/ack",{"reason":"HTTP fixture warning decision"})
        c.post(p+"/exports/preflight",request,409,code="approval_required")
        for r in [slot["current"] for slot in c.get(p)["roles"].values()]+anomalies:
            c.request("PUT",p+"/revisions/"+r+"/approval",json={"actor":"http-test-fixture","approved":True})
        t=c.request("PUT",p+"/thumbnail",json={"version":c.get(p)["version"],"cover":{"title":"Crystal"}}).json()
        assert Image.open(BytesIO(c.request("GET",t["url"]).content)).size==(512,512)
        assert c.post(p+"/exports/preflight",request)["ready"]
        export=c.wait(p,c.post(p+"/exports",request,202))["result"]
        record=c.get(p+"/exports/"+export["id"])
        zip_bytes=c.request("GET",record["download_url"]).content
        assert len(verify_zip(zip_bytes)["roles"])==17
        (out/export["name"]).write_bytes(zip_bytes)
        example["export"]=record
        example["job"]=result
        arcade=read_json(ROOT/"engine/samples/arcade-signal.json")
        arcade.pop("assets")
        second=c.post(root,{"name":"Arcade HTTP test","concept":arcade},201)
        p2=root+"/"+second["id"]
        svg=c.asset(p2,ROOT/"engine/samples/assets/chip.svg","decorative","chip")
        assert c.request("GET",svg["preview_url"]).headers["content-type"]=="image/png"
        c.request("GET",p2+"/assets/"+"f"*32,404,"not_found")
        c.request("GET",pointer_url.replace(p,p2,1),404,"not_found")
        c.request("GET",p2+"/jobs/"+result["id"],404,"not_found")
        c.request("GET",p+"/artifacts/%2e%2e%2fworkspace.sqlite",404,"not_found")
        # Start a real multi-role render so subsequent jobs can be queued deterministically.
        blocker=c.post(p2+"/generate",{},202)
        queued=c.post(p2+"/generate",{"roles":["pointer"]},202)
        stale=c.post(p2+"/generate",{"roles":["link"]},202)
        c.post(p2+"/jobs/"+queued["id"]+"/cancel",{})
        c.request("PATCH",p2,json={"version":c.get(p2)["version"],"name":"Arcade changed"})
        c.wait(p2,blocker)
        assert c.wait(p2,queued,"canceled")["state"]=="canceled"
        assert c.wait(p2,stale)["result"]["stale"]
        c.wait(p2,c.post(p2+"/generate",{"roles":["pointer","link","working"]},202))
        variant=read_json(ROOT/"animation/samples/arcade-signal-working.json")
        variant["tracks"]["pixel0"]=[{"preset":"pixel-hop","overrides":{"bounce":{"height":2}}}]
        c.wait(p2,c.post(p2+"/roles/working/animation",{"spec":variant},202))
        # Exercise non-default decoded playback via HTTP without replacing the approved Full Pack input.
        seq=read_json(ROOT/"animation/samples/crystal-working.json")
        seq["duration_jiffies"]=39
        seq["sampling"]={"frames":8,"sequence":[2,0,1,3,4,5,6,7,2],"rates":[3,4,5,4,5,3,4,5,6]}
        alt=c.wait(p,c.post(p+"/roles/working/animation",{"spec":seq,"candidate":True},202))
        revision=alt["result"]["revisions"]["working"]
        nonuniform=c.get(p+"/revisions/"+revision+"/playback")
        assert len(nonuniform["physical_frames"])==8 and len(nonuniform["steps"])==9
        assert nonuniform["steps"][0]["frame"]==2 and nonuniform["duration_jiffies"]==39
        first=nonuniform["physical_frames"][2]["url"]
        assert Image.open(BytesIO(c.request("GET",first).content)).tobytes()==Image.open(
            BytesIO(c.request("GET",nonuniform["preview_url"]).content)).tobytes()
        example["sequenced_playback"]=nonuniform

        # Faults are injected only into the isolated test workspace; observe via real HTTP.
        digest=pointer_url.rsplit("/",1)[1]
        blob=workspace/"objects"/digest[:2]/digest
        held=blob.with_suffix(".fixture-held")
        blob.rename(held)
        try:
            c.request("GET",pointer_url,409,"missing_blob")
            assert c.get("/api/v1/workspace/integrity")["issues"]
        finally:
            held.rename(blob)
        for i in range(256):
            stream=BytesIO()
            info=PngImagePlugin.PngInfo()
            info.add_text("http-fixture",str(i))
            Image.new("RGBA",(4,4),(70,30,0,128)).save(stream,format="PNG",pnginfo=info)
            raw=stream.getvalue()
            blocked=workspace/"objects"/sha256(raw).hexdigest()[:2]
            if not blocked.exists():
                break
        assert not blocked.exists()
        blocked.write_bytes(b"obstruct mkdir for real filesystem error")
        try:
            response=c.request("POST",p+"/assets",503,"storage_failure",
                               files={"file":("probe.png",raw)},data={"kind":"reference"})
            assert str(workspace) not in response.text
        finally:
            blocked.unlink()
        before=c.get(p)
        retained=c.post(p+"/drafts",{"role":"text","kind":"role","data":{"override":{"variant":"slender"}}},201)
        backup=c.request("POST","/api/v1/workspace/backups",201).json()
        assert c.get("/api/v1/workspace/backups/"+backup["id"]+"/validation")["valid"]
        backup_data=c.request("GET",backup["download_url"]).content
        (out/"http-sample-backup.zip").write_bytes(backup_data)
        unsafe=BytesIO()
        with ZipFile(unsafe,"w") as z:
            z.writestr("../outside",b"x")
        c.request("POST","/api/v1/workspace/backups/import",422,"unsafe_path",
                  files={"file":("unsafe.zip",unsafe.getvalue())})
        c.post("/api/v1/workspace/backups/"+backup["id"]+"/restore",{"confirm":False},422,code="restore_confirmation")
        slot=c.post("/api/v1/workspace/backups/"+backup["id"]+"/restore",{"confirm":True},201)["slot"]
        write_json(out/"openapi.json",c.get("/api/v1/openapi.json"))
    with server(workspace,token) as http:
        c=Client(http)
        assert c.get(p)==before and c.get(p+"/drafts/"+retained["id"])["version"]==1
    with server(workspace/"restored"/slot,token) as http:
        c=Client(http)
        assert c.get(p)==before and not c.get("/api/v1/workspace/integrity")["issues"]
        revived=c.request("PUT",p+"/drafts/"+retained["id"],json={"version":1,"data":{"override":{"variant":"broad"}}}).json()
        assert revived["version"]==2
    write_json(out/"examples.json",example)
    write_json(out/"http-verification.json",{"real_transport":"TCP loopback + uvicorn","full_pack":export["name"],
               "roles":17,"animations":3,"draft_preview_commit":True,"lock_candidate":True,"local_auth_origin_host":True,
               "artifact_and_job_cross_project_denied":True,"upload_and_archive_validation":True,
               "duplicate_job_deduplicated":True,"queued_cancellation_and_stale_result":True,"warning_and_approval_gates":True,
               "restart_and_restore_then_edit":True,"second_family_and_svg":True,"http_nonuniform_playback":True,
               "actual_missing_blob_and_write_failure":True,"project_id":project["id"],
               "visual_approval":"http-test-fixture only"})

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--out",type=Path,required=True)
    run(cli.parse_args().out)


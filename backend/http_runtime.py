"""Loopback lifecycle and bounded request admission."""
from contextlib import contextmanager
from hmac import compare_digest
import logging
from pathlib import Path
from threading import Event, Thread
from uuid import uuid4

from starlette.responses import JSONResponse

from .resources import Workspace
from .store import DomainError

LOG=logging.getLogger("cursor_backend")
BODY_LIMIT=256*1024*1024
NORMAL_LIMIT=5*1024*1024

def problem(code,message,request_id,details=None,retryable=False,status=400):
    return JSONResponse({"code":code,"message":message,"details":details or {},
                         "retryable":retryable,"request_id":request_id},status)

class Admission:
    def __init__(self,app,token,origins,web_enabled=False):
        if len(token)<24:
            raise ValueError("Use a random session token with at least 24 characters")
        self.app,self.raw_token,self.token,self.origins,self.web_enabled=app,token,f"Bearer {token}".encode(),set(origins),web_enabled

    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            await self.app(scope,receive,send)
            return
        request_id=uuid4().hex
        scope.setdefault("state",{})["request_id"]=request_id
        headers=dict(scope["headers"])
        origin=headers.get(b"origin",b"").decode("latin-1")
        host=headers.get(b"host",b"").decode("latin-1")
        base=host.split(":",1)[0]
        # Restrict Host as well as bind; prevent browser-origin DNS rebinding.
        trusted=base in {"127.0.0.1","localhost"} or host=="[::1]" or host.startswith("[::1]:")
        cors=[]
        if origin in self.origins:
            cors=[(b"access-control-allow-origin",origin.encode("latin-1")),
                  (b"vary",b"Origin"),
                  (b"access-control-expose-headers",b"ETag,Content-Disposition,X-Request-ID")]
        async def respond(message):
            if message["type"]=="http.response.start":
                message["headers"]=list(message.get("headers",[]))+cors+[
                    (b"x-request-id",request_id.encode()),(b"x-content-type-options",b"nosniff"),
                    (b"cache-control",b"no-store")]
            await send(message)
        async def reject(status,code,reason):
            await problem(code,reason,request_id,status=status)(scope,receive,respond)
        if not trusted:
            return await reject(403,"untrusted_host","Loopback Host required")
        if origin and origin not in self.origins:
            return await reject(403,"untrusted_origin","Origin is not on the local allowlist")
        if scope["method"]=="OPTIONS" and origin and b"access-control-request-method" in headers:
            cors.extend([(b"access-control-allow-methods",b"GET,POST,PUT,PATCH,DELETE,OPTIONS"),
                         (b"access-control-allow-headers",b"Authorization,Content-Type,If-Match,Idempotency-Key"),
                         (b"access-control-max-age",b"300")])
            await respond({"type":"http.response.start","status":204,"headers":[]})
            await respond({"type":"http.response.body","body":b""})
            return
        path=scope["path"]
        is_public_web=self.web_enabled and scope["method"] in {"GET","HEAD"} and not path.startswith("/api/") and path!="/ready"
        is_bootstrap=self.web_enabled and scope["method"]=="POST" and path=="/local-auth/bootstrap"
        if is_bootstrap:
            sec_site=headers.get(b"sec-fetch-site",b"").decode("latin-1")
            if sec_site=="cross-site" or (sec_site and sec_site!="same-origin") or (not sec_site and origin not in self.origins):
                return await reject(403,"untrusted_origin","Same-origin browser context required for bootstrap")
        elif path!="/health" and not is_public_web and not compare_digest(headers.get(b"authorization",b""),self.token):
            return await reject(401,"invalid_session","Valid local bearer token required")
        if scope["method"] in {"POST","PUT","PATCH","DELETE"}:
            limit=BODY_LIMIT if scope["path"]=="/api/v1/workspace/backups/import" else NORMAL_LIMIT
            try:
                declared=int(headers.get(b"content-length",b"0"))
            except ValueError:
                return await reject(400,"invalid_request","Invalid Content-Length")
            if declared<0 or declared>limit:
                return await reject(413,"payload_too_large","Request body exceeds local limit")
            messages=[]
            length=0
            while True:
                message=await receive()
                if message["type"]=="http.disconnect":
                    return
                length+=len(message.get("body",b""))
                if length>limit:
                    return await reject(413,"payload_too_large","Request body exceeds local limit")
                messages.append(message)
                if not message.get("more_body"):
                    break
            iterator=iter(messages)
            original=receive
            async def receive():
                message=next(iterator,None)
                return message if message is not None else await original()
        await self.app(scope,receive,respond)

@contextmanager
def exclusive_workspace(root):
    root=Path(root).resolve()
    root.mkdir(parents=True,exist_ok=True)
    with (root/".api-worker.lock").open("a+b") as handle:
        if handle.tell()==0:
            handle.write(b"1")
            handle.flush()
        handle.seek(0)
        if __import__("os").name=="nt":
            import msvcrt
            acquire=lambda:msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            release=lambda:msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            acquire=lambda:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
            release=lambda:fcntl.flock(handle,fcntl.LOCK_UN)
        try:
            acquire()
        except OSError as error:
            raise RuntimeError("Workspace already has an HTTP worker") from error
        try:
            yield
        finally:
            handle.seek(0)
            release()

class Runtime:
    def __init__(self,root):
        self.workspace=Workspace(root)
        self.recovered=self.workspace.recover(confirm_stopped=True)["interrupted"]
        self.stopped=Event()
        self.worker=Thread(target=self.work,name="cursor-local-worker")
        self.worker.start()

    def work(self):
        while not self.stopped.is_set():
            try:
                with self.workspace.store.connection() as c:
                    job=c.execute("SELECT id FROM jobs WHERE state='queued' ORDER BY rowid LIMIT 1").fetchone()
                if job:
                    self.workspace.run(job[0])
            except DomainError as error:
                if error.code not in ("job_not_queued","worker_busy"):
                    LOG.exception("Worker domain failure")
            except Exception:
                LOG.exception("Worker infrastructure failure")
            self.stopped.wait(.12)

    def close(self):
        self.stopped.set()
        self.worker.join()


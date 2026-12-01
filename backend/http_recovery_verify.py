"""Crash a real export worker after ZIP verification and inspect recovery over TCP."""
import argparse
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory

from poc.pipeline import write_json
from .backup import restore
from .http_verify import Client,ROOT,server
from .jobs import Application

def run(backup,out):
    with TemporaryDirectory(dir=out.parent) as temporary:
        workspace=Path(temporary)/"crash-fixture"
        app=Application(restore(backup,workspace))
        project=next(row["id"] for row in app.list() if row["name"]=="Crystal HTTP fixture")
        report=app.run_qc(project)
        for issue in report["issues"]:
            if issue["severity"]=="warning":
                app.acknowledge(project,report["id"],issue["id"],"Crash fixture captured warning")
        job=app.enqueue(project,"export",payload={"scope":"full","report":report["id"]})
        before=[row["id"] for row in app.exports(project)]
        proc=subprocess.run([sys.executable,"-B","-c",
            "from backend.jobs import Application; import os,sys; "
            "Application(sys.argv[1]).run(sys.argv[2],before_publish=lambda _:os._exit(73))",
            str(workspace),job],cwd=ROOT,check=False)
        assert proc.returncode==73
        assert app.job(job)["stage"]=="verified_zip"
        with server(workspace,secrets.token_urlsafe(32)) as http:
            c=Client(http)
            assert job in c.get("/api/v1/workspace/recovery")["interrupted_jobs"]
            route=f"/api/v1/projects/{project}"
            record=c.get(f"{route}/jobs/{job}")
            assert record["state"]=="failed" and record["error"]["code"]=="interrupted_job"
            assert [row["id"] for row in c.get(route+"/exports")["items"]]==before
        write_json(out,{"worker_exit":73,"crash_checkpoint":"verified_zip",
                        "restart_transport":"TCP loopback","failed_with":"interrupted_job",
                        "export_history_unchanged":True})

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--backup",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    args=cli.parse_args()
    run(args.backup,args.out)


"""End-to-end application acceptance; fixtures record explicit test-only decisions."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED,ZipFile

from PIL import Image,PngImagePlugin
from poc.pipeline import read_json,write_json
from engine.contracts import ROLES

from .backup import restore
from .export import verify_zip
from .jobs import Application
from .store import DomainError,Store,load

ROOT=Path(__file__).resolve().parents[1]

def fail(fn,code):
    try:
        fn()
    except DomainError as e:
        assert e.code==code,e.to_dict()
    else:
        raise AssertionError(f"expected {code}")

def submit(app,project,kind,roles=(),payload=None,**options):
    job=app.run(app.enqueue(project,kind,roles,payload,**options))
    assert job["state"]=="succeeded",job["error"]
    return job["result"]

def revision(app,project,role):
    return app.open(project)["roles"][role]["current"]

def run(out):
    out.mkdir(parents=True,exist_ok=False)
    workspace=out/"workspace"
    app=Application(workspace)
    concept=read_json(ROOT/"engine/samples/crystal.json")
    project=app.create("Crystal Phase 4 fixture",concept)["id"]
    assert len(app.open(project)["roles"])==17 and all(not r["current"] for r in app.open(project)["roles"].values())
    motif=ROOT/"poc/samples/assets/soot-face.png"
    app.import_asset(project,motif,"reference","r","fixture")
    original=app.import_asset(project,motif,"decorative","m","fixture")
    assert len({a["hash"] for a in app.assets(project)})==1
    assert len(app.plan(project)["role_plans"])==17
    fail(lambda:app.enqueue(project,"export",payload={"scope":"full"}),"missing_role")
    first=submit(app,project,"generate")
    assert len(first["revisions"])==17
    pointer=revision(app,project,"pointer")
    # UV/geometry edit in a durable draft. Verify a real second process can read the autosave.
    draft=app.create_draft(project,"pointer","role",{"override":{"variant":"slender"}})
    app.save_draft(project,draft,1,{"override":{"variant":"slender","style":{"outline":1.25}}})
    fail(lambda:app.save_draft(project,draft,1,{}),"revision_conflict")
    result=subprocess.run([sys.executable,"-B","-m","backend","--workspace",str(workspace),"drafts",project],
                          cwd=ROOT,check=True,capture_output=True,text=True)
    assert load(result.stdout)[0]["version"]==2
    preview=app.run(app.preview_draft(project,draft))
    assert preview["state"]=="succeeded" and preview["result"]["candidate"] and revision(app,project,"pointer")==pointer
    change=submit(app,project,"generate",("pointer",),draft=draft)["revisions"]["pointer"]
    assert app.compare(project,pointer,change)["changed_files"] and not app.drafts(project)
    app.approve(project,change,"integration-test-fixture")
    app.lock(project,"pointer",True,app.open(project)["version"])
    fail(lambda:app.enqueue(project,"generate",("pointer",)),"role_locked")
    mixed=submit(app,project,"generate",("pointer","text"))
    assert mixed["skipped_locked"]==["pointer"] and revision(app,project,"pointer")==change
    candidate=submit(app,project,"generate",("pointer",),candidate=True)
    assert candidate["candidate"] and revision(app,project,"pointer")==change
    stale=app.enqueue(project,"generate",("precision",))
    prior=revision(app,project,"precision")
    replacement=app.import_asset(project,ROOT/"poc/samples/assets/star.png","decorative","m","fixture replacement")
    stale_result=app.run(stale)["result"]
    assert replacement["hash"]!=original["hash"] and stale_result["stale"] and stale_result["candidate"]
    assert revision(app,project,"precision")==prior
    app.delete_asset(project,original["id"])
    assert app.store.read(original["hash"])==motif.read_bytes()
    queued=app.enqueue(project,"generate",("text",))
    app.cancel(queued)
    assert app.job(queued)["state"]=="canceled"
    running=app.enqueue(project,"generate",("text",))
    assert app.run(running,checkpoint=app.cancel)["state"]=="canceled"
    paused=app.enqueue(project,"generate",("text",))
    subprocess.run([sys.executable,"-B","-c",
        "from backend.jobs import Application; import os,sys; Application(sys.argv[1]).claim(sys.argv[2]); os._exit(71)",
        str(workspace),paused],cwd=ROOT,check=False)
    app=Application(workspace)
    assert paused in app.recover(confirm_stopped=True)["interrupted"]
    assert app.job(paused)["state"]=="failed"
    old_report=app.run_qc(project)
    draft=app.create_draft(project,"working","animation",{"spec":read_json(ROOT/"animation/samples/crystal-working.json")})
    animation_ids={}
    for role in ("busy","working","link"):
        if role=="working":
            spec=read_json(ROOT/"animation/samples/crystal-working.json")
            spec["tracks"]["facet"]=[{"behavior":"orbit",
                                      "parameters":{"radius_x":3,"radius_y":2},"speed":.5}]
            app.save_draft(project,draft,1,{"spec":spec})
            record=submit(app,project,"animate",(role,),draft=draft)
        else:
            spec=read_json(ROOT/f"animation/samples/crystal-{role}.json")
            record=submit(app,project,"animate",(role,),{"spec":spec})
        animation_ids[role]=record["revisions"][role]
        assert len(app.decoded(project,animation_ids[role])["steps"])==12
    assert app.report(project,old_report["id"])["stale"]
    fail(lambda:app.enqueue(project,"export",payload={"scope":"full","report":old_report["id"]}),"stale_qc")
    report=submit(app,project,"qc")
    assert not report["stale"] and not [i for i in report["issues"] if i["severity"]=="blocking"],report
    warnings=[i for i in report["issues"] if i["severity"]=="warning"]
    assert warnings,"expected seam warning from a partial orbit"
    fail(lambda:app.enqueue(project,"export",payload={"scope":"full","report":report["id"]}),"unacknowledged_warning")
    for issue in warnings:
        app.acknowledge(project,report["id"],issue["id"],"Integration fixture exercises warning policy")
    fail(lambda:app.enqueue(project,"export",payload={"scope":"full","report":report["id"]}),"approval_required")
    for role in ROLES:
        app.approve(project,revision(app,project,role),"integration-test-fixture")
    for id_ in animation_ids.values():
        app.approve(project,id_,"integration-test-fixture")
    full_payload={"scope":"full","report":report["id"],
                  "cover":{"background":"#222042","title":"Crystal","span":315}}
    interrupted=app.enqueue(project,"export",payload=full_payload)
    app.claim(interrupted)
    app.recover(confirm_stopped=True)
    assert app.job(interrupted)["result"] is None
    canceled_export=app.retry(interrupted)
    assert app.run(canceled_export,before_publish=app.cancel)["state"]=="canceled"
    assert not app.exports(project)
    full=submit(app,project,"export",payload=full_payload)
    exported=app.export_file(project,full["id"],out)
    manifest=verify_zip(exported.read_bytes())
    assert len(manifest["roles"])==17 and sum("ani" in x for x in manifest["roles"].values())==3
    for scope,roles in (("single",("text",)),("selected",("link","pointer")),("animation",("busy",)),("source",tuple(ROLES))):
        r=app.run_qc(project,roles) if scope!="source" else None
        artifact=submit(app,project,"export",roles,{"scope":scope,"report":r["id"] if r else None})
        assert verify_zip(app.store.read(artifact["hash"]))["scope"]==scope

    # Missing artifact must surface as a blocking issue. Restore identical bytes immediately.
    with app.store.connection() as c:
        rev=app.revision(c,project,revision(app,project,"text"))
    digest=rev["files"][rev["data"]["artifact"]]
    path=app.store.object_path(digest)
    raw=path.read_bytes()
    saved=path.with_suffix(".fixture-hold")
    path.rename(saved)
    try:
        broken=app.run_qc(project,("text",))
        assert any(i["severity"]=="blocking" for i in broken["issues"])
        fail(lambda:app.enqueue(project,"export",("text",),{"scope":"single","report":broken["id"]}),"blocking_qc")
    finally:
        saved.rename(path)
    assert path.read_bytes()==raw
    # Trigger a real filesystem failure under this fixture's own object store.
    failed=None
    for i in range(200):
        data=BytesIO()
        info=PngImagePlugin.PngInfo()
        info.add_text("fixture",str(i))
        Image.new("RGBA",(5,5),(255,0,0,80)).save(data,format="PNG",pnginfo=info)
        raw=data.getvalue()
        blocker=app.store.objects/sha256(raw).hexdigest()[:2]
        if not blocker.exists():
            failed=out/"write-probe.png"
            failed.write_bytes(raw)
            blocker.write_bytes(b"block mkdir")
            break
    assert failed
    count=len(app.assets(project))
    try:
        app.import_asset(project,failed,"reference")
    except OSError:
        pass
    else:
        raise AssertionError("expected real filesystem write failure")
    finally:
        blocker.unlink()
        failed.unlink()
    assert len(app.assets(project))==count and not app.store.integrity()["issues"]
    bad=out/"invalid.svg"
    bad.write_text('<svg viewBox="0 0 5 5"><script/></svg>')
    fail(lambda:app.import_asset(project,bad,"decorative"),"invalid_asset")
    bad.unlink()

    backup=app.backup(out/"sample-workspace-backup.zip")
    corrupt=out/"incomplete-fixture.zip"
    with ZipFile(backup) as original,ZipFile(corrupt,"w",ZIP_DEFLATED) as copy:
        missed=next(n for n in original.namelist() if n.startswith("objects/"))
        for name in original.namelist():
            if name!=missed:
                copy.writestr(name,original.read(name))
    fail(lambda:restore(corrupt,out/"invalid-restore"),"invalid_backup")
    corrupt.unlink()
    restored=Application(restore(backup,out/"restored-check"))
    assert restored.open(project)==app.open(project) and not restored.store.integrity()["issues"]
    assert restored.store.read(full["hash"])==exported.read_bytes()
    recovered=restored.create_draft(project,"unavailable","role",{"override":{"variant":"broad"}})
    assert restored.save_draft(project,recovered,1,{"override":{"variant":"slender"}})==2
    assert any(row["id"]==recovered and row["version"]==2
               for row in Application(out/"restored-check").drafts(project))
    with TemporaryDirectory(dir=out) as cleanup_root:
        cleanup=Application(cleanup_root)
        p=cleanup.create("GC fixture",concept)["id"]
        x=cleanup.import_asset(p,ROOT/"poc/samples/assets/star.png","reference")
        fail(lambda:cleanup.cleanup_orphans([x["hash"]],confirm=True),"asset_in_use")
        cleanup.delete_asset(p,x["id"])
        assert x["hash"] in cleanup.orphan_blobs()
        assert cleanup.cleanup_orphans([x["hash"]],confirm=True)==[x["hash"]]
        assert not cleanup.store.object_path(x["hash"]).exists()
    migration=out/"migration-check"
    migration.mkdir()
    connection=sqlite3.connect(migration/"workspace.sqlite")
    connection.execute("CREATE TABLE drafts (legacy TEXT)")
    connection.close()
    try:
        Store(migration)
    except sqlite3.OperationalError:
        pass
    else:
        raise AssertionError("expected migration collision")
    with sqlite3.connect(migration/"workspace.sqlite") as c:
        assert c.execute("PRAGMA user_version").fetchone()[0]==0
        assert c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()==[("drafts",)]
    reopened=Application(workspace)
    assert reopened.open(project)==app.open(project)
    assert revision(reopened,project,"pointer")==change
    second=reopened.create("Arcade subset",read_json(ROOT/"engine/samples/arcade-signal.json"))["id"]
    reopened.import_asset(second,ROOT/"engine/samples/assets/chip.svg","decorative","chip","fixture")
    submit(reopened,second,"generate",("pointer","link"))
    s=submit(reopened,second,"qc",("link",))
    submit(reopened,second,"export",("link",),{"scope":"single","report":s["id"]})
    clone=reopened.duplicate(second,"Arcade copy")
    assert clone["roles"]["link"]["current"]!=reopened.open(second)["roles"]["link"]["current"]
    reopened.update(clone["id"],clone["version"],state="archived")
    write_json(out/"verification.json",{"project":project,"full_export":exported.name,"scope_tests":5,
               "main_roles":17,"animations":3,"draft_reopen_process":True,"revision_lock_candidate":True,
               "job_cancel_queued_and_running":True,"stale_job":True,"stale_qc":True,
               "approval_and_warning_gates":True,"actual_missing_blob":True,"storage_write_failed":True,
               "interrupted_process_and_export":True,"cancel_after_zip_verification":True,"invalid_svg_rejected":True,
               "backup_reopened_and_missing_object_rejected":True,"migration_rollback":True,"edit_after_restore":True,"confirmed_orphan_cleanup":True,
               "multi_style":["crystal","pixel"],"art_review":"not performed; approvals are integration fixtures"})

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--out",type=Path,required=True)
    run(cli.parse_args().out)


"""Phase 4 local application CLI. JSON arguments are read from local files."""
import argparse
import json
from pathlib import Path
import sys

from poc.pipeline import read_json
from .backup import restore
from .export import verify_zip
from .jobs import Application
from .store import DomainError

def command(app,args):
    action=args.action
    if action=="create":
        return app.create(args.name,read_json(args.file))
    if action=="list":
        return app.list()
    if action=="retry":
        return {"id":app.retry(args.id)}
    if action in ("assets","exports"):
        return getattr(app,action)(args.project)
    if action=="integrity":
        return app.store.integrity()
    if action=="open":
        return app.open(args.project)
    if action=="asset":
        return app.import_asset(args.project,args.file,args.kind,args.key)
    if action=="plan":
        return app.plan(args.project,args.roles)
    if action=="enqueue":
        return {"id":app.enqueue(args.project,args.kind,args.roles or (),
                read_json(args.file) if args.file else None,args.candidate,args.draft)}
    if action in ("run","job"):
        return getattr(app,action)(args.id)
    if action=="cancel":
        app.cancel(args.id)
        return app.job(args.id)
    if action=="qc":
        return app.run_qc(args.project,args.roles)
    if action=="verify-export":
        return verify_zip(args.file.read_bytes())
    if action=="download":
        return {"path":str(app.export_file(args.project,args.id,args.file))}
    if action in ("rename","archive","delete"):
        return app.update(args.project,args.version,name=getattr(args,"name",None),
                          state={"archive":"archived","delete":"deleted"}.get(action),
                          confirm=getattr(args,"confirm",False))
    if action=="duplicate":
        return app.duplicate(args.project,args.name)
    if action=="revisions":
        return app.revisions(args.project,args.role)
    if action=="decode":
        return app.decoded(args.project,args.id)
    if action=="select":
        app.select(args.project,args.id,args.version)
    elif action=="ack":
        app.acknowledge(args.project,args.id,args.issue,args.reason)
    elif action=="approval":
        app.approve(args.project,args.id,args.actor,not args.reject)
    elif action=="lock":
        app.lock(args.project,args.role,not args.unlock,args.version)
    elif action=="drafts":
        return app.drafts(args.project)
    elif action=="draft":
        return {"id":app.create_draft(args.project,args.role,args.kind,read_json(args.file))}
    elif action=="draft-preview":
        return {"job":app.preview_draft(args.project,args.id)}
    elif action=="draft-save":
        return {"version":app.save_draft(args.project,args.id,args.version,
                    read_json(args.file) if args.file else None,args.discard)}
    elif action=="backup":
        return {"path":str(app.backup(args.file))}
    elif action=="recover":
        return app.recover(args.confirm)
    else:
        raise ValueError(action)
    return {"ok":True}

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--workspace",type=Path,required=True)
    sub=cli.add_subparsers(dest="action",required=True)
    commands={
      "create":("name","file"),"list":(),"retry":("id",),"assets":("project",),"exports":("project",),"integrity":(),"open":("project",),"asset":("project","file","kind"),
      "plan":("project",),"enqueue":("project","kind"),"run":("id",),"job":("id",),"cancel":("id",),
      "qc":("project",),"verify-export":("file",),"download":("project","id","file"),
      "rename":("project","version","name"),"archive":("project","version"),"delete":("project","version"),
      "duplicate":("project","name"),"revisions":("project","role"),"select":("project","id","version"),
      "ack":("project","id","issue","reason"),"approval":("project","id","actor"),
      "lock":("project","role","version"),"drafts":("project",),"draft":("project","role","kind","file"),
      "draft-preview":("project","id"),"draft-save":("project","id","version"),
      "decode":("project","id"),"backup":("file",),"restore":("file",),"recover":()}
    for name,fields in commands.items():
        parser=sub.add_parser(name)
        for value in fields:
            parser.add_argument(value,type={"file":Path,"version":int}.get(value,str))
        if name in ("enqueue","draft-save"):
            parser.add_argument("--file",type=Path)
        if name in ("plan","qc","enqueue"):
            parser.add_argument("--roles",nargs="+")
        if name=="asset":
            parser.add_argument("--key")
        if name=="enqueue":
            parser.add_argument("--draft")
            parser.add_argument("--candidate",action="store_true")
        flags={"delete":"confirm","recover":"confirm","approval":"reject","lock":"unlock","draft-save":"discard"}
        if name in flags:
            parser.add_argument("--"+flags[name],action="store_true")
    args=cli.parse_args()
    try:
        result={"path":str(restore(args.file,args.workspace))} if args.action=="restore" else command(
            Application(args.workspace),args)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (DomainError,ValueError,KeyError,OSError) as error:
        error=error if isinstance(error,DomainError) else DomainError("invalid_request",str(error))
        print(json.dumps(error.to_dict(),ensure_ascii=False),file=sys.stderr)
        raise SystemExit(1)

if __name__=="__main__":
    main()


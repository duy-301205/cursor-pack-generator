"""Launch a loopback-only HTTP worker. Token is supplied out of band."""
import argparse
import json
import os
from pathlib import Path
import re

import uvicorn
from .api import create_app

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--workspace",required=True,type=Path)
    cli.add_argument("--port",type=int,default=8765,choices=range(1,65536),metavar="PORT")
    cli.add_argument("--origin",action="append",default=[])
    cli.add_argument("--restored-slot")
    cli.add_argument("--web-dir",type=Path,help="serve built frontend/dist from the same loopback origin")
    cli.add_argument("--openapi",type=Path,help="write implementation OpenAPI without opening a workspace")
    args=cli.parse_args()
    token=os.environ.get("CURSOR_API_TOKEN","")
    if not args.openapi and len(token)<24:
        cli.error("Set CURSOR_API_TOKEN to a random token of at least 24 characters")
    if any(not re.fullmatch(r"https?://(?:127\.0\.0\.1|localhost)(?::[0-9]{1,5})?",origin) for origin in args.origin):
        cli.error("Only explicit loopback browser origins are allowed")
    origins=list(args.origin)
    if args.web_dir:
        for default_origin in (f"http://127.0.0.1:{args.port}",f"http://localhost:{args.port}"):
            if default_origin not in origins:
                origins.append(default_origin)
    if args.restored_slot:
        if not re.fullmatch(r"[a-f0-9]{32}",args.restored_slot):
            cli.error("Invalid restored slot ID")
        args.workspace=args.workspace/"restored"/args.restored_slot
        if not (args.workspace/"workspace.sqlite").is_file():
            cli.error("Restored slot does not exist")
    app=create_app(args.workspace,token or "openapi-schema-only-token",origins,web_dir=args.web_dir)
    if args.openapi:
        args.openapi.write_text(json.dumps(app.openapi(),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    else:
        uvicorn.run(app,host="127.0.0.1",port=args.port,proxy_headers=False,timeout_graceful_shutdown=30)

if __name__=="__main__":
    main()


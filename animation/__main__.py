"""Phase 3 CLI."""
import argparse
import json
from pathlib import Path

from poc.pipeline import read_json,write_json
from .motion import metadata
from .sample_extensions import install
from .workflow import draft,extract,generate,plan,scene_source

def main():
    install()
    cli=argparse.ArgumentParser(description=__doc__)
    actions=cli.add_subparsers(dest="action",required=True)
    render=actions.add_parser("render")
    for key in ("pack","spec","out"):
        render.add_argument("--"+key,type=Path,required=True)
    render.add_argument("--revision",default="r1")
    render.add_argument("--locked",action="store_true")
    render.add_argument("--candidate",action="store_true")
    preview=actions.add_parser("draft")
    for key in ("pack","spec","out"):
        preview.add_argument("--"+key,type=Path,required=True)
    preview.add_argument("--phase",type=float,required=True)
    decoded=actions.add_parser("decode")
    decoded.add_argument("ani",type=Path)
    decoded.add_argument("--out",type=Path,required=True)
    planner=actions.add_parser("plan")
    planner.add_argument("--pack",type=Path,required=True)
    planner.add_argument("--out",type=Path,required=True)
    planner.add_argument("--role",required=True)
    planner.add_argument("--preset")
    actions.add_parser("metadata").add_argument("--out",type=Path,required=True)
    args=cli.parse_args()
    if args.action=="render":
        print(generate(args.pack,args.spec,args.out,args.revision,args.candidate,args.locked))
    elif args.action=="draft":
        print(json.dumps(draft(args.pack,args.spec,args.phase,args.out)))
    elif args.action=="decode":
        extract(args.ani,args.out)
    elif args.action=="plan":
        manifest=read_json(args.pack/"manifest.json")
        role=read_json(args.pack/"role-plans.json")[args.role]
        result=plan(scene_source(args.pack,args.role,[]),role,manifest["revision"],
                    {"preset":args.preset} if args.preset else {})
        write_json(args.out,result)
    else:
        write_json(args.out,metadata())

if __name__=="__main__":
    main()


"""Phase 2 CLI. All execution and assets are local."""
import argparse
from pathlib import Path

from .workflow import audit, pack, rerender

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="action",required=True)
    gen = actions.add_parser("generate")
    gen.add_argument("--concept",type=Path,required=True)
    gen.add_argument("--out",type=Path,required=True)
    gen.add_argument("--revision",default="r1")
    gen.add_argument("--roles",nargs="+")
    gen.add_argument("--locked",nargs="+",default=())
    gen.add_argument("--animate",nargs="+",default=())
    check = actions.add_parser("qc")
    check.add_argument("zip",type=Path)
    render = actions.add_parser("rerender")
    for arg in ("scene","style","assets","out"):
        render.add_argument("--"+arg,type=Path,required=True)
    args=cli.parse_args()
    if args.action=="generate":
        print(pack(args.concept,args.out,args.roles,args.locked,args.animate,args.revision))
    elif args.action=="rerender":
        rerender(args.scene,args.style,args.assets,args.out)
    else:
        print("verified",audit(args.zip)["slug"])

if __name__=="__main__":
    main()


"""Phase 1 offline POC CLI."""
import argparse
from pathlib import Path

from .pipeline import audit, build
from .concept import generate_concept

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action",required=True)
    generate = actions.add_parser("generate",help="generate one role or a group, run QC and export ZIP")
    generate.add_argument("--spec",type=Path,required=True)
    generate.add_argument("--plans",type=Path,required=True)
    generate.add_argument("--out",type=Path,required=True)
    generate.add_argument("--roles",nargs="+")
    generate.add_argument("--static",action="store_true")
    concept = actions.add_parser("concept",help="analyze a brief and propose and render a concept")
    concept.add_argument("--input",type=Path,required=True)
    concept.add_argument("--out",type=Path,required=True)
    concept.add_argument("--roles",nargs="+")
    concept.add_argument("--overrides",type=Path)
    qc = actions.add_parser("qc",help="reopen and verify an exported ZIP")
    qc.add_argument("zip",type=Path)
    args = parser.parse_args()
    if args.action == "qc":
        print(f"verified {audit(args.zip)['slug']}")
    elif args.action == "concept":
        print(generate_concept(args.input,args.out,args.roles,args.overrides))
    else:
        _,target = build(args.spec,args.plans,args.out,args.roles,not args.static)
        print(target)

if __name__ == "__main__":
    main()


"""Offline sidecar protocol check, independent of desktop shell."""
import hashlib
import json
from pathlib import Path
import sys

def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: sidecar INPUT OUTPUT")
    source, output = map(Path, sys.argv[1:])
    data = source.read_bytes()
    if not data.startswith(b"RIFF") or data[8:12] != b"ACON":
        raise SystemExit("expected ANI input")
    result = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("artifact written")

if __name__ == "__main__":
    main()

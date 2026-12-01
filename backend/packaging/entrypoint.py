"""Frozen entrypoint for Cursor Pack Generator Backend Sidecar."""
import multiprocessing
import sys
from pathlib import Path

if __name__ == "__main__":
    multiprocessing.freeze_support()
    # Ensure bundled root (_MEIPASS) is on sys.path
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        meipass = str(Path(sys._MEIPASS))
        if meipass not in sys.path:
            sys.path.insert(0, meipass)

    from backend.serve import main
    main()

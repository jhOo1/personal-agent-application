"""Use the same SHA-pinned offline templates as the 500-task v4.1 control."""
from pathlib import Path
import runpy
import sys

from paired_jobs import b

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] not in ("-h", "--help"):
        b.fill.bridges(Path(sys.argv[1]).resolve())
    runpy.run_path(str(Path(__file__).with_name("commission_run.py")), run_name="__main__")

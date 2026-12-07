"""Invoke the separately registered response-schema feasibility check."""
import sys
from pathlib import Path
from runpy import run_path
sys.argv.append("--strict-format")
run_path(str(Path(__file__).with_name("release_client_check.py")),run_name="__main__")

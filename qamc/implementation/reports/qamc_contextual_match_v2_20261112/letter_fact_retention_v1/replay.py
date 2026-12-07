"""Run the matched style retry replay with a single extra acceptance rule."""
from pathlib import Path
from runpy import run_path

here = Path(__file__).resolve().parent
preserves = run_path(str(here / "policy.py"))["preserves"]
run_path(str(here.parent / "letter_style_retry_v1/replay.py"), init_globals={"accept_retry": preserves})

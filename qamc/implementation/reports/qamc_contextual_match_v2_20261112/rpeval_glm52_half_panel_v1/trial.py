"""Reuse the fixed Sol half-panel sampler and change the grader alias."""
import argparse
from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location("half_panel", HERE.parent / "rpeval_sol_half_panel_v1/trial.py")
panel = module_from_spec(spec)
spec.loader.exec_module(panel)
panel.MODEL = "glm-5.2"
panel.HERE = HERE

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("action", choices=("run", "replay"))
    args = parser.parse_args()
    panel.main(args.research.resolve(), args.action == "run")

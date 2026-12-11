"""Run one eligible task per reserved source with three frozen competitors."""
from pathlib import Path
from runpy import run_path
import sys

if __name__=="__main__":
    impl=run_path(str(Path(__file__).resolve().parent.parent/"persist_release_third_qwen_v1/trial.py"))
    with impl["engine"].old.prior.PROBE.runner_lock(impl["PRIVATE"]/"runner.lock"):
        impl["trial"](sys.argv[2],arms=("QAMC","MEMGATE","PB_RUBRIC"))

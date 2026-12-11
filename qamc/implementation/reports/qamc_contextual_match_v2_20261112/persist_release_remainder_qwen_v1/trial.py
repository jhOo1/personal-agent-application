"""Use the original execution and scoring contracts with the complementary roster."""
from pathlib import Path
from runpy import run_path

if __name__ == "__main__":
    run_path(str(Path(__file__).resolve().parent.parent / "persist_release_third_qwen_v1/trial.py"), run_name="__main__")

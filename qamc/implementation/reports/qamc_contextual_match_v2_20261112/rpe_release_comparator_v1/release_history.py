"""Inventory public evaluator paths at each commit without reading any dataset."""
import argparse
import json
import subprocess
from collections import Counter
from pathlib import Path
from runpy import run_path

REV = run_path(str(Path(__file__).with_name("audit.py")))["REV"]


def inventory(repo):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()

    if git("rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("Use a full upstream clone for ancestry counts")
    counts = Counter()
    for rev in git("rev-list", REV).splitlines():
        paths = set(git("ls-tree", "-r", "--name-only", rev).splitlines())
        files = ("generation_task/eval_multi.py", "prompts_715.py", "prompts/prompts_715.py")
        signatures = [git("rev-parse", rev + ":" + path) if path in paths else "-" for path in files]
        counts[tuple(signatures)] += 1
    return [{"eval_multi_blob": a, "root_prompt_blob": b, "nested_prompt_blob": c, "commits": n}
            for (a, b, c), n in sorted(counts.items())]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("full_clone", type=Path)
    print(json.dumps(inventory(parser.parse_args().full_clone), indent=2))

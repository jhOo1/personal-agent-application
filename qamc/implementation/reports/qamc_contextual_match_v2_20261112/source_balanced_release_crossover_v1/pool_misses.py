"""Read the development-only reasons for the common six-stream failures."""
from contextlib import redirect_stdout
import io
from pathlib import Path
from runpy import run_path
from qamc.common import parse_object, sha

here = Path(__file__).resolve().parent
with redirect_stdout(io.StringIO()):
    replay = run_path(str(here / "specialist_headroom.py"))
study = replay["study"]
methods = (*study["arms"], *sorted(replay["specialists"]))
cases = []
for u in replay["archive"]["wires"]:
    grades = {}
    for m in methods:
        request = replay["requests"].get((u,m))
        if request is None:
            break
        record = replay["found"][sha(request)]
        if record["status"] != "OK":
            break
        grades[m] = parse_object(record["answer"])
    if len(grades) != len(methods) or any(g["full_match"] for g in grades.values()):
        continue
    ref = study["read"](study["repo"] / study["refs"][u]["evaluation_path"])
    cases.append((u,ref,grades))
assert len(cases) == 10
if __name__ == "__main__":
    for u,ref,grades in cases:
        print(u,ref["question"],ref["intent_type"])
        for m,g in grades.items():
            print(m, g["match"], g["reason"])

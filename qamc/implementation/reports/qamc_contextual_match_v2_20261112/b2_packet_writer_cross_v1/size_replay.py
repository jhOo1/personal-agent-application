"""Replay the registered size policy through the same verified request callback."""
import json
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
from unittest.mock import patch
import full_development_cross
from size_terminal import generate_size

here = Path(__file__).resolve().parent
with redirect_stdout(StringIO()), patch("grounded_compact.generate_grounded", generate_size):
    replay = run_path(str(here / "grounded_replay.py"))
out = replay["out"]
out["scores"]["size_only"] = out["scores"].pop("grounded")
role = set()
for uid, digest in replay["altered"].items():
    packet = json.loads(replay["pin"]["bodies"][digest]["messages"][1]["content"])
    if {r["memory_id"] for r in packet["history"]} <= set(packet["uses"].get("grounding", [])):
        role.add(uid)
assert len(role) == 48
out["disagree_with_role"] = len(role ^ replay["selected"])
print(json.dumps(out, indent=2))

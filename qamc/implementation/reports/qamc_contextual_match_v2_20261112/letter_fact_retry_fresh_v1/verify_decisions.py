"""Reconstruct all decisions from actual model-visible requests and returns alone."""
from collections import Counter
from pathlib import Path
from runpy import run_path
import json
import re
import sys

here = Path(__file__).resolve().parent
root = Path(sys.argv[1])/"runs"/here.parent.name/here.name
choose = run_path(str(here.parent/"letter_style_retry_v1/policy.py"))["choose"]
preserves = run_path(str(here.parent/"letter_fact_retention_v1/policy.py"))["preserves"]
def load(path):
    return json.loads(path.read_bytes())

def decide(wire, first, second):
    messages = wire["messages"]
    if len(messages)==1:
        lines = messages[0]["content"].splitlines()
        # The compiled source block ends before the letter-writing instruction.
        end = next(i for i,line in enumerate(lines) if line.startswith("Write a complete message"))
        lines = lines[:end]
        facts = lines
    else:
        system = next(m["content"] for m in messages if m["role"]=="system")
        block, = re.findall(r"<memories>(.*?)</memories>",system,re.S)
        lines = [line.strip().removeprefix("- ") for line in block.splitlines()]
        facts = json.loads(messages[-1]["content"])["fixed_facts"]
    def admitted(pattern):
        return any(re.fullmatch(r"(?:i|[\w'-]+) prefer(?:s)? "+pattern,line,re.I) for line in lines)
    short = admitted(r"(?:short, simple|concise) responses\.")
    bold = admitted(r"using bold text to emphasize key points(?: in (?:my|his|her|their) responses)?\.")
    take,trigger = choose(first,second,short,bold)
    return trigger,dict(style=bool(take),guarded=bool(take and preserves(first,second,facts)))

stages = {}
for name in ("First","Second"):
    stage = {}
    for file in (root/name/"visible").glob("*/record.json"):
        record = load(file)
        answer = load(file.with_name("response.json"))["answer"] if record["status"]=="OK" else None
        stage[record["unit"]["root_id"]] = (load(file.with_name("request.json")),answer)
    stages[name] = stage
saved = load(root/"private/CHOICES.json")
assert stages["First"].keys()==saved.keys()
for uid,(wire,first) in stages["First"].items():
    second_wire,second = stages["Second"].get(uid,(wire,None))
    assert wire==second_wire
    trigger, decisions=decide(wire,first,second)
    assert trigger==(uid in stages["Second"]) and saved[uid]==decisions
print(f"Verified {len(saved)} first-draft decisions from writer-visible requests and returns.")

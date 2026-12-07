"""One fresh development wave on frozen integrated correspondence writers."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import re
import sys

from extension_trial import TRANSFER
from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

here = Path(__file__).resolve().parent
repo = Path(sys.argv[1]).resolve()
parent = here.parent
prior = parent / "integrated_letter_residuals_v1"
sys.path.insert(0, str(prior))
prior_policy = sys.modules.pop("policy", None)
with redirect_stdout(StringIO()):
    saved = run_path(str(prior / "replay.py"))
if prior_policy is not None:
    sys.modules["policy"] = prior_policy
ctx = saved["ctx"]
choose = run_path(str(parent / "letter_style_retry_v1/policy.py"))["choose"]
preserves = run_path(str(parent / "letter_fact_retention_v1/policy.py"))["preserves"]
service = read_reference()[1]
assert service == ctx["read"](ctx["root"] / "structured_letter_layout_v1/private/FROZEN.json")["service"]
wires, evidence = {}, {}
for uid in sorted(ctx["roster"]):
    card = ctx["cards"][uid]
    assert card["partition"] == "development" and not ctx["cases"][uid]["independent_confirmation"]
    if uid in saved["gate_roster"]:
        wire = ctx["panel"]["base"][uid]["actor_request"]
        system = next(m["content"] for m in wire["messages"] if m["role"] == "system")
        blocks = re.findall(r"<memories>(.*?)</memories>", system, re.S)
        assert len(blocks) == 1
        lines = {s.strip().removeprefix("- ") for s in blocks[0].splitlines()}
        facts = json.loads(wire["messages"][-1]["content"])["fixed_facts"]
    else:
        wire = ctx["compiled"][uid]
        lines = set(wire["messages"][0]["content"].splitlines())
        facts = [s for s in card["task"]["facts"] if s in lines]
    admitted = [s["text"] for s in card["sources"] if s["text"] in lines]
    short = any(re.search(r"\bprefer(?:s)? (short, simple|concise) responses\.$", s, re.I) for s in admitted)
    bold = any(re.search(r"\bprefer(?:s)? using bold text to emphasize key points\b", s, re.I) for s in admitted)
    evidence[uid] = (short, bold, facts)
    wires[uid, "first"] = dict(wire, temperature=1.0)
assert len(wires) == 31
dest = ctx["root"] / here.name
private = dest / "private"
private.mkdir(exist_ok=True, parents=True, mode=0o700)
probe = RANK["PROBE"]
pin = dict(service=service, limits=dict(First=31, Second=31, BenchAttrs=372),
           wires=sorted((u, sha(w)) for (u, _), w in wires.items()),
           protocol=sha((here/"PROTOCOL.md").read_bytes()))
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json", pin)
    if (private/"SETTLED.json").exists():
        sys.exit(0)
    engine = run_path(str(repo/"reports"/parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    engine.__init__.__globals__.update(RUN=dest, PRIVATE=private)
    dispatch = engine(pin)
    returned = dispatch.stage("First", wires)
    def answer(uid, key):
        r = returned.get((uid, key), {})
        return r.get("answer") if r.get("status") == "OK" else None
    retry = {(u, "second"): w for (u, _), w in wires.items()
             if choose(answer(u,"first"), None, *evidence[u][:2])[1]}
    if retry:
        returned.update(dispatch.stage("Second",retry))
    selected = {}
    for u, _ in wires:
        first, second = answer(u,"first"), answer(u,"second")
        style = bool(choose(first, second, *evidence[u][:2])[0])
        selected[u] = dict(style=style, guarded=style and preserves(first,second,evidence[u][2]))
    probe.freeze(private/"CHOICES.json", selected)
    rows = [dict(uid=u, method=k, answer=answer(u,k), actor_status=r["status"], score=None)
            for (u,k), r in returned.items()]
    def grade(work):
        replies = dispatch.stage("BenchAttrs",{(u,k+"/"+f): w for (u,k,f),w in work.items()})
        return {key:replies[key[0],key[1]+"/"+key[2]] for key in work}
    TRANSFER.grade("BenchPreS",[r for r in rows if r["actor_status"]=="OK"],ctx["cases"],
                   ctx["panel"]["plan"]["protocols"]["grading"],grade)
    probe.freeze(private/"SETTLED.json",dict(rows=rows,stats=dispatch.stats,ledger=dispatch.ledger))

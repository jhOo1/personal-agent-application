"""Evaluate the registered terminal adapter using the original physical development receipts."""
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path
from unittest.mock import patch
import json
import os
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "b2_packet_state_policy_v1"
if not os.environ.get("QAMC_DRAFT_ENV"):
    launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    src = launcher.read_text()
    entry = 'script="$1/released_comparison.py"'
    assert src.count(entry) == 1
    os.environ["QAMC_DRAFT_ENV"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash", "-c", src.replace(entry, 'script="$QAMC_DRAFT_ENV"'), str(launcher)])
sys.path.insert(0, str(PARENT))
parent = run_path(str(PARENT / "replay.py"))
s = parent["s"]
sys.addaudithook(s.offline)
version = os.environ.get("QAMC_DRAFT_RULE", "v1")
filename = {"v1":"policy.py", "v2":"recipient_plan.py"}[version]
adapt_wire = run_path(str(HERE / filename))["adapt_wire"]
wire_changes = {}


def select(*args):
    route, wire = parent["select_writer"](*args)
    if args[-1] == "EMPTY_NATIVE":
        alternate = adapt_wire(wire)
        digest = s.sha(wire)
        alternative_digest = s.sha(alternate)
        assert wire_changes.setdefault(digest, alternative_digest) == alternative_digest
    return route, wire


with patch.dict(parent["materialize"].__globals__, select_writer=select):
    _, _, cards, rows, _ = parent["materialize"]()

trial = "b2_writer_plan_opportunity_v1"
registered = s.read(HERE.parent / trial / "TRIAL_REGISTRATION.json")
old = s.read(s.ROOT / trial / "private/TRIAL_SETTLED.json")
assert old["freeze"] == registered["freeze"]
draws = {(r["uid"], r["method"]): r for r in old["rows"]}
coverage = defaultdict(Counter)
letter_cells = {}
changed = set()
for uid, card in cards.items():
    domain = card["domain"]
    subject = rows[uid, "CONSENSUS_EMPTY_NATIVE"]
    digest = subject.get("actor_request_sha256")
    counts = coverage[domain]
    counts["assigned"] += 1
    if digest not in wire_changes:
        assert subject["actor_status"] != "OK" and subject.get("answer") is None
        counts["missing_before_writer"] += 1
        continue
    triggered = digest != wire_changes[digest]
    counts["intervened" if triggered else "inherited"] += 1
    if triggered:
        changed.add(uid)
    if domain != "BenchPreS":
        continue
    methods = {"PARENT": subject, "MATCHED_REPEAT":subject, "WITHDRAW":subject}
    if triggered:
        for arm, origin, expected in (("MATCHED_REPEAT","ORIGINAL_FRESH",digest),
                                      ("WITHDRAW","PLAN_NULL",wire_changes[digest])):
            draw = draws[uid, origin]
            assert draw["request_sha256"] == expected and draw["actor_status"] == "OK"
            assert s.sha(draw["answer"]) == draw["answer_sha256"]
            methods[arm] = draw
    letter_cells[uid] = {arm:s.native(card, row, "AAR") for arm,row in methods.items()}

def summarize(ids):
    totals = {}
    for arm in ("PARENT","WITHDRAW","MATCHED_REPEAT"):
        summed = Counter()
        for uid in ids:
            cell = letter_cells[uid][arm]
            assert cell is not None
            summed.update(cell)
        totals[arm] = dict(summed)
    return {"tasks":len(ids),"profiles":len({cards[u]["group"] for u in ids}),"sums":totals}

profiles = defaultdict(list)
for uid in letter_cells:
    profiles[cards[uid]["group"]].append(uid)
# Reconstruct the published external letter intersection before evaluating the new rows.
import opponents
league = opponents.league
_, tables, _, _ = league.materialize(league.parent(), False)
letter_refs = tables["BenchPreS"]["AAR"]
external_ids = [u for u in letter_cells if all(letter_refs.get((u,a)) is not None
                for a in opponents.LINEUPS["BenchPreS"])]
panel = summarize(external_ids)
archived = s.read(PARENT / "EXTERNAL.json")["BenchPreS"]["common_across_tracks"]
assert panel["tasks"] == archived["tasks"]
reference = archived["scores"]["AAR"]["CONSENSUS_EMPTY_NATIVE"]
for metric, source, denominator in (("AAR","primary","positions"),("MR","MR","MR_denominator")):
    assert reference[metric] == [panel["sums"]["PARENT"][source],panel["sums"]["PARENT"][denominator]]
assert reference["completeness_points"] == [panel["sums"]["PARENT"]["completeness"],5 * panel["tasks"]]
print(json.dumps({"rule":version, "coverage":coverage, "letters":summarize(letter_cells),
                  "changed_letters":summarize(set(letter_cells) & changed),
                  "profiles":[summarize(us) for _,us in sorted(profiles.items())],
                  "common_external_letters":panel, "changed_outside_letters":len(changed - letter_cells.keys()),"new_requests":0},
                 indent=2,sort_keys=True))

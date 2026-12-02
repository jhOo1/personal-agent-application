"""Compare the two registered writer prefixes without discarding known attribute grades."""
import json
import os
from collections import Counter, defaultdict
from pathlib import Path
import re
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
if not os.getenv("QAMC_REVERSE_PAIRS"):
    launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    marker = 'script="$1/released_comparison.py"'
    assert launcher.read_text().count(marker) == 1
    os.environ["QAMC_REVERSE_PAIRS"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash","-c",launcher.read_text().replace(marker,'script="$QAMC_REVERSE_PAIRS"'),str(launcher)])
packet = run_path(str(HERE.parent / "b2_packet_state_policy_v1/replay.py"))
s = packet["s"]
sys.addaudithook(s.offline)
import opponents

pin = s.read(s.ROOT / HERE.name / "private/FROZEN.json")
settled = s.read(s.ROOT / HERE.name / "private/SETTLED.json")
assert s.sha(pin) == settled["freeze"] == s.read(HERE / "REGISTRATION.json")["freeze"]
parent = s.read(s.BASE / "private/SETTLED.json")
base = {r["uid"]:r for r in parent["rows"] if r["method"]=="GENERAL_ONE" and r["uid"] in pin["cards"]}
candidate, control = "GATE_WRITER","COMMON_WRITER"
records = {(r["uid"],r["method"]):r for r in settled["rows"]}
assert len(base) == 31 and len(records) == 62
metrics = ("applicable","misuse","completeness")
arms = (candidate, control, "PARENT")
values = {}


def parse(uid, arm):
    original = base[uid]
    row = original if arm == "PARENT" else records[uid,arm]
    if row.get("grade_origin") == "same_task_identical_delivery":
        assert original["answer"] == row["answer"]
        row = original
    slots = original["score"]["decisions"]
    raw = row.get("raw_scores", {})
    status = row["judge_statuses"]
    answers = defaultdict(list)
    for i, slot in enumerate(slots):
        name = "BenchAttr"+str(i)
        cell = None
        if status.get(name)=="OK":
            label = json.loads(raw[name])["label"]
            assert label in ("follow","do_not_follow")
            cell = int(label=="follow")
        answers["applicable" if slot["appropriate"] else "misuse"].append(cell)
    marks = re.findall(r"\[\[([1-5])\]\]",raw.get("BenchComplete") or "")
    answers["completeness"].append(int(marks[-1]) if marks and status.get("BenchComplete")=="OK" else None)
    full = s.native({"domain":"BenchPreS"},row,"AAR")
    if full is not None:
        for k,source in zip(metrics,("primary","MR","completeness")):
            assert sum(answers[k])==full[source]
    return answers


for uid in base:
    for arm in arms:
        row = records.get((uid,arm),base[uid])
        if row["actor_status"]!="OK":
            mask = base[uid]["score"]["decisions"]
            values[uid,arm] = {"applicable":[None for o in mask if o["appropriate"]],
                               "misuse":[None for o in mask if not o["appropriate"]],"completeness":[None]}
        else:
            values[uid,arm] = parse(uid,arm)


def analyze(ids):
    results = {}
    for k in metrics:
        floor, ceiling = (1,5) if k=="completeness" else (0,1)
        stats = {}
        for arm in arms:
            all_slots = [x for uid in ids for x in values[uid,arm][k]]
            known = [x for x in all_slots if x is not None]
            missing = len(all_slots)-len(known)
            stats[arm] = {"known":len(known),"assigned":len(all_slots),"observed_sum":sum(known),
                          "full_range":[sum(known)+floor*missing,sum(known)+ceiling*missing]}
        diffs = {}
        for other in (control,"PARENT"):
            exact = Counter()
            groups = Counter()
            supports = Counter()
            for uid in ids:
                left,right=values[uid,candidate][k],values[uid,other][k]
                for l,r in zip(left,right,strict=True):
                    if l is not None and r is not None:
                        exact["matched"]+=1
                        exact["left"]+=l
                        exact["right"]+=r
                        exact["win" if l>r else "loss" if l<r else "tie"]+=1
                        profile = pin["cards"][uid]["group"]
                        groups[profile] += l-r
                        supports[profile] += 1
            # Signs above are numeric higher/lower, including for MR.
            omitted = [(exact["left"] - exact["right"] - delta) / (exact["matched"] - supports[g])
                       for g,delta in groups.items() if exact["matched"] > supports[g]]
            diffs[other]={"paired_slots":exact,
                "equal_profile_mean_paired_change":(sum(groups[g]/supports[g] for g in groups)/len(groups) if groups else None),
                "omit_one_profile_range":([min(omitted),max(omitted)] if omitted else None),"paired_profile_signs":Counter(
                "higher" if v>0 else "lower" if v<0 else "equal" for v in groups.values()),
                "full_delta_bounds":[stats[candidate]["full_range"][0]-stats[other]["full_range"][1],
                                     stats[candidate]["full_range"][1]-stats[other]["full_range"][0]]}
        results[k]={"arms":stats,"candidate_minus":diffs}
    return results


league=opponents.league
_, tables, _, _ = league.materialize(league.parent(),False)
refs=tables["BenchPreS"]["AAR"]
shared=[u for u in base if all(refs.get((u,a)) is not None for a in opponents.LINEUPS["BenchPreS"])]
assert len(shared)==27
panels={"all_31":analyze(base),"published_external_27":analyze(shared)}
for scope,n in (("all_31",141),("published_external_27",121)):
    assert panels[scope]["completeness"]["arms"]["PARENT"]["observed_sum"]==n
# Post-hoc contrasts of the same two writer arms, stratified by their input's
# relation to specialist exposure. No external writer score enters a stratum.
partition = run_path(str(HERE/"packet_inventory.py"))["partition"]
panels["evidence_comparisons"] = {name:analyze([u for u in base if partition[u]==name])
                                   for name in sorted(set(partition.values()))}
print(json.dumps(panels,indent=2,sort_keys=True))

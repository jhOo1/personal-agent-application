"""Repeatability of Gate-only passes on identical exposed correspondence tasks."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import sys

prior = Path(__file__).resolve().parent.parent / "compiled_letter_brevity_delegation_v1"
sys.path.insert(0,str(prior))
with redirect_stdout(StringIO()):
    experiment = run_path(str(prior/"replay.py"))
score = experiment["scores"]
def failures(row):
    return "+".join(key for key,failed in (
        ("appropriate",row["aar"]<row["aar_den"]),("misuse",row["mr"]>0),
        ("completeness",row["completeness"]<5)) if failed)
all_pairs = Counter()
frequency = Counter()
same_component = Counter()
recurrences = Counter()
prospective = Counter()
examples = []
for uid in sorted(experiment["roster"]):
    assert experiment["cards"][uid]["partition"]=="development"
    distinct = uid in experiment["compiled"] and uid not in experiment["changed"]
    method = "hybrid" if distinct else "gate"
    codes = []
    deficits = []
    for j in range(3):
        a,b = score[uid,j,method],score[uid,j,"gate"]
        if a is None or b is None:
            codes.append(None)
            continue
        delta = b["joint"]-a["joint"]
        codes.append(delta)
        all_pairs[str(delta)] += 1
        if delta==1:
            fail = failures(a)
            assert fail
            deficits.append(fail)
            same_component[fail] += 1
    if not distinct:
        assert all(k in (None,0) for k in codes)
        continue
    frequency[f'{codes.count(1)}_gate_wins_{codes.count(None)}_unresolved'] += 1
    if len(deficits)>=2:
        recurrences.update(["at_least_two_wins"])
        if len(set(deficits))==1:
            recurrences.update(["identical_failure_combination"])
        if "--inspect" in sys.argv:
            for j, code in enumerate(codes):
                if code == 1:
                    failed = [v["preference"] for v in experiment["attrs"][uid,j,method]
                              if v["appropriate"] and v["label"]!="follow"]
                    row = next(v for v in experiment["read"](experiment["root"] /
                        f"compiled_letter_temperature_one_v1/draw-{j}/private/SETTLED.json")["rows"] if v["uid"]==uid)
                    print(j,failed, row["score"].keys(), row["answer"][:1950], file=sys.stderr)
        examples.append([experiment["cards"][uid]["task"]["query"][:150],codes,deficits])
    # Freeze direction from the first two draws and check the third. Ties or
    # unavailable earlier evidence default to the incumbent.
    switch = codes[:2]==[1,1]
    if switch:
        prospective["switches"] += 1
        prospective[str(codes[2])] += 1
    if codes[0]==1:
        for later in codes[1:]:
            prospective["after_first_gate_win_"+str(later)]+=1
if "--inspect" in sys.argv:
    print(examples,file=sys.stderr)
print(json.dumps(dict(all_paired_deltas=all_pairs,distinct_path_letters=frequency,
                      deficit_on_gate_only_pass=same_component,recurrences=recurrences,
                      ordered_recheck=prospective),indent=2))

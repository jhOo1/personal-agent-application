"""Measure exact delivered changes and source dependence of the frozen withdrawal rule."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import sys
import subprocess
from qamc.common import sha

from shared_scope_replay import withdraw
from serve_shared_scope import generate_shared

HERE = Path(__file__).resolve().parent


def allocation_reference(blocks, net):
    # Count every switch allocation preserving each exact query's switch count.
    dist = Counter({(0,0):1})
    for block in blocks.values():
        k = sum(v[0] for v in block)
        local = [Counter() for _ in range(k+1)]
        local[0][0,0] = 1
        for _,a,b in block:
            for num in range(k,0,-1):
                for (x,y),w in local[num-1].items():
                    local[num][x+a,y+b] += w
        combined = Counter()
        for (a,b),w in local[k].items():
            for (x,y),z in dist.items():
                combined[a+x,b+y] += w*z
        dist = combined
    return {"allocations":sum(dist.values()),
           "equal_or_better_on_both":sum(w for (x,y),w in dist.items() if x>=net[0] and y>=net[1]),
           "marginal_at_least_observed":[sum(w for xy,w in dist.items() if xy[i]>=net[i]) for i in range(2)]}


def main():
    sys.argv = ["complete_cold.py", "--bypass"]
    with redirect_stdout(StringIO()):
        cold = run_path(str(HERE / "complete_cold.py"))
        spec = run_path(str(HERE.parent / "specialist_author_bridge_v1/specialist_answers.py"))["answers"]
        command = (HERE.parent/"b2_fixed_answer_siblings_v1/run.sh").read_text().replace(
            'script="$1/compare.py"', 'script="$1/../b2_diet_query_specialist_replay_v1/shared_scope_empty_receipts.py"')
        proc = subprocess.run(["bash", "-c", command, str(HERE.parent/"b2_fixed_answer_siblings_v1/run.sh")],
                              check=True, stdout=subprocess.PIPE, text=True)
        empty = json.loads(proc.stdout)
    source = cold["replay"]
    ids = {id(row):u for u,row in zip(cold["eligible"],source["public_rows"],strict=True)}
    groups = defaultdict(lambda:[0,0])
    query_blocks = defaultdict(list)
    crossed = defaultdict(list)
    count = Counter()
    without_living = [0,0]
    for row,fixed in cold["audit"]:
        u = ids[id(row)]
        card=source["cards"][u]
        task=card["task"]
        group = card["group"]
        delta=groups[group]
        switch = withdraw(task["query"], [s["text"] for s in card["sources"]], True)
        query_blocks[task["query"]].append((switch, *(v-f for v,f in zip(row["scores"]["query_only"],fixed,strict=True))))
        crossed[task["query"], group].append(query_blocks[task["query"]][-1])
        if not switch:
            continue
        def request(stage, wire):
            assert stage == "Writer" and sha(wire) == empty[u][0]
            return {"status":"OK", "answer":empty[u][1]}
        out=generate_shared(task,card["sources"],request)
        assert out["action"] == "SHARED_EMPTY"
        changed = out["answer"] != spec[u]
        count["overrides"] += 1
        count["different_answers"] += changed
        for i,d in enumerate(row["scores"]["query_only"]):
            diff=d-fixed[i]
            delta[i]+=diff
            if "客厅" not in task["query"]:
                without_living[i]+=diff
            if not changed and diff:
                count["identical_text_nonzero_delta_track_" + str(i)] += 1
    net = [sum(v[i] for v in groups.values()) for i in (0,1)]
    assert net == [15,12] and count["overrides"] == 22
    print(json.dumps({"conditional_reference":allocation_reference(query_blocks, net),
        "within_source_and_query":allocation_reference(crossed, net),"counts":count,"source_groups":len(groups),"net":net,
        "without_all_living_room_queries":without_living,
        "leave_one_group_out_range":[[min(net[i]-v[i] for v in groups.values()),
                                      max(net[i]-v[i] for v in groups.values())] for i in (0,1)],
        "group_wins_ties_losses":[[sum(v[i]>0 for v in groups.values()),sum(v[i]==0 for v in groups.values()),
                                   sum(v[i]<0 for v in groups.values())] for i in (0,1)]},indent=2))


if __name__ == "__main__":
    main()

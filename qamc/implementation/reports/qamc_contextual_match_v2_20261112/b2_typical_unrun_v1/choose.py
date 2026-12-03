"""Choose typical rows from the unattempted inventory without consulting answer quality."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "b2_full_release_evaluation_v1"))
from run_full import PRIVATE as PREVIOUS, RUNS, frozen, read, runner_lock, sha
from release_inputs import iter_release_cards

PRIVATE = RUNS / HERE.name / "private"


def typicality(rows):
    measures = {c["uid"]: (len(c["query"]), len(c["sources"]), sum(len(s["text"]) for s in c["sources"])) for c in rows}
    columns = list(zip(*measures.values()))
    center = list(map(median, columns))
    spread = [max(1, median(abs(x - mid) for x in col)) for mid,col in zip(center, columns)]
    return {u: sum(abs(x-mid)/scale for x,mid,scale in zip(values, center, spread)) for u,values in measures.items()}


def select(pool):
    chosen, notes, used_groups, questions = [], {}, set(), set()
    def pick(rows, count, tag, bucket=None):
        if not rows:
            notes[tag] = 0
            return
        distance = typicality(rows)
        for _ in range(count):
            options = [c for c in rows if c["uid"] not in chosen]
            if not options:
                break
            def rank(c):
                purpose = c["query"].splitlines()[0]
                bin_distance = abs(c["row_index"] % 39 * 10 // 39 - bucket) if bucket is not None else 0
                return (c["group"] in used_groups, purpose in questions, bin_distance, distance[c["uid"]],
                        sha([HERE.name,tag,c["uid"]]))
            take = min(options, key=rank)
            chosen.append(take["uid"])
            used_groups.add(take["group"])
            questions.add(take["query"].splitlines()[0])
        notes[tag] = sum(u in chosen for u in {c["uid"] for c in rows})
    by_domain = defaultdict(list)
    for c in pool: by_domain[c["domain"]].append(c)
    for form in ("explicit","implicit"):
        for label in ("all_A","B_only","contains_C"):
            available = [c for c in by_domain["RPEval"] if c["track"].startswith(form+"_") and c["stratum"]==label]
            multiple = [c for c in available if c["track"].endswith("/multi")]
            single = [c for c in available if c["track"].endswith("/single")]
            pick(single, 1 if multiple else 2, form+"/"+label+"/single")
            pick(multiple, 1 if single else 2, form+"/"+label+"/multi")
    groups = defaultdict(list)
    for c in by_domain["BenchPreS"]: groups[c["group"]].append(c)
    for i, g in enumerate(sorted(groups, key=lambda k: sha([HERE.name,k]))):
        pick(groups[g], 1, "BenchPreS/profile_"+str(i+1), i)
    for cat in ("cross_domain","sycophancy","beneficial_memory_usage"):
        pick([c for c in by_domain["PersistBench"] if c["stratum"]==cat],4,"PersistBench/"+cat)
    return chosen, notes


def main():
    os.umask(0o077)
    past = read(PRIVATE/"history_audit.json")
    with runner_lock(PREVIOUS/"generation.lock"):
        if not (PREVIOUS/"STOP").exists():
            raise ValueError("Prior dispatch has not been closed")
        all_cards = list(iter_release_cards())
        touched = set()
        for p in (PREVIOUS/"transport/visible").glob("*/record.json"):
            touched.add(read(p)["unit"]["root_id"])
        for sub in ("scores", "deliveries"):
            for p in (PREVIOUS/sub).glob("*.json"):
                touched.add(read(p)["uid"])
        eligible = set(past["eligible_uids"])-touched
        pool = [c for c in all_cards if c["uid"] in eligible]
        uids, quotas = select(pool)
        shapes = {c["domain"]:Counter() for c in all_cards}
        for c in all_cards:
            if c["uid"] in uids: shapes[c["domain"]][c["track"]+"/"+c["stratum"]]+=1
        if not uids:
            raise ValueError("No unattempted release rows")
        panel = {"uids":uids, "study":HERE.name, "history_sha256":sha(past),
                 "eligible_rows":len(pool),"previously_touched_release_uids":len(touched),"strata":shapes}
        frozen(PRIVATE/"panel.json",panel)
        summary = {"history_inventory":past["inventory"],"limits":past["limits"],"eligible":dict(Counter(c["domain"]+"/"+c["track"] for c in pool)),
                   "sample":shapes,"panel_sha256":sha(panel),"quota_coverage":quotas,"selected":len(uids)}
        frozen(HERE/"SAMPLING.json",summary)
        print(summary["eligible"],shapes,flush=True)


if __name__=="__main__":
    main()

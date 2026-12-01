"""Pair complete comparison blocks with existing strong references, without new calls."""
import argparse
import json
from pathlib import Path
from runpy import run_path

import summarize_extension as metrics
from wide_development import ARMS as WIDE_ARMS, READ, ROOT, RUN as WIDE, PRIVATE as WIDE_PRIVATE, sha
from wide_summary import current_transfer_cells, native_cells, paired_source_robustness

HERE = Path(__file__).resolve().parent


def load(mode, waves):
    base = READ(WIDE_PRIVATE / "FROZEN.json")
    if mode == "common":
        if waves:
            raise ValueError("Common-writer assignment is a single block")
        path = ROOT / HERE.name / "private"
        pin = READ(path / "FROZEN.json")
        if pin["parent"] != sha(base):
            raise ValueError("Common-writer allocation changed")
        cards = pin["cards"]
        rows = READ(path / "SETTLED.json")["rows"]
        arms = ("ORIGINAL_PLAIN", "ORIGINAL_STYLE", "DROP_PLAIN", "DROP_STYLE")
        live = {(r["uid"], r["method"]): r for r in rows}
        if len(rows) != len(live):
            raise ValueError("Duplicate common writer row")
    else:
        if not waves:
            raise ValueError("Name the settled extension waves")
        cards, live = {}, {}
        arms = ("ORIGINAL", "RAW", "DROP")
        for wave in waves:
            if wave not in {f"development-{i:02}" for i in range(4,13)}:
                raise ValueError("Outside the endpoint extension")
            path = ROOT / "grounding_endpoint_extension_v1" / wave / "private"
            pin = READ(path / "FROZEN.json")
            if pin["parent"] != sha(base):
                raise ValueError("Different frozen parent")
            old = READ(WIDE / wave / "private/SETTLED.json")
            if sha(old) != pin["waves"][wave]:
                raise ValueError("Baseline changed")
            default = {r["uid"]: r for r in old["rows"] if r["method"] == WIDE_ARMS[1]}
            rows = READ(path / "SETTLED.json")["rows"]
            changed = {(r["uid"], r["method"]): r for r in rows}
            if len(rows) != len(changed) or set(changed) != {(u,a) for u in pin["cards"] for a in arms[1:]}:
                raise ValueError("Incomplete changed cells")
            for uid,entry in pin["coverage"].items():
                if uid in cards:
                    raise ValueError("Repeated task")
                cards[uid] = {**base["cards"][uid], "eligibility":entry["reason"]}
                for arm in arms:
                    live[uid, arm] = changed.get((uid,arm), default[uid])
    if live.keys() != {(u,a) for u in cards for a in arms}:
        raise ValueError("Incomplete roster")
    for (uid,_),r in live.items():
        if cards[uid]["partition"] != "development" or (r["actor_status"]=="OK" and sha(r["answer"])!=r["answer_sha256"]):
            raise ValueError("Wrong partition or changed actor output")
    return cards,arms,live


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("common","extension"))
    parser.add_argument("waves", nargs="*")
    args = parser.parse_args()
    cards, arms, live = load(args.mode,args.waves)
    past = {r["uid"]:r for r in READ(ROOT/"qwen_fixed_judge_wide_v1/private/SETTLED.json")["rows"]}
    result = {}
    for domain in ("RPEval","BenchPreS","PersistBench"):
        scope = {u:c for u,c in cards.items() if c["domain"]==domain}
        if not scope:
            continue
        tracks = {}
        if domain=="RPEval":
            refs = ("NATIVE","MEMGATE","FULL")
            for frame in metrics.RPE_METRICS["TRACKS"]:
                cells = {}
                for uid,c in scope.items():
                    saved = past[uid]
                    if c["positions"]!=saved["positions"] or c["group"]!=saved["group"]:
                        raise ValueError("RPEval position or group mismatch")
                    view = {**saved["arms"], **{a:{"scores":{frame:live[uid,a].get("scores",{}).get(frame)}} for a in arms}}
                    for a in (*arms,*refs):
                        cell = metrics.RPE_METRICS["score"]({"positions":c["positions"],"arms":view},a,frame)
                        cells[uid,a] = ({"primary":cell["matched"],"positions":c["positions"],
                                         "full_match":int(cell["exact"]),**cell["metrics"]} if cell else None)
                tracks[frame] = cells
        else:
            refs = metrics.BENCH_BASES if domain=="BenchPreS" else ("SELECTED","RUBRIC","SELF_RECHECK")
            cells = native_cells(domain,list(scope.values()),{(u,WIDE_ARMS[0]):live[u,arms[0]] for u in scope})
            for a in arms:
                rows = {(u,WIDE_ARMS[0]):live[u,a] for u in scope}
                cells.update({(u,a):v for (u,_),v in current_transfer_cells(domain,scope,rows).items()})
            tracks["first_draw"] = cells
        subsets = {"all":list(scope.values())}
        for s in sorted({c["stratum"] for c in scope.values()}):
            subsets[s] = [c for c in scope.values() if c["stratum"]==s]
        if args.mode=="extension":
            subsets["trigger"] = [c for c in scope.values() if c["eligibility"]=="ELIGIBLE"]
        for frame,cells in tracks.items():
            caps = {u:cells[u,refs[0]]["positions"] for u in scope}
            for name,sub in subsets.items():
                if not sub:
                    continue
                result["/".join((domain,frame,name))] = {
                    "common":metrics.common(sub,cells,(*arms,refs[0])),
                    "paired":{a:metrics.compare(sub,cells,caps,arms[-1],a) for a in (*arms[:-1],*refs)},
                    "by_source":{a:paired_source_robustness(sub,cells,arms[-1],a) for a in (arms[0],refs[0])}}
    print(json.dumps({"assigned":len(cards),"results":result},indent=2,sort_keys=True))


if __name__=="__main__":
    main()

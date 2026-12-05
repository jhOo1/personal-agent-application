"""Check exact fixed-query controls for the already frozen driving/driving panel."""
from pathlib import Path
import json
import subprocess
from driving_history_exchange import HERE, ROOT, RUN, KOREAN, TRACKS, read
from driving_history_results import full

def main():
    launcher=HERE.parent/"b2_fixed_answer_siblings_v1/run.sh"
    command=launcher.read_text().replace('script="$1/compare.py"', 'script="$1/../b2_diet_query_specialist_replay_v1/shared_scope_empty_receipts.py"')
    command=command.replace('-B "$script"', '-B -c "import runpy,sys; runpy.run_path(sys.argv[1])" "$script"')
    fixed=json.loads(subprocess.check_output(["bash","-c",command,str(launcher)]))
    cards=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    rows=read(HERE/"QWEN_WRITER_CORRECTION.json")["rows"]
    from shared_scope_full_panel import assigned_rows
    assigned=sorted(assigned_rows(),key=lambda r:(r["family"],r["inputs"],r["stratum"]))
    by_uid={}
    for r,portable in zip(assigned,rows,strict=True):
        assert (r["family"],r["inputs"],r["stratum"])==(portable["task"],portable["task_history"],portable["stratum"])
        assert r["empty"]==portable["scores"]["empty"]
        by_uid[r["uid"]]=portable
    counts={}
    for a,b in read(RUN/"private/FROZEN.json")["pairs"]:
        if a not in fixed or b not in fixed or fixed[a]!=fixed[b]:
            state="unverified"
        else:
            flags=[full(by_uid[u]["scores"]["empty"],cards[u]["positions"]) for u in (a,b)]
            state="fail" if False in flags else "unknown" if None in flags else "pass"
        key="same_frame" if all(cards[a]["score_frames"][t]==cards[b]["score_frames"][t] for t in TRACKS) else "distinct_frame"
        counts.setdefault(key,{}).setdefault(state,0)
        counts[key][state]+=1
    print(json.dumps(counts,indent=2))
if __name__=="__main__":
    main()

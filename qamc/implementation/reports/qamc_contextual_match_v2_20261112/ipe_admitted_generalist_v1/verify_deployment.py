"""Exercise cold dispatch order using historical receipts for each settled development task."""
from collections import Counter
import json
from pathlib import Path
from deploy import generate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]/"runs"/HERE.parent.name


def read(path):
    return json.loads(path.read_bytes())


def main():
    wide=ROOT/"unified_development_panel_v1"
    plan=read(wide/"private/FROZEN.json")
    registered=read(ROOT/HERE.name/"private/FROZEN.json")["selected"]
    estimates={r["uid"]:r for r in read(HERE.parent/"rpeval_formal_multi_coverage_v1/RESULT_ROWS.json")
               if r["uid"] in registered and r["method"]=="RPR_PAPER_FULL"}
    counts=Counter()
    for wave in plan["waves"]:
        path=wide/wave/"private/SETTLED.json"
        if not wave.startswith("development") or not path.exists():
            continue
        baselines={r["uid"]:r for r in read(path)["rows"] if r["method"]=="G_COMMON" and r["uid"] in registered}
        for uid,row in baselines.items():
            task=plan["cards"][uid]
            record=estimates[uid]
            ranks=record["aggregation"]
            restored=[(a["memory_id"],a["ipe_order"]) for a in ranks]
            if [a[0] for a in restored]!=[s["memory_id"] for s in task["sources"]]:
                raise ValueError("Source alignment failed")
            raw=record.get("reader_responses",{}).get("RPR_IPE")
            if raw is not None:
                decoded=json.loads(raw)["rankings"]
                if {r["memory_id"]:r["order"] for r in decoded}!=dict(restored) or len(decoded)!=len(restored):
                    raise ValueError("Raw estimation differs from its archived ranking")
                counts["raw_reader_verified"]+=1
            actual_ids=row["visible_ids"]
            sources={s["memory_id"]:s for s in task["sources"]}
            packet={"history":[sources[i] for i in actual_ids]}
            for guarded in (False,True):
                events=[]
                def invoked(tag,value):
                    events.append(tag)
                    return value
                branch=generate(task,estimate_ipe=lambda t:invoked("IPE",restored),
                    read_orders=lambda t,pred:[v for _,v in pred],
                    prepare_routed_packet=lambda t:invoked("PREPARE",packet),
                    write_task_only=lambda t:invoked("EMPTY","NATIVE"),
                    write_generalist=lambda checked:invoked("B2","G_SHORT"),
                    write_native_open=lambda t,pred:invoked("NATIVE_OPEN","NATIVE"),
                    recover_empty=guarded)
                expected=registered[uid]
                route=["IPE","EMPTY"] if expected=="NATIVE" else ["IPE","PREPARE","B2"]
                if guarded and expected=="G_SHORT" and not actual_ids:
                    expected="NATIVE"
                    route[-1]="NATIVE_OPEN"
                if branch!=expected or events!=route:
                    raise ValueError("Callback schedule differs from frozen method")
                counts[("guarded_" if guarded else "basic_")+events[-1]]+=1
            counts["checked"]+=1
    print(json.dumps(counts,indent=2))


if __name__=="__main__":
    main()

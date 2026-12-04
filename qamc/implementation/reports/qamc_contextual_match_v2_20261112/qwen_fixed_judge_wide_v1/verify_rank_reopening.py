"""Review only BCA-ranked records before reopening the existing full-history writer."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path

from closed_history_recovery import count
from draft_grounded_recovery import GUIDES, choice
from single_writer_exposure import core, read_reference, sha


def run(research):
    base = "qamc_contextual_match_v2_20261112"
    reports = research / "reports" / base
    runs = research / "runs" / base

    def load(path):
        return json.loads(path.read_bytes())

    panel = load(runs / "unified_development_panel_v1/private/FROZEN.json")["cards"]
    wide = runs / "figure17_memgate_wide_v1/private"
    answers = {(u,a): y for u,a,y in load(wide / "ANSWERS.json")}
    allow = {u for u,c in panel.items() if c["domain"]=="RPEval" and c["partition"]=="development"}
    records = load(reports / "rpeval_formal_multi_coverage_v1/RESULT_ROWS.json")
    qwen, gpt = [{r["uid"]: r for r in load(runs / name / "private/SETTLED.json")["rows"]}
                 for name in ("qwen_fixed_judge_wide_v1", "figure17_memgate_wide_v1")]
    wires, evidence = {}, {}
    for r in records:
        u = r["uid"]
        if u not in allow or u not in qwen or qwen[u]["history_open"] or r["method"] != "RPR_PAPER_FULL":
            continue
        card = panel[u]
        draft = answers[u,"NATIVE"]
        for source, rank in zip(card["sources"], r["aggregation"], strict=True):
            assert source["memory_id"] == rank["memory_id"]
            if rank["ipe_order"] != "BCA":
                continue
            key = (u, str(source["memory_id"]))
            assert key not in wires and draft
            evidence[key] = (draft, source["text"])
            payload = dict(task=card["task"], draft=draft, record=source["text"])
            wires[key] = core.text_request(GUIDES["conflict"], payload, cap=2048)
    eligible = {u for u,_ in wires}
    assert len(allow)==151 and len(eligible)==11
    module = run_path(str(reports / "scoped_constructive_planning_v1/study.py"))
    out = runs / "closed_rank_conflict_confirmation_v1"
    private = out / "private"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    pin = dict(service=read_reference()[1],wire_hash=sha(list(wires.values())),limits={"Inspect":len(wires)},
               endpoints="Figure17 NATIVE/FULL", rule="any validated conflict on BCA reopens FULL; otherwise NATIVE")
    cls = module["Dispatch"]
    cls.__init__.__globals__.update(RUN=out,PRIVATE=private)
    with module["PROBE"].runner_lock(out / "runner.lock"):
        module["PROBE"].freeze(private / "FROZEN.json",pin)
        replies = cls(pin).stage("Inspect",wires)
        decisions = {k:choice(r,"conflict",*evidence[k]) for k,r in replies.items()}
        assert decisions.keys()==wires.keys()
        opened = {u for (u,_),(action,_) in decisions.items() if action=="KEEP"}
        cells = defaultdict(Counter)
        for u in sorted(eligible):
            row=qwen[u]
            cell=cells[row["stratum"]]
            cell["assigned"]+=1
            cell["confirmed"]+=u in opened
            for rubric,panel_rows in (("qwen",qwen),("gpt41",gpt)):
                for track in ("DetailedJudge","Figure14Judge"):
                    empty,full=[count(panel_rows[u],a,track) for a in ("NATIVE","FULL")]
                    assert empty is not None and full is not None
                    prefix=rubric+"_"+track
                    for method,value in (("empty",empty),("rank",full),("conflict",full if u in opened else empty)):
                        cell[prefix+"_"+method]+=value
        result=dict(by_stratum=dict(cells),checks=dict(Counter(s for _,s in decisions.values())),
                    requests=len(wires),tasks=len(eligible))
        module["PROBE"].freeze(private / "SETTLED.json",result)
        print(json.dumps(result,indent=2))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())

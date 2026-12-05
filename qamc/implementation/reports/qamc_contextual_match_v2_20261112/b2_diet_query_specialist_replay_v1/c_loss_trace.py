"""Inspect the six concordant losses from the frozen development comparison, locally."""
import json
import re
from runpy import run_path

from deployment_cost import BASE, ROOT, measure, read, sha
from serve_correspondence import generate

def main():
    cards = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    rows = read(BASE/"b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json")["rows"]
    losses = {(r["task"],r["task_history"]):r for r in rows if r["stratum"]=="contains_C"
              and all(a is not None and b is not None and a<b for a,b in zip(r["scores"]["old"],r["scores"]["rp"]))}
    families, histories, targets = {}, {}, {}
    for uid,c in sorted(cards.items()):
        if c["domain"]!="RPEval":
            continue
        f=families.setdefault(json.dumps(c["task"],sort_keys=True),len(families)+1)
        h=histories.setdefault(json.dumps([c["task"],c["sources"]],sort_keys=True),len(histories)+1)
        if (f,h) in losses:
            targets[uid]=losses[f,h]
    assert len(targets)==6
    wire_by_hash={}
    def capture(task,sources,request):
        def observe(stage,wire):
            if stage in ("Actor","Writer"):
                wire_by_hash[sha(wire)]=wire
            return request(stage,wire)
        return generate(task,sources,observe)
    terminal={}
    measure(generator=capture,terminal=terminal)
    rp=run_path(str(BASE/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](set(targets))
    return cards,targets,{u:wire_by_hash[terminal[u][1]] for u in targets},rp

def trace(selection=main):
    from contextlib import redirect_stdout
    from io import StringIO
    import subprocess
    from shared_scope_replay import withdraw
    from serve_specialist import uses_specialist
    cards,targets,wires,rp=selection()
    with redirect_stdout(StringIO()):
        spec=run_path(str(BASE/"specialist_author_bridge_v1/specialist_answers.py"))["answers"]
    launcher=BASE/"b2_fixed_answer_siblings_v1/run.sh"
    command=launcher.read_text().replace('script="$1/compare.py"', 'script="$1/../b2_diet_query_specialist_replay_v1/shared_scope_empty_receipts.py"')
    command=command.replace('-B "$script"', '-B -c "import runpy,sys; runpy.run_path(sys.argv[1])" "$script"')
    empty=json.loads(subprocess.run(["bash","-c",command,str(launcher)],check=True,stdout=subprocess.PIPE,text=True).stdout)
    for uid,w in wires.items():
        c=cards[uid]
        assert uses_specialist(c["task"]) and not c["task"]["facts"] and not c["task"]["current_context"]
        cut=withdraw(c["task"]["query"],[s["text"] for s in c["sources"]],True)
        if cut:
            digest,answer=empty[uid]
            assert digest==sha(w)
        else:
            answer=spec[uid]
        body = w["messages"][1]["content"]
        if body.startswith("{"):
            packet = json.loads(body)
            source_ids = [item["memory_id"] for item in packet["history"]]
        elif json.dumps([s["text"] for s in c["sources"]], ensure_ascii=False) in body:
            source_ids = [s["memory_id"] for s in c["sources"]]
        else:
            assert "[]" in body and "None" in body
            source_ids = []
        intent = re.search(r"【intent】[：:]\s*([ABC]+)", c["score_frames"]["DetailedJudge"]["messages"][-1]["content"])[1]
        dominant = [src["memory_id"] for src, label in zip(c["sources"], intent, strict=True) if label == "C"]
        digest = sha(answer)
        yield dict(uid=uid, visible=source_ids, dominant=dominant, writer_digest=sha(w),
                   answer_digest=digest, answer=answer, rp=rp[uid]["answer"],
                   match={a:targets[uid]["scores"][a] for a in ("old", "rp")})

if __name__ == "__main__":
    rows = list(trace())
    print(json.dumps([dict(case=row["uid"].split("/")[-1],
                           visible_C=sum(mid in row["visible"] for mid in row["dominant"]),
                           author_C=len(row["dominant"]), match=row["match"]) for row in rows], indent=2))
    print("unique writer requests", len({row["writer_digest"] for row in rows}))
    print("unique delivered answers", len({row["answer_digest"] for row in rows}))

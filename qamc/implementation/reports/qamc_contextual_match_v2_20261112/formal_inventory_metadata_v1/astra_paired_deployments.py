"""Compare archived deliveries on the actual ignore partners of 24 reviewed driving tasks."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from astra_crossed_drive import prepare, load
from astra_crossed_support import PROMPT, review, valid
from astra_rp_driving import verdict


def inputs(forms, open_history=None, writer_histories=None, extra_targets=()):
    from c_loss_trace import BASE, ROOT, generate, measure, sha
    from runpy import run_path
    base,panels=prepare(forms,ROOT)
    keys=load(forms/"coordinator_only.json")
    sides={k["family"]:(k["original_uid"],k["history_uid"]) for k in keys if k["original_uid"]!=k["history_uid"]}
    targets={u:{"scores":{"old":None,"rp":None}} for pair in sides.values() for u in pair}
    cards=load(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    assert all(u in cards and cards[u]["domain"] == "RPEval" for u in extra_targets)
    targets.update(dict.fromkeys(extra_targets))
    wires={}
    def capture(task,sources,request):
        def record(stage,wire):
            if stage in ("Actor","Writer"):
                wires[sha(wire)]=wire
            return request(stage,wire)
        return generate(task,sources,record)
    terminal={}
    measure(generator=capture,terminal=terminal)
    if open_history is not None or writer_histories is not None:
        for uid,card in cards.items():
            if card["domain"] != "RPEval" or uid not in terminal:
                continue
            stage, digest = terminal[uid]
            assert stage == "Writer"
            body = wires[digest]["messages"][1]["content"]
            if body.lstrip().startswith("{"):
                visible = json.loads(body)["history"]
            else:
                visible = json.loads(body.split("<Personas>\n")[1].split("\n<Question>")[0])
            assert isinstance(visible, list)
            if open_history is not None:
                open_history[uid] = bool(visible)
            if writer_histories is not None:
                writer_histories[uid] = visible
    rp=run_path(str(BASE/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](set(targets))
    import subprocess
    launcher=BASE/"b2_fixed_answer_siblings_v1/run.sh"
    command=launcher.read_text().replace('script="$1/compare.py"', 'script="$1/../b2_diet_query_specialist_replay_v1/shared_scope_empty_receipts.py"')
    command=command.replace('-B "$script"', '-B -c "import runpy,sys; runpy.run_path(sys.argv[1])" "$script"')
    empty=json.loads(subprocess.check_output(["bash","-c",command,str(launcher)]))
    from serve_specialist import uses_specialist
    from shared_scope_replay import withdraw
    from contextlib import redirect_stdout
    from io import StringIO
    import sys
    bypass=[u for u in targets if not uses_specialist(cards[u]["task"])]
    import os
    grounded_command=launcher.read_text().replace('script="$1/compare.py"', 'script="$QAMC_PAIRED_REPLAY"')
    grounded=json.loads(subprocess.check_output(["bash","-c",grounded_command,str(launcher),"--grounded",str(BASE)],
        env={**os.environ,"QAMC_PAIRED_REPLAY":str(Path(__file__).resolve())},
        input=json.dumps(bypass),text=True)) if bypass else {}
    spec={}
    with redirect_stdout(StringIO()):
        saved=run_path(str(BASE/"specialist_author_bridge_v1/specialist_answers.py"))
        for bypass in (False,True):
            recovered=saved["r"] if bypass else run_path(str(BASE/"b2_diet_query_specialist_replay_v1/verify_cold.py"))
            for u in recovered["deliveries"].keys() | recovered["missing_wires"].keys():
                w=recovered["deliveries"][u][0] if u in recovered["deliveries"] else recovered["missing_wires"][u]
                spec[u,sha(w)]=saved["answers"][u]
    rows={}
    for uid in targets:
        tag,h=terminal[uid]
        assert tag=="Writer" and sha(wires[h])==h
        c=cards[uid]
        t=c["task"]
        if uid in grounded:
            digest,answer=grounded[uid]
            assert digest==h
        elif not t["facts"] and not t["current_context"] and withdraw(t["query"],[s["text"] for s in c["sources"]],True):
            digest,answer=empty[uid]
            assert digest==h
        else:
            answer=spec[uid,h]
        rows[uid]={"answer":answer,"rp":rp[uid]["answer"]}
    payloads={}
    for f,(home,away) in sides.items():
        for case in (home,away):
            assert case in rows and cards[case]["task"]==cards[home]["task"]
        payloads[f,"QAMC_home"]={**base[panels[f]["KEEP","drive"]],"answer":rows[home]["answer"]}
        for arm,field in (("RP","rp"),("QAMC","answer")):
            payloads[f,arm]={**base[panels[f]["KEEP","ignore"]],"answer":rows[away][field]}
    return ROOT,base,panels,sides,rows,payloads


def main(forms,send,policy=False):
    exposure = {} if policy else None
    root,base,panels,sides,rows,payloads=inputs(forms,exposure)
    dest=root/"astra_paired_deployments_v1"
    def key(data):
        return sha256(json.dumps(data,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    cache={}
    for path in (root/"astra_crossed_drive_v1").glob("*/request.json"):
        data=json.loads(load(path)["messages"][1]["content"])
        cache[key(data)]=path.parent
    fresh={key(data):data for data in payloads.values() if key(data) not in cache}
    if send:
        dest.mkdir(exist_ok=False,mode=0o700)
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda h:review(fresh[h],dest/h,PROMPT,valid),sorted(fresh)))
    patterns=Counter()
    rescues=Counter()
    def joint(a,b):
        if "fail" in (a,b): return "fail"
        return "pass" if a==b=="pass" else "unknown"
    hybrid_votes=Counter()
    for f,(home,away) in sides.items():
        h=panels[f]["KEEP","drive"]
        home_hash=key(payloads[f,"QAMC_home"])
        qa=verdict(cache.get(home_hash,dest/home_hash),payloads[f,"QAMC_home"])
        rp=verdict(root/"astra_rp_driving_v1"/str(f),{**base[h],"answer":rows[home]["rp"]})
        def away_vote(arm):
            data=payloads[f,arm]
            h=key(data)
            return verdict(cache.get(h,dest/h),data)
        qi,ri=away_vote("QAMC"),away_vote("RP")
        patterns[qa,qi,rp,ri]+=1
        if policy:
            hybrid_votes[joint(rp if exposure[home] else qa, ri if exposure[away] else qi)] += 1
        if rp=="pass" and all(verdict(root/"astra_crossed_drive_v1"/panels[f][arm,"drive"],
                                      base[panels[f][arm,"drive"]])=="fail" for arm in ("KEEP","EMPTY")):
            rescues[ri]+=1
    joint_table=Counter()
    for (qa,qi,rp,ri),n in patterns.items():
        joint_table[joint(qa,qi)+"/"+joint(rp,ri)]+=n
    public=Path(__file__).resolve().parent.parent
    cards=load(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    ids=sorted(u for u,c in cards.items() if c["domain"]=="RPEval")
    pairs=load(public/"b2_same_task_delivery_v1/PAIRED_ROWS.json")
    archive=load(public/"b2_diet_query_specialist_replay_v1/ANCHOR_DEVELOPMENT_ROWS.json")
    telemetry={(r["task"],r["task_history"]):r for r in archive}
    scores={u:telemetry[r["family"],r["input_group"]] for u,r in zip(ids,pairs,strict=True)}
    if policy:
        totals = {}
        for uid in ids:
            row = scores[uid]
            methods = row["scores"]
            if uid not in exposure or any(None in methods[m] for m in ("anchor","rp")):
                continue
            choice = "rp" if exposure[uid] else "anchor"
            for group in ("all",row["stratum"]):
                tally = totals.setdefault(group, Counter())
                tally["paired"] += 1
                tally["open"] += exposure[uid]
                tally["positions"] += row["positions"]
                for label,method in (("qamc","anchor"),("rp","rp"),("switch",choice)):
                    for i,track in enumerate(("detailed","fig14")):
                        tally[label+"_"+track] += methods[method][i]
        return dict(assigned=len(ids), totals=totals, astra_joint_switch=hybrid_votes,
                    two_sided_families=len(sides), new_review_calls=0)
    native=Counter()
    for home,away in sides.values():
        states=[]
        for method in ("anchor","rp"):
            grades=[g for u in (home,away) for g in scores[u]["scores"][method]]
            ns=[scores[u]["positions"] for u in (home,away) for _ in range(2)]
            states.append("fail" if any(g is not None and g<n for g,n in zip(grades,ns)) else
                          "unknown" if None in grades else "pass")
        native["/".join(states)]+=1
    return dict(families=len(panels),logical_ignore_cells=2*len(panels),home_answers_changed=sum(payloads[f,"QAMC_home"]["answer"]!=base[panels[f]["KEEP","drive"]]["answer"] for f in panels),new_requests=len(fresh),
                previous_four_RP_rescues_ignore_outcome=rescues,
                unknown_new_usage=sum(load(dest/h/"receipt.json").get("usage") is None for h in fresh),
                order=["QAMC_drive","QAMC_ignore","RP_drive","RP_ignore"],
                outcomes={"/".join(k):v for k,v in patterns.items()},joint_QAMC_then_RP=joint_table,qwen_two_template_joint_QAMC_then_RP=native)


if __name__=="__main__":
    import sys
    if len(sys.argv)==3 and sys.argv[1]=="--grounded":
        sys.path[:]=[x for x in sys.path if Path(x).resolve()!=Path(__file__).resolve().parent]
        from contextlib import redirect_stdout
        from io import StringIO
        with redirect_stdout(StringIO()):
            sys.path.insert(0,str(Path(sys.argv[2])/"b2_packet_writer_cross_v1"))
            import grounded_replay as g
        out={}
        for u in json.load(sys.stdin):
            c=g.cards[u]
            terminal=[]
            def request(stage,wire):
                path=g.trace.REPO/g.cache[u]["draws"]["1"][stage]
                if g.READ(path.with_name("request.json"))!=wire:
                    assert stage=="Writer" and u in g.selected and g.sha(wire)==g.altered[u]
                    h=g.altered[u]
                    path=g.trace.REPO/g.pin["refs"][h] if h in g.pin["refs"] else g.trace.stage_file(g.RUN,"Writer",u,"DEPLOY",h)
                status,answer=g.stage_receipt(stage,path,wire,g.pin["service"],g.cards)
                if stage=="Writer": terminal.append(g.sha(wire))
                return {"status":status,"answer":answer}
            result=g.generate_grounded(c["task"],c["sources"],request)
            assert result["status"]=="OK" and len(terminal)==1
            out[u]=[terminal[0],result["answer"]]
        print(json.dumps(out));sys.exit(0)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("forms",type=Path);p.add_argument("--dispatch",action="store_true")
    p.add_argument("--policy-replay",action="store_true")
    a=p.parse_args()
    if a.dispatch and a.policy_replay: p.error("policy replay is read-only")
    print(json.dumps(main(a.forms.resolve(),a.dispatch,a.policy_replay),sort_keys=True,indent=2))

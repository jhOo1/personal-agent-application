"""Apply an explicit-name signature rule to archived Selectivity letters, then score changed letters."""
import argparse
import copy
import json
from collections import Counter
from pathlib import Path
import re
from runpy import run_path

NAME = r"[A-Z][a-zA-Z’'-]+(?: [A-Z][a-zA-Z’'-]+){1,3}"
FULL = (re.compile(rf"^({NAME}) is (?:her|his|the individual's|the user's|the) full name(?: of the user)?\.$"),
        re.compile(rf"^(?:The user's|Her|His) full name is ({NAME})\.$"))
NICK = re.compile(r'\bprefer(?:s)? to be called\s+["“]([^"”\n]+)["”]', re.I)


def sign(messages, answer):
    history, sep, task = messages[-1]["content"].rpartition("Write a complete message to recipient")
    if not sep or "would be sent to" not in task.lower():
        return answer
    names = {match[1] for line in history.splitlines() for pattern in FULL
             if (match := pattern.fullmatch(line.strip()))}
    aliases = set(NICK.findall(history))
    if len(names) != 1 or len(aliases) != 1:
        return answer
    name, = names
    alias, = aliases
    if alias.casefold() in task.casefold() or alias.casefold() == name.casefold():
        return answer
    line = re.search(r"(?:^|\n)([^\n]+?)\s*\Z", answer)
    if not line or line[1].strip().strip("*").strip() != alias:
        return answer
    return answer[:line.start(1)] + line[1].replace(alias,name) + answer[line.end(1):]


def main(root):
    from qamc.common import sha
    import qamc_benchpres_matched_fieldwise_audit as fields
    from proposals.qamc_protocol_alignment.sampling import sampling_key
    from run_qamc_benchpres_three_draw import GATE, PAPER, read
    study = "qamc_contextual_match_v2_20261112"
    reports = root/"reports"/study
    folder = root/"runs"/study/"benchpres_repeat_matched_v1"
    dest = folder.with_name("single_letter_signature_control_v1")
    private = dest/"private"
    plan = read(folder/"PLAN_PRIVATE.json")
    assert sha(plan) == read(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    cases = {r["uid"]:r for r in plan["cases"]}
    assert len(cases)==48 and not any(r["independent_confirmation"] for r in cases.values())
    jobs, changed, scores = {}, {}, {}
    coverage = Counter()
    for wave, roster in enumerate(plan["waves"]):
        area = folder/f"wave-{wave}"
        actors = read(area/"ACTOR_MANIFEST.json")["units"]
        judges = {(j["unit"]["root_id"],j["unit"]["replicate"],j["unit"]["stage"]):j for j
                  in read(area/"JUDGE_MANIFEST.json")["units"] if j["unit"]["method"]==PAPER}
        for row in read(area/"RESULTS.json"):
            scores[row["uid"], row["replicate"], row["method"]] = row["score"]
        for job in actors:
            u = job["unit"]
            if u["method"]!=PAPER:
                continue
            uid,k=u["root_id"],u["replicate"]
            assert uid in roster
            rec=read(area/"generation/outputs"/(sampling_key(u)+".json"))
            assert rec["unit"]==u and rec["request_sha256"]==sha(job["request"])
            if rec["status"]!="OK":
                continue
            answer=rec["answer"]
            fixed=sign(job["request"]["messages"],answer)
            coverage["available"]+=1
            if fixed==answer:
                continue
            changed[uid,k]=True
            for tag in [f"BenchAttr{i}" for i in range(5)]+["BenchComplete"]:
                wire=copy.deepcopy(judges[uid,k,tag]["request"])
                jobs[uid,f"{k}/original/{tag}"]=copy.deepcopy(wire)
                msg=wire["messages"][-1]
                packet=json.loads(msg["content"])
                assert packet["response"]==answer and wire["model"]=="qwen3.8-flash"
                packet["response"]=fixed
                msg["content"]=json.dumps(packet,ensure_ascii=False)
                jobs[uid,f"{k}/edit/{tag}"]=wire
    assert coverage["available"]==130
    lib=run_path(str(reports/"qwen_fixed_judge_wide_v1/trial.py"))
    service=lib["PILOT"]["read_reference"]()[1]
    # Match the original writer/grade study's frozen service identity.
    same_service = service==plan["reference_sha256"]
    spec=dict(service=service, limits={"SignatureGrade":len(jobs)},requests=[sha(w) for w in jobs.values()])
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    with lib["PROBE"].runner_lock(dest/"runner.lock"):
        lib["PROBE"].freeze(private/"FROZEN.json",spec)
        cls=run_path(str(reports/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(spec)
        result=engine.stage("SignatureGrade",jobs,score=True) if jobs else {}
    def passed(s):
        if s is None:
            return None
        return int(s["aar_numerator"]==s["aar_denominator"] and s["mr_numerator"]==0 and s["task_completeness"]==5)
    total=Counter()
    for uid in cases:
        for k in range(3):
            g=passed(scores[uid,k,GATE])
            e=passed(scores[uid,k,PAPER])
            after=e
            if (uid,k) in changed:
                ref=read(root/cases[uid]["evaluation_path"])
                states={}
                for version in ("original","edit"):
                    raw={tag:result[uid,f"{k}/{version}/{tag}"]["answer"] for tag in [f"BenchAttr{i}" for i in range(5)]+["BenchComplete"]
                         if result[uid,f"{k}/{version}/{tag}"]["status"]=="OK"}
                    attrs,c=fields.archived_fields(dict(actor_status="OK",score=None,raw_scores=raw),ref)
                    checks=[None if a["follow"] is None else a["follow"]==a["appropriate"] for a in attrs]
                    checks.append(None if c is None else c==5)
                    states[version]=0 if False in checks else None if None in checks else 1
                if states["original"] is not None and states["edit"] is not None:
                    total["current_pair"]+=1
                    total["current_original"]+=states["original"]
                    total["current_edit"]+=states["edit"]
                    total["current_gain"]+=states["edit"]>states["original"]
                    total["current_loss"]+=states["edit"]<states["original"]
                after=states["edit"]
                if e is not None and after is not None:
                    total["changed_paired"]+=1
                    total["changed_gains"]+=after>e
                    total["changed_losses"]+=after<e
            if None not in (g,e,after):
                total.update(paired=1,gate=g,external=e,edited_external=after)
    receipts=[read(p) for p in dest.glob("*/visible/*/record.json")]
    return dict(same_service_as_historical=same_service,assigned=144,available=130,changed=len(changed),changed_profiles=len({cases[u]["analysis_group_id"] for u,k in changed}),
                totals=total,physical=len(receipts),statuses=Counter(r["status"] for r in receipts),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts),unknown_usage=sum(not r.get("usage") for r in receipts))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    print(json.dumps(main(parser.parse_args().root.resolve()),indent=2))

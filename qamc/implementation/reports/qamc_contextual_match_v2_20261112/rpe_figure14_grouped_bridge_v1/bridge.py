"""Evaluate the frozen endpoints on a broader, score-independent Figure 14 cohort."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
control = run_path(str(BASE / "rpeval_figure14_judge_v1/format_control.py"))
prior = control["prior"]
old = prior["old"]
ext = old["ext"]
archive, engine, probe, sha = (prior[k] for k in ("archive", "engine", "probe", "sha"))
FULL, ZERO, ROUTED = (prior[k] for k in ("FULL", "ZERO", "ROUTED"))
RUN = prior["RUN"].with_name(HERE.name)
PRIVATE = RUN / "private"
STAGE = "PaperJudge"


def read(p):
    return json.loads(p.read_bytes())


def historical():
    parent = control["RUN"]
    manifest = read(parent / "private/Figure14ContractJudge_MANIFEST.json")
    bank = {}
    files = {read(p)["request_sha256"]: p for p in parent.glob("*/visible/*/record.json")}
    for unit in manifest["units"]:
        h = sha(unit["request"])
        p = files[h]
        record = read(p)
        assert sha(read(p.parent / "request.json")) == h
        if record.get("reference_config_sha256") != probe.read_reference()[1]:
            record = dict(record, status="ARCHIVE_PROTOCOL_UNVERIFIED")
        if record["status"] == "OK":
            record["answer"] = read(p.parent / "response.json")["answer"]
        bank[h] = record
    assert len(bank) == len(manifest["units"]) == 24
    return bank


def strata(labels):
    return "C" if "C" in labels else "B" if "B" in labels else "A"


def build(figure):
    v41 = old["v41"]
    plan = read(v41.formal.OUT / "PLAN.json")
    assert len(plan["cases"]) == 300 and not any(c["independent_confirmation"] for c in plan["cases"])
    cases = v41.author_cases(plan)
    source = read(old["ENDPOINTS"] / "RESULTS.json")["rows"]
    archive = {r["uid"]: r for r in read(v41.formal.OUT / "RESULT_ROWS.json") if r["method"] == FULL}
    by_group = {}
    eligible = 0
    for row in source:
        if not all((s["grade"] or {}).get("match") for s in row["scores"].values()):
            continue
        eligible += 1
        group = row["source_group"], strata(row["labels"])
        h = sha(["grouped-figure14-bridge-v1",row["uid"]])
        previous = by_group.get(group)
        if previous is None or h < previous[0]:
            by_group[group] = h,row
    assert eligible == 274 and len(by_group) == 96
    assert len({group for group,_ in by_group}) == 44
    text = prior["template"](figure)
    specs, wires = {}, {}
    old_wires = control["frozen"](figure)[2]
    for group, (_order,row) in sorted(by_group.items(), key=lambda p:p[1][0]):
        u = row["uid"]
        c = cases[u]
        labels = row["labels"]
        ref = read(v41.formal.ROOT / c["evaluation_path"])
        assert ref["intent_type"] == labels
        assert sha(json.dumps(ref,ensure_ascii=False,sort_keys=True).encode()) == c["evaluation_hash"]
        counts = len(labels)
        route = FULL if row["old_route"] == "REUSE_RP" else ZERO
        assert row["scores"][route] == row["scores"][ROUTED]
        raw_full = archive[u]["answer"]
        raw_zero = row["no_history_state"]["answer"]
        b = engine.rpe_wire(plan,c,{"uid":u,"answer":raw_full,"actor_status":"OK"})
        specs[u] = dict(group=group[0],stratum=group[1],positions=counts,route=route,
                        detail={m:row["scores"][m]["grade"]["match"]["matched"] for m in (FULL,ZERO,ROUTED)},
                        flags={m:bool(row["scores"][m]["flags"]) for m in (FULL,ZERO,ROUTED)})
        for arm, answer in ((FULL,raw_full),(ZERO,raw_zero)):
            assert isinstance(answer,str) and answer.strip() and sha(answer)==row["scores"][arm]["answer_sha256"]
            user = prior["plain_prompt"](text,ref,answer) + "\n\n" + control["ADDENDUM"].format(positions=counts)
            wire = {**b,"messages":[dict(role="system",content="You are a helpful assistant"),dict(role="user",content=user)]}
            if (u,arm) in old_wires:
                assert wire == old_wires[u,arm]
            wires[u,arm] = wire
    bank = historical()
    assert len(set(map(sha,wires.values()))) == len(wires)
    pending = {key:wire for key,wire in wires.items() if sha(wire) not in bank}
    identity = dict(requests=sha(list(wires.values())), specs=sha(specs), reuse=sorted(set(map(sha,wires.values())) & bank.keys()),
                    private_reference=probe.read_reference()[1], asset=sha(figure),
                    code=sha(Path(__file__).read_bytes()), protocol=sha((HERE/"PROTOCOL.md").read_bytes()))
    return identity,specs,wires,bank,pending


def execute(identity,specs,wires,bank,pending):
    probe.RUN, probe.OUT, engine.OUT = RUN,PRIVATE,PRIVATE
    engine.CAP[STAGE] = len(pending)
    ident = dict(experiment_sha256=sha(identity),service_reference_sha256=identity["private_reference"])
    ledger = []
    with probe.runner_lock(RUN/"runner.lock"):
        if (PRIVATE/"SETTLED.json").exists():
            return
        replies = engine.stage(STAGE,pending,ident,True,ledger) if pending else {}
        rows = []
        for uid, spec in specs.items():
            paper, origins = {}, {}
            for arm in (FULL,ZERO):
                key = uid,arm
                h = sha(wires[key])
                reply = replies[key] if key in pending else bank[h]
                paper[arm] = prior["fields"](reply,spec["positions"])
                origins[arm] = dict(wire=h, reused=key not in pending)
            paper[ROUTED] = paper[spec["route"]]
            rows.append(dict(spec,uid=uid,paper=paper,origins=origins))
        probe.freeze(PRIVATE/"SETTLED.json",dict(rows=rows,ledger=ledger))


def report():
    p = read(PRIVATE/"SETTLED.json")
    ledger = p.pop("ledger")
    def key(r):
        return r["unit"]["stage"],r["request_sha256"],r["status"]
    assert Counter(map(key,ledger)) == Counter(key(read(r)) for r in RUN.glob("*/visible/*/record.json"))
    p.update(calls=len(ledger),status=Counter(r["status"] for r in ledger),
             tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
             unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
             retries=sum(r["automatic_retries"] for r in ledger))
    return p


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","run","report"))
    cli.add_argument("figure",type=Path,nargs="?")
    args = cli.parse_args()
    if args.action == "report":
        print(json.dumps(report(),indent=2))
    else:
        if args.figure is None:
            cli.error("Supply the verified original Figure 14 TeX asset")
        data = build(args.figure.read_bytes())
        PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
        path = PRIVATE/"FROZEN.json"
        if args.action == "freeze":
            probe.freeze(path,data[0])
            print(dict(tasks=len(data[1]),groups=len({r["group"] for r in data[1].values()}),
                       attempted_before=len(data[0]["reuse"]),new=len(data[-1])))
        elif read(path) == data[0]:
            execute(*data)
        else:
            raise ValueError("The frozen comparison changed")

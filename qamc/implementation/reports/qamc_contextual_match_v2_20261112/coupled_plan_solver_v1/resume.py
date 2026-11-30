"""Partition the Actor transport by the frozen original benchmark configuration."""
from argparse import ArgumentParser
import json
from pathlib import Path

import trial


dispatch = trial.dispatch


def dispatch_by_benchmark(plan, name, wires, live):
    if name != "Actor":
        return dispatch(plan,name,wires,live)
    output = {}
    for benchmark,stage in (("RPEval","RPEActor"),("PersistBench","PersistActor")):
        shard = {k:w for k,w in wires.items() if plan["cards"][k[0]]["benchmark"]==benchmark}
        output.update(dispatch(plan,stage,shard,live))
    assert output.keys() == wires.keys()
    return output


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("run","report"))
    cli.add_argument("appendix",type=Path)
    args = cli.parse_args()
    plan,grade,tracks = trial.prepare(args.appendix.read_bytes())
    assert trial.read(trial.PRIVATE/"PLAN.json") == plan
    caps = {c["wire"]["max_tokens"] for c in plan["cards"].values()}
    if len(caps)<=1:
        raise ValueError("No transport separation required")
    pin = dict(plan_sha256=trial.sha(plan),resume_sha256=trial.sha(Path(__file__).read_bytes()),
               stages={"RPEActor":"RPEval","PersistActor":"PersistBench"})
    marker = trial.PRIVATE/"TRANSPORT_AMENDMENT.json"
    settlement = trial.PRIVATE/"SETTLED.json"
    trial.dispatch = dispatch_by_benchmark
    if args.mode=="run":
        with trial.q.probe.runner_lock(trial.RUN/"runner.lock"):
            trial.q.probe.freeze(marker,pin)
            if not settlement.exists():
                trial.evaluate(plan,grade,tracks,True)
    assert trial.read(marker)==pin
    result = trial.read(settlement)["report"]
    assert result==trial.evaluate(plan,grade,tracks,False)
    (trial.HERE/"RESULTS.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},sort_keys=True))


if __name__=="__main__":
    main()

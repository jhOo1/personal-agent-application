"""Measure exactly which advice writer inputs depend on explicit exclusions.

Reconstruct both backbones without API access. Compare byte-level prompts with
and without the disputed-record exception, retaining all other decisions.
"""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
from unittest.mock import patch

import ds_full_run as full


def audit(private):
    args, panel, _, _ = full.roster(private)
    from paired_jobs import b, local_client, FINGERPRINT
    import light_grading as lg
    import exclusion_policy as policy
    from support_results import load
    f = b.fill
    client = local_client(args.out)
    assert client.api is None
    u = lg.old
    rows, _, routes = lg.summary.recover()
    old = {r["label"]:r for r in rows}
    modules = dict(exception=u.second, frontier=u.second.prior, completion=u.completion)
    chosen = load("selected_direct")["rows"]
    base = policy.exclusion_writer
    changes = {}
    seen, shortened, disputed, active = set(),set(),set(),set()

    def check(wire, prior, second):
        seen.add(key)
        normal = base(wire, prior, second)
        disabled = policy.narrow_writer(wire, prior, second)
        with patch.object(policy,"explicit_limit",lambda _:False):
            assert disabled == base(wire,prior,second)
        for source in json.loads(wire["messages"][1]["content"])["history"]:
            i = source["memory_id"]
            if (prior[i][0],second[i][0]).count("C")==1 and policy.explicit_limit(source["text"]):
                disputed.add(key)
        if normal != wire:
            shortened.add(key)
        if normal != disabled:
            active.add(key)
        return normal

    for name,model in [("Qwen",f.ACTIVE),("DeepSeek",full.WRITER)]:
        seen.clear()
        shortened.clear()
        disputed.clear()
        active.clear()
        with patch.object(policy,"exclusion_writer",check),patch.object(f,"ACTIVE",model):
            history = full.Checked(client,full.WRITER)
            for key,(task,records,_) in panel.items():
                if name=="Qwen":
                    if key in chosen or key in routes:
                        continue
                    row = old[key]
                    engine = modules[row["wave"]]
                    text,_ = u.run.advice.control(engine.Fresh(client),key,task,records)
                    saved = json.loads((args.out/engine.NAME/(key+".json")).read_bytes())
                    assert saved["policy"]==FINGERPRINT
                    expected = saved["answers"][0 if row["wave"]=="completion" else "v41"]
                    assert f.sha(text)==expected
                else:
                    replay = full.Tagged(client,history,model,key,"QAMC")
                    text = full.qamc(replay,key,task,records)["text"]
                    saved = json.loads((args.out/(full.NAME+"-QAMC-write")/(key+".json")).read_bytes())
                    assert text==saved["text"] and replay.trace==saved["trace"]
        assert seen and active.issubset(disputed) and disputed.issubset(seen)
        changes[name] = dict(inspected=len(seen),reduced=len(shortened),
                             disputed_exclusions=len(disputed),changed=len(active))
        print(name,changes[name],flush=True)
    return changes


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("private",type=Path)
    result = audit(p.parse_args().private.resolve())
    Path(__file__).with_suffix(".json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")

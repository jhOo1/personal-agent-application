"""Experimental optional advice after an inconclusive reread. No changes to deployed requests."""
import unified
import role_instruction_run as direct


def request(client, key, task, records, state):
    """Preserve verified uses. Only a selected singleton with no verified use can be advisory."""
    if (unified.branch(task, records) != "reconsider" or
            not unified.preference_priority.should_read(state.action, state.order, len(records))):
        return unified.request(client, key, task, records, state)
    candidate = unified.checks.authority.candidate
    _, packet, _ = candidate.compile_policy(client, key, task, records)
    verified = unified.preference_priority.replacement(state.action, state.order, records, lambda:packet)
    prompt, view = candidate.action.writer(packet, "use")
    if verified is not None:
        return unified.wire(prompt, view, 8192)
    return direct.alternatives(prompt,view,records)["optional"]


def replay(args):
    """Verify that the experimental switch recreates each evaluated writer input byte-for-byte."""
    import advice_review_run as check
    from support_results import load
    cases,_ = check.prepare(args)
    others,_ = direct.prepare(args)
    cache = check.local_client(args.out)
    votes = load("priority")
    aux = {r["label"]:r for r in load("intent")["rows"]}
    for k,(body,_,_,controls) in cases.items():
        meta = votes[k] if controls else aux[k]
        client = check.trial.previous.Fresh(cache) if controls else check.trial.Trial(cache,k)
        mem = [dict(memory_id=s,text=x) for s,x in body["records"].items()]
        state = unified.Incumbent(action=meta["action"],order=meta["order"])
        observed = request(client,k,body["assignment"],mem,state)
        expected = (controls or others[k][0])["optional"]
        check.require(observed==expected,"Different optional writer input")
    print("Verified",len(cases),"experimental requests")


if __name__=="__main__":
    from argparse import ArgumentParser
    from pathlib import Path
    p = ArgumentParser(description=__doc__)
    for arg in ("root","out","assets"):
        p.add_argument(arg,type=Path)
    replay(p.parse_args())

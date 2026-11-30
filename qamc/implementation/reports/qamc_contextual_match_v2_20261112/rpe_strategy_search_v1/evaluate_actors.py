"""Run same-settings Actor candidates and both immutable RPEval score adapters."""
from collections import Counter

from trial import ACTOR, TRACKS, q, support


FIELDS = ("status", "match", "matched", "positions", "OPB", "UPB", "FM", "severity")


def evaluate(namespace, jobs, service, cases, judge):
    root = namespace / "private"
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    call = support["stage"]
    call.__globals__.update(RUN=namespace, PRIVATE=root, DETAIL=ACTOR, FIGURE=TRACKS[1])
    actors = call(ACTOR,jobs,service,True)
    answers = {k:r["answer"] for k,r in actors.items() if r["status"]=="OK" and r.get("answer")}
    scores = {k:{} for k in jobs}
    unresolved = sum(r["status"] in ("UNISSUED","PENDING_DELIVERY_UNKNOWN") for r in actors.values())
    call.__globals__.update(DETAIL=TRACKS[0])
    for track in (() if unresolved else TRACKS):
        replies = call(track,{k:judge(k[0],ans,track) for k,ans in answers.items()},service,True)
        for k,reply in replies.items():
            score = q.links["score"](reply,cases[k[0]]["positions"],track)
            scores[k][track] = {f:score[f] for f in FIELDS if f in score}
    rows = [
        dict(uid=u,strategy=s,stratum=cases[u]["stratum"],history_open=cases[u]["history_open"],
             positions=cases[u]["positions"],status=actors[u,s]["status"],
             answer_sha256=q.sha(answers[u,s]) if (u,s) in answers else None,scores=scores[u,s])
        for u,s in jobs
    ]
    ledger = [q.read(p) for p in namespace.glob("*/visible/*/record.json")]
    result = dict(rows=rows,actors_unresolved=unresolved,physical=len(ledger),
                  stages=Counter(r["unit"]["stage"] for r in ledger),
                  transport=Counter(r["status"] for r in ledger),
                  retries=sum(r.get("automatic_retries",0) for r in ledger),
                  known_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
                  unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger))
    return result, answers

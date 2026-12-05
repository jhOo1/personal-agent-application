"""Compare two fixed reader orders and bound further per-task call savings."""
from collections import Counter, defaultdict
import json
from unittest.mock import patch

from deployment_cost import measure
from replay import HERE, read
import serve_scheduled


def replay_order(first):
    original = serve_scheduled.grounded

    def ordered(task, sources, callback, **kwargs):
        assert kwargs == {"first": "IPE"}
        return original(task, sources, callback, first=first)

    writers, upstream = {}, {}
    with patch.object(serve_scheduled, "grounded", ordered):
        stats = measure(serve_scheduled.generate, writers, upstream)
    costs = Counter({uid: 1 for uid in writers})
    for uid, stage in upstream:
        costs[uid] += 1
    return stats, writers, upstream, costs


def main():
    a, aw, au, ac = replay_order("IPE")
    b, bw, bu, bc = replay_order("MLE")
    assert aw == bw and len(aw) == 216
    assert json.loads(json.dumps(a)) == read(HERE / "SCHEDULED_REPLAY.json")["scheduled"]
    assert all(au[k] == bu[k] for k in au.keys() & bu.keys())
    assert all(stage in {"IPE","MLE"} for _, stage in au.keys() ^ bu.keys())
    domains = {uid: value[0] for (uid, _), value in (au | bu).items()}
    # Direct-to-writer tasks issue no upstream calls; read their public panel labels only offline.
    from replay import ROOT
    cards = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    out = defaultdict(Counter)
    for uid in aw:
        domain = cards[uid]["domain"]
        assert domains.get(uid, domain) == domain
        x,y = ac[uid],bc[uid]
        out[domain].update(tasks=1, ipe_calls=x, mle_calls=y, hindsight_min=min(x,y),
                           ipe_cheaper=int(x<y), mle_cheaper=int(x>y), equal=int(x==y))
    assert {d:v["mle_calls"] for d,v in out.items()} == b["total_calls"]
    print(json.dumps(dict(identical_writer_requests=len(aw), by_domain=out), indent=2, sort_keys=True))

if __name__ == "__main__":
    main()

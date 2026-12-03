"""Locate the crossover's deployment coverage without reading scores or sending model calls."""
import json
from collections import Counter
from pathlib import Path
import sys
from runpy import run_path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from trial import ROOT, READ, PIN, trace, sha, sources
sys.path.insert(0,str(HERE.parent/'b2_packet_state_policy_v1'))
import generate
from compact_terminal import build_writer


def scan():
    pin=READ(PIN)
    compact={pin['bodies'][h]['messages'][0]['content'] for u,a,h in pin['grid'] if a=='QS'}
    assert len(compact)==1
    panel=READ(ROOT/'b2_direct_packet_v1/private/FROZEN.json')
    cache=READ(ROOT/'b2_full_release_evaluation_v1/private/candidate_cache.json')
    assert sha(panel)==READ(HERE.parent/'b2_direct_packet_v1/REGISTRATION.json')['freeze']
    assert sha(cache)==READ(HERE.parent/'b2_full_release_evaluation_v1/REGISTRATION.json')['development_cache']
    jobs={}
    counts=Counter()
    strata=Counter()
    eligible_grid={u:h for u,a,h in pin['grid'] if a=='QS'}
    for u,c in panel['cards'].items():
        domain=c['domain']
        counts[domain,'assigned']+=1
        branch=cache[u]
        assert sha([c['task'],c['sources']])==branch['input']
        ref=branch['draws']['1'].get('Writer')
        if not ref:
            counts[domain,'missing_upstream']+=1
            continue
        record=READ(trace.REPO/ref)
        wire=READ((trace.REPO/ref).with_name('request.json'))
        assert record['request_sha256']==sha(wire) and record['reference_config_sha256']==pin['service']
        target=build_writer(wire,next(iter(compact)))
        if target==wire:
            counts[domain,'unchanged']+=1
            continue
        counts[domain,'changes']+=1
        strata[domain,c['stratum']]+=1
        if u in eligible_grid:
            assert eligible_grid[u]==sha(target)
            counts[domain,'within_factorial']+=1
        jobs[u]=target
    refs,gaps=sources(jobs,pin['service'],panel['cards'])
    assert not gaps.get('index_hits_without_receipt_files')
    print(json.dumps({'coverage':{d:{k:v for (dd,k),v in counts.items() if dd==d} for d,_ in counts},
                      'row_strata':{str(k):v for k,v in strata.items()},'unique_wire_count':len({sha(w) for w in jobs.values()}),
                      'archived_unique_writers':len(refs),'unmeasured':len(set(sha(w) for w in jobs.values())-set(refs)),
                      'new_requests':0},ensure_ascii=False,indent=2))

if __name__=='__main__':
    scan()

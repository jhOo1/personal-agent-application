"""Bound both RPEval templates jointly using archived B2 answers and exact author frames."""
from collections import Counter
import json
from pathlib import Path
import sys

from closure_comparators import load_rows, offline
from composition_policy import registration
from composition_replay import ARMS, OPEN, PRIVATE, TRACKS, deliveries, historical_rpe, parse, require
from wide_development import READ

HERE = Path(__file__).resolve().parent
POLICIES = (*ARMS[:3], 'CLOSED_E')
REFERENCES = ('NATIVE', 'RPR_PAPER_FULL', 'MEMGATE', 'DIET_COUNT')


def pareto(points):
    result = []
    best_f = -1
    for detail, figure in sorted(set(points), reverse=True):
        if figure > best_f:
            result.append((detail, figure))
            best_f = figure
    return result


def frontier(choices):
    result = [(0,0)]
    changed = 0
    for raw in choices:
        available = pareto(raw)
        changed += len(set(raw))>1
        result = pareto([(d+a, f+b) for d,f in result for a,b in available])
    return result, changed


def compare(points, target):
    # A single archived answer per task must serve both scoring templates.
    remaining = [max(0, target[0]-d)+max(0, target[1]-f) for d,f in points]
    return {
        'simultaneously_reachable': min(remaining)==0,
        'minimum_combined_shortfall': min(remaining),
        'best_minimum_margin': max(min(d-target[0], f-target[1]) for d,f in points),
    }


def totals(roster, cells, method):
    return tuple(sum(cells[uid, method][i] for uid in roster) for i in range(2))


def summarize(cohort, cards, cells):
    methods=(*POLICIES,*REFERENCES)
    shared = [u for u in cohort if all(cells[u,a] is not None for a in methods)]
    if not shared:
        raise ValueError('No common grading intersection')
    observed = {a:totals(shared,cells,a) for a in methods}
    stock = [[cells[u,a] for a in POLICIES] for u in shared]
    points, changed = frontier(stock)
    return {
        'assigned_tasks':len(cohort), 'common_tasks':len(shared),
        'assigned_groups':len({cards[u]['group'] for u in cohort}),
        'common_groups':len({cards[u]['group'] for u in shared}),
        'common_positions':sum(cards[u]['positions'] for u in shared),
        'tasks_with_measured_option_score_difference':changed,
        'method_totals':observed,
        'both_template_oracle_frontier':points,
        'reference_tests':{a:compare(points,observed[a]) for a in REFERENCES},
        'position_order':list(TRACKS),
    }


def score(card,row):
    vals=[parse(row,card,track) for track in TRACKS]
    return None if any(v is None for v in vals) else tuple(v['primary'] for v in vals)


def main():
    sys.addaudithook(offline)
    reg, routes = registration()
    cards, exported, _, proof = deliveries(routes,READ(PRIVATE/'SETTLED.json'),READ(OPEN/'SETTLED.json'))
    archive_cards, archive, closure_pin = load_rows(False)
    require(cards.keys()==archive_cards.keys(), 'Archives differ from the authorized development roster')
    league, _, _ = historical_rpe(cards)
    rpe={u:c for u,c in cards.items() if c['domain']=='RPEval'}
    values={}
    for u,c in rpe.items():
        o=archive_cards[u]
        require(all(o[k]==c[k] for k in ('sources','positions','score_frames','domain','stratum','group')),
                'Different candidate sources or score frames')
        require(archive[u,'DYNAMIC']['answer_sha256']==exported[u,ARMS[0]]['answer_sha256'],
                'Different archived ordinary writer delivery')
        for a in POLICIES:
            values[u,a]=score(c,archive[u,a] if a=='CLOSED_E' else exported[u,a])
        for a in REFERENCES:
            variants = [league[t].get((u,a)) for t in TRACKS]
            values[u,a]=None if any(v is None for v in variants) else tuple(v['primary'] for v in variants)
    strata = {'all':list(rpe)}
    for s in ('all_A','B_only','contains_C'):
        strata[s]=[u for u,c in rpe.items() if c['stratum']==s]
    report={'composition_registration':reg['full_assignment_digest'],'fixed_closure':closure_pin,
            'source_settlements':proof['source_settlement_digests'],
            'new_requests':0,'policies':list(POLICIES),
            'scope':{s:summarize(ids,rpe,values) for s,ids in strata.items()}}
    value=json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n'
    path=HERE/'FRONTIER.json'
    if not path.exists():
        path.write_text(value)
    require(value==path.read_text(),'Stored joint archive frontier differs')
    print(value)


if __name__ == '__main__':
    main()

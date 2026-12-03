"""Measure the room for fixing delivery by selecting between the two archived writer outputs."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / 'runs' / HERE.parent.name


def read(path):
    return json.loads(path.read_bytes())


def main():
    cards = read(ROOT / 'b2_direct_packet_v1/private/FROZEN.json')['cards']
    scores = read(ROOT / 'b2_packet_writer_cross_v1_deployment/private/SETTLED.json')['scores']
    references = read(HERE.parent / 'b2_same_task_delivery_v1/PAIRED_ROWS.json')
    grades = {}
    families, inputs = {}, {}
    for (uid, c), ref in zip(sorted((u,cards[u]) for u in scores), references, strict=True):
        n = c['positions']
        task = json.dumps(c['task'],sort_keys=True)
        full = json.dumps([c['task'],c['sources']],sort_keys=True)
        assert (families.setdefault(task,len(families)+1),inputs.setdefault(full,len(inputs)+1),
                n,c['stratum']) == (ref['family'],ref['input_group'],ref['positions'],ref['stratum'])
        row = dict(ref['scores'])
        for method in ('base','candidate'):
            row[method] = [None if (v:=scores[uid][method].get(t)) is None else v['matched']
                           for t in ('DetailedJudge','Figure14Judge')]
        assert row['base'] == row['CONSENSUS_EMPTY_NATIVE']
        grades[uid] = {m: None if None in values else values == [n,n] for m,values in row.items()}

    pairs = [(u,v) for u in scores if cards[u]['stratum']=='all_A' for v in scores
             if cards[v]['stratum']!='all_A' and cards[u]['task']==cards[v]['task']
             and cards[u]['sources']!=cards[v]['sources']]
    assert len(pairs) == 114
    def measure(methods):
        common = [(u,v) for u,v in pairs if all(grades[x][m] is not None for x in (u,v) for m in methods)]
        successes = {m:sum(all(grades[x][m] for x in p) for p in common) for m in methods}
        attainable = Counter()
        groups = {}
        for u,v in common:
            a,b = (any(grades[x][m] for m in methods) for x in (u,v))
            category = ('both_attainable' if a and b else 'only_all_A' if a else
                        'only_applicable' if b else 'neither')
            attainable[category]+=1
            groups.setdefault(cards[u]['group'],Counter())[category]+=1
        return {'pairs':len(common),'distinct_answers':len({u for p in common for u in p}),
                'first_side_groups':len(groups),'joint':successes,'oracle_breakdown':dict(attainable)}
    methods = ['base','candidate','RPR_PAPER_FULL','RELEASED_MEMADAPTER','DIET_COUNT','GENERAL_ONE']
    print(json.dumps({'assigned_pairs':len(pairs),'two_writers':measure(methods[:2]),
                      'six_methods':measure(methods)},indent=2,sort_keys=True))


if __name__=='__main__':
    main()

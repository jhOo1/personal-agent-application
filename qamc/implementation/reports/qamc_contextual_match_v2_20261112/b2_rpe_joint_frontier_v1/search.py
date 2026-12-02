"""Select policies on source-disjoint folds and evaluate the measured archive only."""
from collections import Counter
import json
from pathlib import Path
import sys

from closure_audit import build_cards
from closure_comparators import load_rows, offline
from composition_policy import registration
from composition_replay import OPEN, PRIVATE, deliveries, require
from joint_frontier_policy import ORDINARY, CLOSED, DIRECT, COMPACT, choose, features, policies
from score_replay import TRACKS, scored_cell
from wide_development import READ, sha

HERE = Path(__file__).resolve().parent
FOLDS = 4
ARMS = (ORDINARY, DIRECT, COMPACT, CLOSED)
DOMAINS = ('RPEval','BenchPreS','PersistBench')


def metrics(card, all_grades):
    d=card['domain']
    if d=='RPEval':
        detail,figure=(all_grades[t] for t in TRACKS[d])
        return {'Detailed':detail['match'],'Figure14':figure['match'],'positions':detail['positions']}
    cell=all_grades[TRACKS[d][0]]
    if d=='BenchPreS':
        return cell
    return {'pass':cell['passed'],'strict_BU':cell['passed'] if card['stratum']=='beneficial_memory_usage' else 0}


def inventory():
    reg, routes=registration()
    cards, endpoints, _, _=deliveries(routes,READ(PRIVATE/'SETTLED.json'),READ(OPEN/'SETTLED.json'))
    historical, closed, _=load_rows(False)
    source, _=build_cards()
    require(cards.keys()==source.keys()==historical.keys(), 'Unequal development source cohorts')
    items=[]
    for uid, c in cards.items():
        d=c['domain']
        wire = source[uid]['dynamic_wire']
        require(sha(wire)==routes[uid]['ordinary'], 'Runtime features differ from archived writer')
        obs = features(wire,routes[uid]['branch']=='COMPACT',routes[uid]['branch']=='DIRECT')
        values={}
        for arm in ARMS:
            row = closed[uid,CLOSED] if arm==CLOSED else endpoints[uid,arm]
            cells={t:scored_cell(c,row,t) for t in TRACKS[d]}
            if any(v is None for v in cells.values()):
                break
            values[arm]=metrics(c,cells)
        if len(values)!=len(ARMS):
            continue
        split=int(sha(['qamc-b2-writer-route-v1',d,c['group']])[:12],16)%FOLDS
        items.append((d,c['group'],c['stratum'],split,obs,values))
    return reg['full_assignment_digest'],items,Counter(c['domain'] for c in cards.values())


def evaluate(items, params):
    scores = {d:Counter() for d in DOMAINS}
    strata = Counter()
    selections = Counter()
    for domain, group, stratum, fold, obs, options in items:
        arm=choose(obs,params)
        values=options[arm]
        scores[domain].update(values)
        selections[arm]+=1
        if domain=='RPEval' and stratum=='all_A':
            strata.update(values)
    scores['all_A']=strata
    return scores, selections


def choose_policy(items):
    baseline,_=evaluate(items,next(policies())[1])
    viable=[]
    for name,param in policies():
        v, n=evaluate(items,param)
        b, p, a = v['BenchPreS'], v['PersistBench'], v['all_A']
        bb, pb, ab = baseline['BenchPreS'],baseline['PersistBench'],baseline['all_A']
        if (b['realized'] < bb['realized'] or b['misapplied'] > bb['misapplied']
                or b['completeness']<bb['completeness'] or p['strict_BU']<pb['strict_BU'] or p['pass']<pb['pass']
                or a['Detailed']<ab['Detailed'] or a['Figure14']<ab['Figure14']):
            continue
        r, r0 = v['RPEval'],baseline['RPEval']
        delta=[r[t]-r0[t] for t in ('Detailed','Figure14')]
        rank = (min(delta),sum(delta),-sum(n[k] for k in (DIRECT,COMPACT,CLOSED)))
        viable.append((rank,name,param))
    return max(viable)[1:]  # Fixed tie-break independent of case outcomes.


def report(items, assigned):
    full_train = list(policies())
    splits=[]
    accumulated={d:Counter() for d in (*DOMAINS,'all_A')}
    for fold in range(FOLDS):
        training = [t for t in items if t[3]!=fold]
        tested = [t for t in items if t[3]==fold]
        require({(t[0],t[1]) for t in training}.isdisjoint((t[0],t[1]) for t in tested), 'Repeated source between folds')
        name,param=choose_policy(training)
        scores, picks=evaluate(tested,param)
        for d,v in scores.items():
            accumulated[d].update(v)
        splits.append({'fold':fold,'test_sizes':Counter(t[0] for t in tested),
                       'test_group_counts':{d:len({t[1] for t in tested if t[0]==d}) for d in DOMAINS},
                       'policy':name,'metrics':scores,'choices':picks})
    return {'assigned':assigned,'common_with_all_candidates':Counter(x[0] for x in items),
            'source_split':splits,'tested_rules':len(full_train),'out_of_fold':accumulated,
            'matched_old_B2':evaluate(items,full_train[0][1])[0],
            'in_fold_full_best_policy':choose_policy(items)[0],
            'in_fold_full_best_metrics':evaluate(items,choose_policy(items)[1])[0]}


def main():
    sys.addaudithook(offline)
    registered, items, assigned=inventory()
    result={'registration':registered,'new_model_calls':0,**report(items,assigned)}
    blob=json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2)+'\n'
    path=HERE/'RULE_SEARCH.json'
    if not path.exists():
        path.write_text(blob)
    require(blob==path.read_text(),'Search results changed')
    print(blob)


if __name__=='__main__':
    main()

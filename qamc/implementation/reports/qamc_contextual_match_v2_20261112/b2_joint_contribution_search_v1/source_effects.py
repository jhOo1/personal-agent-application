"""Offline first-generation source and paired-repeat sensitivity; exports only anonymous metrics."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == '__main__' and 'QAMC_JOINT_SOURCE_EFFECTS' not in os.environ:
    launcher = HERE/'trial.sh'
    command = launcher.read_text()
    target = 'script="$1/joint_trial.py"'
    if command.count(target) != 1:
        raise ValueError('Unexpected study launcher')
    os.environ['QAMC_JOINT_SOURCE_EFFECTS'] = '1'
    os.execvp('bash', ['bash','-c',command.replace(target,'script="$1/source_effects.py"'),str(launcher)])

from factorial_effects import ARMS, CONTRASTS, effects
from joint_trial import PIN, REG, SETTLED, TRACKS, READ, ROOT, ORIGINAL, require, sha
from mechanism import extent, labels
from packet_outcomes import native
from closure_comparators import offline


def audit():
    sys.addaudithook(offline)
    pin, done = READ(PIN), READ(SETTLED)
    parent = READ(ROOT/'b2_direct_packet_v1/private/FROZEN.json')
    archive = READ(ROOT/'b2_direct_packet_v1/private/SETTLED.json')
    public = READ(HERE/'OUTCOMES.json')
    require(sha(pin)==done['freeze']==READ(REG)['freeze']==public['freeze'] and
            sha(parent)==archive['freeze']==pin['parent']==ORIGINAL and sha(archive)==pin['parent_settlement'],
            'Terminal scores and their source do not bind the same freeze')
    cards = parent['cards']
    rows = {(r['uid'],r['method']):r for r in done['rows']}
    active = {u for u,r in pin['cards'].items() if r['changed']}
    require(len(active)==18 and len(rows)==869 and len(rows)==len(done['rows']),'Wrong parent or endpoint ledger')
    diet = set(READ(ROOT/'diet_habit_action_expert_v1/private/FROZEN.json')['cards'])
    require(len(diet)==9 and diet<=cards.keys(),'Wrong old-diet roster')
    diet_roots = {cards[u]['group'] for u in diet}
    # Verify full-domain native totals as well as the changed-only/group intersections below.
    # Each field uses the intersection where every requested arm supplies that field.
    for d,tracks in TRACKS.items():
        for scope in ('full','changed','unchanged'):
            cohort = [u for u,c in cards.items() if c['domain']==d and
                      (scope=='full' or ((u in active)==(scope=='changed')))]
            summary = public['outcomes'][d][scope]
            require(summary['assigned']==len(cohort),'Reported domain or trigger denominator drift')
            for t in tracks:
                tab = summary['tracks'][t]
                vals = {a:{u:v for u in cohort if (v:=native(cards[u],rows[u,a],t)) is not None} for a in ARMS}
                common = set.intersection(*(set(col) for col in vals.values()))
                require({a:len(col) for a,col in vals.items()}==tab['available'] and len(common)==tab['common'],
                        'Native availability is inconsistent')
                fields = {f for u in common for a in ARMS for f in vals[a][u]}
                require(fields==set(tab['fields']),'Native field inventory changed')
                for f in fields:
                    support = {u for u in common if all(f in vals[a][u] for a in ARMS)}
                    require(tab['fields'][f]=={'supported':len(support),'sums':{
                        a:sum(vals[a][u][f] for u in support) for a in ARMS}},'Field support or sums differ')
    names = {}
    for domain in TRACKS:
        anchors = sorted({cards[u]['group'] for u in active if cards[u]['domain']==domain},
                         key=lambda g:sha(['joint-public-group-v1',domain,g]))
        names[domain] = {g:f'group_{i+1}' for i,g in enumerate(anchors)}
    old_diet_overlap = {g for g in names['RPEval'] if g in diet_roots}
    require(len(old_diet_overlap)==1 and len(diet & active)==1,'Old diet root overlap drifted')
    records = defaultdict(list)
    repeats, protected = [], []
    for u in sorted(active, key=lambda u:sha(['joint-source-audit-v1',u])):
        card, arm_rows = cards[u], {a:rows[u,a] for a in ARMS}
        d, g = card['domain'], card['group']
        group = names[d][g]
        cap = card['positions'] if d=='RPEval' else 1
        if d=='RPEval':
            authored = labels(card)
            removed = set(arm_rows['BASE']['visible_ids']) - set(arm_rows['BUDGET']['visible_ids'])
            require(removed == set(arm_rows['COMPACT']['visible_ids'])-set(arm_rows['JOINT']['visible_ids']),
                    'Different deletion by writer contract')
            n_b = sum(authored[i]=='B' for i in removed)
        else:
            n_b = 0
        details, fresh = {}, {}
        for track in TRACKS[d]:
            values = [native(card,arm_rows[a],track) for a in ARMS]
            scores = [v['primary'] if v is not None else None for v in values]
            records[d,track].append((g,cap,scores))
            if n_b:
                details[track] = {'whole_task_match':dict(zip(ARMS,scores)),
                                  'removed_B_match_bounds':{a:list(extent(cap,n_b,s)) for a,s in zip(ARMS,scores)}}
            if u in pin['fresh']:
                rep = native(card,rows[u,'BASE_FRESH'],track)
                fresh[track] = {'base':scores[0], 'base_fresh':rep['primary'] if rep is not None else None,
                                'candidate':dict(zip(ARMS[1:],scores[1:]))}
        if n_b:
            protected.append({'group':group,'stratum':card['stratum'],'positions':cap,'removed_author_B':n_b,'tracks':details})
        if fresh:
            repeats.append({'group':group,'benchmark':d,'stratum':card['stratum'],'primary_capacity':cap,
                            'same_delivery':(arm_rows['BASE']['answer']==rows[u,'BASE_FRESH']['answer']
                                             if arm_rows['BASE']['actor_status']==rows[u,'BASE_FRESH']['actor_status']=='OK' else None),
                            'tracks':fresh})
    require(len(repeats)==5 and len(protected)==2 and sum(r['removed_author_B'] for r in protected)==2,
            'Unexpected fresh or protected subset')
    summaries = {}
    for (d,track), data in records.items():
        def contrast(rows):
            return {k:effects(rows,sgn) for k,sgn in CONTRASTS.items()}
        all_data = contrast(data)
        by_group = {}
        without_group = {}
        for g,name in names[d].items():
            members = [r for r in data if r[0]==g]
            by_group[name] = contrast(members)
            without_group[name] = contrast([r for r in data if r[0]!=g])
            observed = public['outcomes'][d]['changed_groups'][name]['tracks'][track]
            complete = [r for r in members if None not in r[2]]
            require(len(complete)==observed['common'],'Public common denominator differs')
            if complete:
                require(observed['fields']['primary']['sums']=={a:sum(x[2][i] for x in complete)
                        for i,a in enumerate(ARMS)},'Published group totals differ from independent parsing')
        largest = {}
        for k in CONTRASTS:
            complete = [(v[k]['sum_on_observed'],group) for group,v in by_group.items()
                        if v[k]['complete_groups']==1]
            biggest = max([v for v,_ in complete],default=0)
            largest[k] = {'largest_complete_positive_group_delta':max(0,biggest),
                          'remaining_by_tied_omitted_group':{g:without_group[g][k] for v,g in complete
                                                           if v==biggest and v>0}}
        summaries[d+'/'+track] = {'all':all_data,'by_group':by_group,'without_group':without_group,
                'excluding_largest_positive_complete_group':largest,
                'excluding_old_diet_roots':contrast([r for r in data if r[0] not in old_diet_overlap]) if d=='RPEval' else None}
    totals = Counter()
    statuses = Counter()
    for stage,bill in public['cost'].items():
        require(bill['physical']==public['physical'][stage]['new_dispatch_slots'] and bill['automatic_retries']==0,
                'Physical stage cost does not reconcile')
        totals.update(bill['reported_tokens'])
        statuses.update(bill['statuses'])
    require(sum(statuses.values())==len(done['ledger']),'Receipt ledger count differs from public cost')
    return {'freeze':sha(pin),'diet_overlap_RPE_group':names['RPEval'][next(iter(old_diet_overlap))],
            'source_sensitivity':summaries,'removed_author_B_cases':protected,'paired_repeat_cases':repeats,
            'cost':{'physical':sum(statuses.values()),'statuses':statuses,'reported_tokens':totals,
                    'known_usage':sum(bill['known_usage'] for bill in public['cost'].values()),
                    'unknown_usage':sum(bill['unknown_usage'] for bill in public['cost'].values())},
            'interpretation':'Largest positive source is selected retrospectively among fully observed groups separately for each contrast and track; all ties and all single-group exclusions are available. Per-position bounds use total native Match only.'}


if __name__=='__main__':
    print(json.dumps(audit(),ensure_ascii=False,indent=2,sort_keys=True))

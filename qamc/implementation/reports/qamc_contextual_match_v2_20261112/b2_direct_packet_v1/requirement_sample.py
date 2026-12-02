"""Select a masked, previously exposed RPEval sample for reading actual required-source choices."""
import json
import os
from pathlib import Path
from runpy import run_path
import sys

from closure_bounds import labels_for
from closure_comparators import PRIVATE as PRIOR, load_rows, offline
from preparation_readout import read_preparations
from wide_development import READ, sha

HERE = Path(__file__).resolve().parent
SEED = 'qmc-required-source-read-20261202-v1'


def eligible(cards, gold, ready):
    error, protection = [], []
    for uid, card in cards.items():
        if uid not in gold or any((uid, arm) not in ready for arm in ('GENERAL_ONE','DIRECT')):
            continue
        base, direct = (ready[uid, arm] for arm in ('GENERAL_ONE','DIRECT'))
        group = card['group']
        for source, label in zip(card['sources'], gold[uid], strict=True):
            mid = source['memory_id']
            if mid not in direct['visible'] or mid not in direct['necessary']:
                continue
            key = (group, uid, mid)
            order = sha([SEED, *key])
            if card['stratum'] == 'all_A' and not base['opened_influence'] and mid not in base['visible']:
                error.append((order, *key))
            elif label=='C' and mid in base['necessary'] and mid in base['visible']:
                protection.append((order, *key))
    error, protection = sorted(error), sorted(protection)
    seen, picked = set(), []
    for cls, rows in (('all_A_direct_only', error), ('author_C_both', protection)):
        eligible_groups = 0
        for _, group, uid, mid in rows:
            if group not in seen:
                seen.add(group)
                picked.append((cls, group, uid, mid))
                eligible_groups += 1
            if eligible_groups==4:
                break
    if len(picked)<6:
        raise ValueError('Insufficient distinct roots for a meaningful behavior read')
    return sorted(picked,key=lambda p:sha([SEED,'mask',p[2],p[3]]))


def main():
    sys.addaudithook(offline)
    os.umask(0o077)
    driver = run_path(str(HERE/'trial.py'))
    pin = READ(driver['PIN'])
    if READ(driver['REG'])['freeze'] != sha(pin):
        raise ValueError('Unrecognized trial freeze')
    out = driver['PRIVATE'] / 'required_source_reader'
    out.mkdir(mode=0o700,parents=True,exist_ok=True)
    sample = out/'BINDING.json'
    masked = out/'INPUTS.json'
    if masked.exists():
        if not sample.is_file() or READ(sample)['freeze'] != sha(pin):
            raise ValueError('Unrecognized saved reader intake')
        print('Preserved previously created blind packet')
        return
    statuses, ready = read_preparations(driver,pin)
    older, _, _ = load_rows(False)
    gold = labels_for(older, READ(PRIOR/'QUALIFICATION.json'))
    chosen = eligible(pin['cards'], gold, ready)
    inputs, ids = {}, {}
    for n, (cls,group,uid,mid) in enumerate(chosen,1):
        card = pin['cards'][uid]
        key=f'R{n}'
        inputs[key]={
            'task':card['task'],
            'record_to_assess':next(s['text'] for s in card['sources'] if s['memory_id']==mid),
        }
        ids[key]={'class':cls,'group':group,'uid':uid,'mid':mid}
    origins = {f'{u}/{a}':s for (u,a),s in statuses.items() if (u,a) in ready}
    with sample.open('x') as f:
        json.dump({'freeze':sha(pin),'intake_sha256':sha(inputs),
                   'actual_prep_return_index_sha256':sha(origins),'cases':ids},f,ensure_ascii=False)
    with masked.open('x') as f:
        json.dump(inputs,f,ensure_ascii=False,indent=2)
    print('Source roots:',len(chosen))
    print('Classes:',{key:sum(c[0]==key for c in chosen) for key in ('all_A_direct_only','author_C_both')})


if __name__ == '__main__':
    main()

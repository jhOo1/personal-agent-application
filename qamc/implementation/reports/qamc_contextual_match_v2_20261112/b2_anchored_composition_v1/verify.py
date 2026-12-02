"""Replay source-anchored composition on the registered 216-task development panel."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
import sys

from anchored_composition import BASE, ALT, accept
from closure_bounds import labels_for
from closure_comparators import PRIVATE as OLD, load_rows, offline
from preparation_readout import read_preparations
from score_replay import TRACKS, scored_cell
from wide_development import READ, sha

HERE = Path(__file__).resolve().parent


def assignments(driver, pin, labels):
    _, available = read_preparations(driver,pin)
    if len(available)!=432:
        raise ValueError('No complete registered preparation panel')
    cohorts, assignment = defaultdict(Counter), {}
    for uid,card in pin['cards'].items():
        inputs={a:available[uid,a] for a in (BASE,ALT)}
        selected=accept(inputs[BASE],inputs[ALT])
        assignment[uid]=selected
        first,last=inputs[BASE],inputs[selected]
        removed = first['visible']-last['visible']
        if last['visible']-first['visible']:
            raise ValueError('Composition expanded original evidence unexpectedly')
        scopes = [card['domain'],card['domain']+'/'+card['stratum'],'all']
        for scope in scopes:
            stat=cohorts[scope]
            stat['tasks']+=1
            stat['uses_direct']+=selected==ALT
            stat['removed_sources']+=len(removed)
            if scope!='all' and uid in labels:
                by_id = dict(zip((m['memory_id'] for m in card['sources']),labels[uid],strict=True))
                for a in 'ABC':
                    stat['removed_author_'+a]+=sum(by_id[m]==a for m in removed)
    return assignment,cohorts


def scored(settled,pin,known,domains):
    if settled['freeze']!=sha(pin):
        raise ValueError('Different fresh writer experiment')
    rows={(r['uid'],r['method']):r for r in settled['rows']}
    if len(rows)!=432:
        raise ValueError('Missing endpoints')
    output=defaultdict(Counter)
    for uid,chosen in known.items():
        c=pin['cards'][uid]
        if c['domain'] not in domains:
            continue
        for track in TRACKS[c['domain']]:
            baseline, selected=(scored_cell(c,rows[uid,a],track) for a in (BASE,chosen))
            for scope in (c['domain'],c['domain']+'/'+c['stratum']):
                acc=output[scope+'/'+track]
                acc['allocated']+=1
                acc['direct_selected']+=chosen==ALT
                if baseline is None or selected is None:
                    acc['missing_pairs']+=1
                    continue
                acc['common']+=1
                for m in baseline:
                    if m in selected:
                        acc['B2/'+m]+=baseline[m]
                        acc['COMPOSED/'+m]+=selected[m]
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('register','check','read'))
    parser.add_argument('--rpe-only',action='store_true',help='Replay two fully settled RPEval tracks only')
    args=parser.parse_args()
    action=args.action
    if args.rpe_only and action!='read':
        parser.error('--rpe-only requires read')
    sys.addaudithook(offline)
    driver=run_path(str(HERE.parent/'b2_direct_packet_v1/trial.py'))
    pin=READ(driver['PIN'])
    if READ(driver['REG'])['freeze']!=sha(pin):
        raise ValueError('Study binding changed')
    cards,_,_=load_rows(False)
    labels=labels_for(cards,READ(OLD/'QUALIFICATION.json'))
    known, exposure=assignments(driver,pin,labels)
    result={'study':sha(pin),'pre_score_assignment_sha256':sha(known),
            'candidate_code_sha256':sha((HERE/'anchored_composition.py').read_bytes()),
            'requests_added_by_replay':0,'scope':exposure,
            'deployment_preparations_per_task':2,'deployment_writers_per_task':1}
    out=HERE/'REGISTRATION.json'
    if action=='register' and not out.exists():
        if driver['SETTLED'].exists():
            raise ValueError('Commit rule before reviewing the fresh end-to-end settlement')
        out.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    if READ(out)!=json.loads(json.dumps(result)):
        raise ValueError('Registered decisions do not reproduce')
    if action=='read':
        if args.rpe_only:
            from verify_grade_bindings import GradeBindings, readiness
            tracks=TRACKS['RPEval']
            states={track:readiness(driver,track) for track in tracks}
            if any(state['status']!='ready' for state in states.values()):
                print(json.dumps({'status':'rpe_scoring_incomplete','tracks':states},indent=2))
                return
            settled=driver['execute'](pin,GradeBindings(driver,pin,tracks))
            domains=('RPEval',)
        else:
            settled=READ(driver['SETTLED'])
            domains=tuple(TRACKS)
        result={**result,'matched_fresh_scores':scored(settled,pin,known,domains)}
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))


if __name__=='__main__':
    main()

"""One registered first draw per phase assignment; generation has no evaluation fields."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

from qamc.bace.runtime import runner_lock
from qamc.common import sha
from qamc.contextual_match.usage_observability import UsageObservableSampler
from qamc.transport_helpers import atomic_json, read_reference
from proposals.qamc_protocol_alignment.sampling import sampling_key
from proposals.qamc_protocol_alignment.transport import DispatchControl
from phase_preflight import runtime_check, roster_check
from compare_generators import CANDIDATE
from controls import PARENT, STATIC, generate_control
from generate import generate as candidate
from score_deliveries import score_deliveries

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BASE = HERE.parent / 'b2_packet_state_policy_v1'
RUNS = REPO / 'runs' / HERE.parent.name
PRIVATE = RUNS / HERE.name / 'private'
PACING = RUNS / 'b2_candidate_persist_fr3_v1/private/transport/dispatch.sqlite'
METHODS = {
    'RPEval': [CANDIDATE,PARENT,STATIC,'RPR_PAPER_FULL','RELEASED_MEMADAPTER','DIET_COUNT'],
    'BenchPreS': [CANDIDATE,PARENT,STATIC,'PAPER_SELECTIVITY','STRONG_GATE'],
    'PersistBench': [CANDIDATE,PARENT,STATIC,'SELF_RECHECK','PB_RUBRIC','SELECTED_GEPA'],
}
SPACING = 3.1
ARCHIVE_STUDIES = (
    'compact_writer_phase_v1','shared_task_expert_v1','routed_expert_extension_roster_v1',
    'generalist_compute_control_v1','figure17_memgate_wide_v1','qwen_fixed_judge_wide_v1',
    'persist_selected_crossjudge_fr3_v1','persist_exposure_fr3_v1','benchpres_repeat_matched_v1',
    'benchpres_matched_paper_v1','paper_baseline_validation_156_v1','rpeval_formal_multi_coverage_v1',
    'persist_public_self_recheck_v1','ipe_c_large_panel_v1','b2_rpe_released_memadapter_v1','b2_static_capability_trial_v1',
)

def read(path):
    return json.loads(path.read_bytes())


def fixed(path, value):
    if path.exists():
        if read(path) != value:
            raise ValueError("Previously bound artifact differs: " + path.name)
    else:
        atomic_json(path, value)


def roster():
    p = read(BASE/'PHASE_CHECK_PIN.json')
    runtime_check(p, BASE)
    panel = read(RUNS/'unified_development_panel_v1/private/FROZEN.json')
    layout = roster_check(p,panel)
    if read_reference()[1] != panel['service']:
        raise RuntimeError('Service differs from the frozen panel')
    cards = {u:c for u,c in panel['cards'].items() if c['partition']=='phase_check'}
    reg = dict(protocol=sha((BASE/'PHASE_CHECK_PROTOCOL.md').read_bytes()), candidate=p,
               service=panel['service'], allocation=layout, methods=METHODS, draw=1,
               authorization='user_direct_2026-12-03_phase44_only', workers=20, spacing=SPACING)
    fixed(PRIVATE/'registration.json',reg)
    return cards, reg


def index_archive(cards, service):
    from phase_integrity import ArchiveIndex
    stop_log=read(RUNS/'compact_writer_phase_v1/private/PAUSE_RECEIPTS.json')
    unsent={}
    original=RUNS/'compact_writer_phase_v1/private/General_MANIFEST.json'
    for row in read(original)['units']:
        unit=row['unit']
        unsent[sampling_key(unit)]=(unit['root_id'],unit['stage'])
    exceptions=set()
    for row in stop_log['units']['General']:
        if row['state'].lower() in ('operator_stop_no_dispatch','stop_no_dispatch'):
            uid,stage=unsent[row['unit']]
            exceptions.add((row['unit'],row['wire'],uid,stage))
    if len(exceptions)!=6:
        raise ValueError('Interrupted run no-dispatch count differs from freeze')
    index=ArchiveIndex(service,archive_role,proven_unsent=exceptions)
    for name in ARCHIVE_STUDIES:
        folder = RUNS/name
        if not folder.exists():
            continue
        args = ['rg','--files','--hidden','--no-ignore','-g','samples.sqlite']
        for term in ('seal','holdout','confirm'):
            args += ['-g','!**/*'+term+'*/**']
        q = subprocess.run([*args,'.'], cwd=folder, capture_output=True, text=True)
        if q.returncode not in (0,1):
            raise ValueError('Historical ledger enumeration failed')
        for f in sorted(q.stdout.splitlines()):
            index.add_journal(folder/f,cards,first_replicate=0)
    return index


class Pacing(DispatchControl):
    def cooldown(self):
        cause=sys.exc_info()[1]
        if type(cause).__name__=='SamplingTransportError' and str(cause)=='finish_length':
            return
        super().cooldown()


def archive_role(stage, old):
    if stage==old:
        return True
    if stage.startswith('grade/'):
        return old in stage.split('/')[1:]
    return old in {
        'ExtensionPlan':('SharedPlan','Plan'), 'ExtensionRoute':('MemoryRoute','Route'),
        'PacketPreparation':('General','ExtensionGeneral','GeneralStep1'), 'Writer':('ExtensionActor','PacketWriter','GeneralActor','EmptyWriter','SharedActor'),
    }.get(stage,())


class Dispatch:
    def __init__(self, reg, index):
        self.reg=reg
        self.index=index

    def ask(self,uid,stage,wire,preferred=None):
        if wire['model']!='qwen3.8-flash' or not PACING.exists():
            raise ValueError('Model or shared pacing mismatch')
        h=sha(wire)
        physical_uid=uid if preferred is None else read(preferred)['unit']['root_id']
        identity=sha([uid,stage,h] if preferred is None else [uid,stage,h,str(preferred.relative_to(REPO))])
        binding=PRIVATE/'bindings'/(identity+'.json')
        locks=PRIVATE/'locks'
        locks.mkdir(exist_ok=True)
        with (locks/identity).open('a') as f:
            fcntl.flock(f,fcntl.LOCK_EX)
            if not binding.exists():
                prior=preferred if preferred is not None else self.index.lookup(uid,stage,wire)
                if prior is not None:
                    path=prior
                else:
                    transport=PRIVATE/'transport'
                    protocol={'study':HERE.name,'registration':sha(self.reg),'model':wire['model'],'concurrency':1,
                              'spacing_seconds':SPACING,'automatic_retries':0,'stages':{
                        stage:{k:wire[k] for k in ('temperature','max_tokens')}}}
                    unit={'protocol_sha256':sha(protocol),'method':'SHARED/'+h,'stage':stage,'root_id':uid,'replicate':1}
                    path=transport/'visible'/sampling_key(unit)/'record.json'
                    if not path.exists():
                        sampler=UsageObservableSampler(transport,{'protocol':protocol,'units':[{'unit':unit,'request':wire}]})
                        try:
                            if sampler.reference_sha!=self.reg['service']:
                                raise ValueError('Service mismatch')
                            sampler.control.close()
                            sampler.control=Pacing(PACING,SPACING)
                            try:
                                sampler.perform(unit,wire)
                            except RuntimeError:
                                if not path.exists():
                                    raise
                        finally:
                            sampler.close()
                r=read(path)
                if r['request_sha256']!=h or read(path.with_name('request.json'))!=wire or r['unit']['root_id']!=physical_uid or r['reference_config_sha256']!=self.reg['service']:
                    raise ValueError('Source/wire/service binding failed')
                fixed(binding,dict(uid=uid,stage=stage,request_sha256=h,receipt_id=str(path.relative_to(REPO)), physical_uid=physical_uid, physical_stage=r['unit']['stage']))
            rec=read(binding)
            path=REPO/rec['receipt_id']
            r=read(path)
            if r['request_sha256']!=h or r['unit']['root_id']!=physical_uid or r['reference_config_sha256']!=self.reg['service'] or read(path.with_name('request.json'))!=wire:
                raise ValueError('Retained binding failed')
            return {**rec,'status':r['status'],'answer':read(path.with_name('response.json'))['answer'] if r['status']=='OK' else None}


def work(c,method,dispatch,action,context=None):
    u=c['uid']
    filename=sha([u,method])+'.json'
    path=PRIVATE/'deliveries'/filename
    def cb(stage, wire):
        preferred=None
        if action=='generate' and method not in (CANDIDATE,PARENT,STATIC):
            from opponent_archive import first_receipt
            preferred=first_receipt(c,method,stage,wire,dispatch.reg['service'])
            if preferred is not None:
                preferred=Path(preferred).resolve()
                if not preferred.is_relative_to(REPO) or preferred.name!='record.json':
                    raise ValueError('Invalid registered comparator receipt path')
        reply=dispatch.ask(u,stage,wire,preferred)
        recorded[stage]={k:reply[k] for k in ('request_sha256','receipt_id','status')}
        return reply
    recorded={}
    if action=='generate':
        if path.exists():
            return
        if method==CANDIDATE:
            result=candidate(c['task'],c['sources'],cb)
        elif method in (PARENT,STATIC):
            result=generate_control(c['task'],c['sources'],cb,method)
        else:
            import opponents
            result=opponents.generate({k:c[k] for k in ('uid','domain','task','sources')},method,cb)
        fixed(path,{'uid':u,'method':method,'input':sha([c['task'],c['sources']]),'registration':sha(dispatch.reg),
                    'bindings':recorded,**result})
        return
    scored=PRIVATE/'scores'/filename
    if scored.exists():
        return
    data=read(path)
    if (data['uid'],data['method'],data['input'],data['registration'])!=(u,method,sha([c['task'],c['sources']]),sha(dispatch.reg)):
        raise ValueError('Delivery identity mismatch')
    import extension_trial
    def grade(uid,arm,stage,field,wire):
        if (uid,arm)!=(u,method):
            raise ValueError('Unexpected grading assignment')
        return cb('grade/'+stage+'/'+field,wire)
    results=score_deliveries({(u,method):data},{u:c},context,grade,extension_trial)
    fixed(scored,{'row':results[u,method],'bindings':recorded,'delivery_sha256':sha(data)})


def main():
    os.umask(0o077)
    cli=argparse.ArgumentParser()
    cli.add_argument('action',choices=('freeze','generate','score'))
    cli.add_argument('--arms',choices=('shared','external','all'),default='all')
    args=cli.parse_args()
    PRIVATE.mkdir(parents=True,exist_ok=True)
    cards,reg=roster()
    jobs=[(c,m) for c in cards.values() for m in METHODS[c['domain']]
          if args.arms=='all' or ((m in (CANDIDATE,PARENT,STATIC))==(args.arms=='shared'))]
    if args.action=='freeze':
        print(reg['allocation'],len(jobs),flush=True)
        return
    with runner_lock(PRIVATE/'generation.lock'), runner_lock(RUNS/'b2_full_release_evaluation_v1/private/generation.lock'):
        from phase_integrity import exact_file_set
        assignments=[(u,m) for u,c in cards.items() for m in METHODS[c['domain']]]
        exact_file_set(PRIVATE/'deliveries',assignments,complete=args.action=='score')
        exact_file_set(PRIVATE/'scores',assignments,complete=False)
        ctx=None
        if args.action=='score':
            from closure_audit import transfer_context
            ctx=transfer_context(cards)
        dispatch=Dispatch(reg,index_archive(cards,reg['service']))
        jobs.sort(key=lambda j:(sha([HERE.name,j[0]['uid']]),METHODS[j[0]['domain']].index(j[1])))
        with ThreadPoolExecutor(max_workers=20) as pool:
            futures=[pool.submit(work,c,m,dispatch,args.action,ctx) for c,m in jobs]
            try:
                for i,f in enumerate(as_completed(futures),1):
                    f.result()
                    if i%10==0 or i==len(jobs):
                        print(f'{i}/{len(jobs)} {args.action} settled',flush=True)
            finally:
                for f in futures:
                    f.cancel()


if __name__=='__main__':
    main()

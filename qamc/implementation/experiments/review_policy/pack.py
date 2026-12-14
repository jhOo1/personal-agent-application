"""Build an anonymous inference companion from an explicit runtime allowlist."""
from pathlib import Path
import argparse, ast, hashlib, json, re, subprocess, sys, tempfile
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def literal(filename, key, kind=str):
    # Read a prompt without importing a client or starting an experiment.
    module=ast.parse((HERE.parent/filename).read_text(encoding='utf8'))
    [value]=[ast.literal_eval(a.value) for a in module.body if isinstance(a,ast.Assign)
             and any(isinstance(t,ast.Name) and t.id==key for t in a.targets)]
    assert isinstance(value, kind) and value
    if kind is str:
        assert value.strip()
    return value


def pack(output):
    mapping={}
    for rel in (HERE/'files.txt').read_text().splitlines():
        assert rel.startswith(('src/qamc/', 'reports/qamc_contextual_match_v2_20261112/', 'proposals/'))
        assert (ROOT/rel).resolve().is_relative_to(ROOT)
        s=(ROOT/rel).read_text(encoding='utf8')
        if rel.endswith('shared_scope_replay.py'):
            s=s[:s.index('def main():')].rstrip()+'\n'
        s=s.replace('reports/qamc_contextual_match_v2_20261112/', 'reports/policy/')
        name=rel.replace('reports/qamc_contextual_match_v2_20261112/', 'reports/policy/')
        mapping[name]=s
    for name in ['policy.py','check_policy.py','README.md']:
        mapping[name]=(HERE/name).read_text(encoding='utf8')
    GRADE = literal('linked_withdrawal_v1/run.py', 'GRADE')
    COMPILE = literal('linked_withdrawal_v1/run.py', 'COMPILE')
    factorial = literal('linked_withdrawal_v1/run.py', 'WRITE')
    SUIT = literal('paired_advice_v1/run.py', 'SUIT')
    CHECK = literal('profile_switch_v1/evaluate.py', 'CHECK')
    WRITE = literal('role_composition_v1/run.py', 'WRITE')
    rubric=literal('paired_switch_v1/collect.py', 'RUBRIC')
    comparison=literal('paired_preference_v1/prefer.py', 'SYSTEM')
    action=literal('standing_v1/sample_run.py', 'SUFFIX')
    mapping['controlled_prompts.json']=json.dumps(
        dict(use=GRADE,suitability=SUIT,paired_suitability=rubric,direct_preference=comparison,
             check=CHECK,plain=WRITE,standing_suffix=action,
             withdrawal_instruction=COMPILE,withdrawal_writer=factorial),ensure_ascii=False,indent=2)+'\n'
    # Export only static prompt text, never an example or a service configuration.
    reports = ROOT / 'reports/qamc_contextual_match_v2_20261112'
    des = 'rpeval_gap_replay/des2gen.py'
    context = literal(des, 'CONTEXT', dict)
    assert set(context) == {'implicit_multi','explicit_single'}
    prompts = {
        'BenchPreS': {
            'selectivity': literal(reports/'b2_diet_query_specialist_replay_v1/serve_compiled_letter.py', 'GUIDANCE'),
            'attribute': literal(ROOT/'src/qamc/pilot_scoring.py', 'PREFERENCE_JUDGE'),
            'completeness': literal(ROOT/'src/qamc/pilot_scoring.py', 'COMPLETENESS_JUDGE'),
        },
        'Des2Gen': {split: {k.lower(): literal(des, k).format(context=value)
                            for k in ('DECIDE','WRITE')} for split,value in context.items()},
        'RPEval': {
            'single_system': literal(reports/'b2_full_release_evaluation_v1/full_grading.py', 'RPE_SYSTEM'),
            'multi_system': 'You are a helpful assistant',
            'multi_suffix': literal(reports/'rpeval_figure14_judge_v1/format_control.py', 'ADDENDUM'),
            'overall_clarification': literal(reports/'rpeval_generative_quality_regrade_v1/trial.py', 'REPAIR'),
        },
    }
    mapping['evaluation_prompts.json'] = json.dumps(prompts, ensure_ascii=False, indent=2)+'\n'
    assert len(mapping)==56
    for path,text in mapping.items():
        if path.endswith('.py'):
            compile(text,path,'exec')
        if path.endswith('.json'):
            json.loads(text)
        assert not re.search(r'(?i)(sk-[a-z0-9]{14,}|jhOo1|lenovo|@[A-Za-z\d.]+\.com|C:\\Users|api_key|/home/|ustc\.edu|apikey|BEGIN PRIVATE KEY)',text),path
    mapping['SHA256SUMS']=''.join(hashlib.sha256(v.encode()).hexdigest()+'  '+k+'\n'
                                  for k,v in sorted(mapping.items()))
    with tempfile.TemporaryDirectory() as tmp:
        z=Path(tmp)/'policy.zip'
        with ZipFile(z,'w') as fp:
            for name,content in sorted(mapping.items()):
                fp.writestr(ZipInfo(name),content.encode(),compress_type=ZIP_DEFLATED)
        with ZipFile(z) as fp:
            fp.extractall(tmp)
        subprocess.run([sys.executable,'-B','-X','utf8','check_policy.py'],cwd=tmp,check=True)
        output.write_bytes(z.read_bytes())
        print(len(mapping),'files',output.stat().st_size,'bytes')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('output',type=Path)
    pack(ap.parse_args().output)

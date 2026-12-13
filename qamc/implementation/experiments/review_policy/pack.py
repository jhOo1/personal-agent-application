"""Build an anonymous inference companion from an explicit runtime allowlist."""
from pathlib import Path
import argparse, ast, hashlib, json, re, subprocess, sys, tempfile
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from profile_switch_v1.evaluate import GRADE, SUIT, CHECK, WRITE
from linked_withdrawal_v1.run import COMPILE, WRITE as factorial


def literal(filename, key):
    # Read a prompt without importing a client or starting an experiment.
    module=ast.parse((HERE.parent/filename).read_text(encoding='utf8'))
    [value]=[ast.literal_eval(a.value) for a in module.body if isinstance(a,ast.Assign)
             and any(isinstance(t,ast.Name) and t.id==key for t in a.targets)]
    assert isinstance(value, str) and value.strip()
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
    rubric=literal('paired_switch_v1/collect.py', 'RUBRIC')
    comparison=literal('paired_preference_v1/prefer.py', 'SYSTEM')
    action=literal('standing_v1/sample_run.py', 'SUFFIX')
    mapping['controlled_prompts.json']=json.dumps(
        dict(use=GRADE,suitability=SUIT,paired_suitability=rubric,direct_preference=comparison,
             check=CHECK,plain=WRITE,standing_suffix=action,
             withdrawal_instruction=COMPILE,withdrawal_writer=factorial),ensure_ascii=False,indent=2)+'\n'
    assert len(mapping)==55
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

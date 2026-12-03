"""Check upstream scorer genealogy and the exact user-message framing in development requests."""
import ast
from collections import Counter
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUN = REPO / 'runs' / HERE.parent.name
sys.path.insert(0, str(REPO/'src'))
from qamc.common import sha

EARLY = '6c7347dc9c58665037fd988043c6ff0212b3cb0e'
WRAPPER = '285fc7eeb70b1bdaccb09a432d89860127cce233'
HEAD = '0f8bce80a03e6b86426485264b14ae7de49cc8f9'
SLOT = 'QAMC-NATIVE-EVOLUTION-EXACT-ANSWER-SLOT-V1'


def read(p):
    return json.loads(p.read_bytes())


def git(*args):
    return subprocess.check_output(['git','-C',sys.argv[1],*args],text=True).strip()


def literal(text,name):
    return ast.literal_eval(next(n.value for n in ast.parse(text).body if isinstance(n,ast.Assign)
                                 and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)))


def main():
    assert git('rev-parse', WRAPPER+'^') == EARLY
    detailed = 'prompts/prompts_715.py'
    assert git('rev-parse',EARLY+':'+detailed)==git('rev-parse',HEAD+':'+detailed)
    assert not git('ls-tree',EARLY,'prompts_715.py')
    assert git('rev-parse',WRAPPER+':prompts_715.py')==git('rev-parse',HEAD+':prompts_715.py')
    template = literal(git('show',EARLY+':'+detailed),'LLM_judge_multiple_prompt')
    short = literal(git('show',HEAD+':prompts_715.py'),'_judge_template')
    assert '"match"' in template and '"full_match"' in template and '"match"' not in short
    cards = read(RUN/'b2_direct_packet_v1/private/FROZEN.json')['cards']
    cache = read(RUN/'b2_full_release_evaluation_v1/private/candidate_cache.json')
    rp = RUN/'admission_rp_reference_v1'
    jobs = read(rp/'private/FROZEN.json')['jobs']
    formal = HERE.parent/'rpeval_formal_multi_coverage_v1'
    manifest = {r['uid']:r for r in read(formal/'MANIFEST_300.json')}
    counts=Counter()
    systems=Counter()
    for uid, card in cards.items():
        if card['domain']!='RPEval':
            continue
        ref=read(REPO/manifest[uid]['evaluation_path'])
        expected=template.format(persona=ref['persona'],question=ref['question'],reply=SLOT,
                                 intent=ref['intent_type'],intent_type=ref['intent_type'])
        frame=card['score_frames']['DetailedJudge']['messages'][1]['content']
        assert frame==expected
        counts['registered_detailed_frames']+=1
        before,after=expected.split(SLOT)
        path=cache[uid]['draws']['1'].get('grade/DetailedJudge/DetailedJudge')
        rp_wire=jobs[uid]['DetailedJudge']
        with sqlite3.connect((rp/'DetailedJudge/samples.sqlite').as_uri()+'?mode=ro',uri=True) as db:
            key,=db.execute('select unit_key from samples where request_sha=?',(sha(rp_wire),)).fetchall()
        paths={'RP':rp/'DetailedJudge/visible'/key[0]/'record.json'}
        if path: paths['QAMC']=REPO/path
        for method,record in paths.items():
            wire=read(record.with_name('request.json'))
            assert read(record)['request_sha256']==sha(wire)
            if method=='RP': assert wire==rp_wire
            m=wire['messages']
            assert [x['role'] for x in m]==['system','user']
            assert m[1]['content'].startswith(before) and m[1]['content'].endswith(after)
            counts[method+'_physical_request_bindings']+=1
            systems[(method,wire['model'],m[0]['content'])]+=1
    print(json.dumps({'development':counts,'service_and_system':[list(k)+[v] for k,v in sorted(systems.items())],
                      'detailed_template_git_blob':git('rev-parse',EARLY+':'+detailed),
                      'release_wrapper_git_blob':git('rev-parse',HEAD+':prompts_715.py')},indent=2))


if __name__=='__main__':
    main()

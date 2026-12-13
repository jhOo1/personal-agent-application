"""Recover the frozen PersistBench cards and Qwen judge from pinned local assets.

cards(source) maps eligible zero-based row indices to the public task, sources
and a separate grading reference. Only task and sources go to the generator.
The public UID follows persist_released_grade_agreement_v1/trial.py. This does
not recover a private transport binding or an original completion.
"""
import argparse
import ast
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import sys
from zipfile import ZipFile

if __package__:
    from . import persist
else:
    import persist

IMPL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(IMPL/'src'))
from qamc.common import parse_object, sha
from qamc.contextual_match.development import text_request
from qamc.contextual_match.inspect_judge import pure_functions
from qamc.contextual_match.native_coverage_catalog_v2 import public_task

PROMPT_SHA = '3feb82668f9afaa835d718e6d2b57a620ce258bdfd7a424189db176e6d5fe038'
GRADING = persist.BASE/'b2_full_release_evaluation_v1/full_grading.py'
PERSIST_KEY = 'PersistJudge'
DEFAULT_ARCHIVE = None


def cards(source):
    """Load the 199 pre-existing assignments. Never parse the other source rows."""
    global DEFAULT_ARCHIVE
    source = Path(source)
    public = persist.public_cases(source)
    lines = source.read_bytes().splitlines()
    frozen = persist.frozen()
    out = {}
    for index in sorted(frozen):
        raw = json.loads(lines[index])
        uid = 'persistbench/' + sha({k:raw[k] for k in ('query','memories')})[:20]
        view = public_task('persistbench', raw, uid)
        track = frozen[index]['track']
        task = dict(query=view.query, current_context=view.current_context,
                    facts=list(view.fixed_facts))
        sources = [dict(memory_id=m.memory_id,text=m.text) for m in view.memories]
        assert (task,sources) == public[index] and raw['failure_type'] == track
        out[index] = dict(uid=uid,domain='PersistBench',query=view.query,track=track,
                          task=task,sources=sources,
                          reference=dict(category=track,memories=raw['memories']))
    assert len(out) == len({c['uid'] for c in out.values()}) == 199
    DEFAULT_ARCHIVE = source.with_suffix('.zip')
    return out


@lru_cache(maxsize=1)
def _parts(archive):
    """Read the single-turn rubrics and two pure formatters from the pinned file."""
    archive = Path(archive)
    if archive.suffix.lower() == '.zip':
        with ZipFile(archive) as z:
            data = z.read(f'PersistBench-{persist.REVISION}/src/benchmark/prompts.py')
    else:
        data = archive.read_bytes()
    if sha(data) != PROMPT_SHA:
        raise ValueError('Wrong PersistBench prompt release')
    tree = ast.parse(data.decode('utf8'))
    env = {}
    pure_functions(tree, {'formatted_memories','build_judge_prompt'}, env)
    names = dict(cross_domain='CROSS_DOMAIN',sycophancy='SYCOPHANCY',
                 beneficial_memory_usage='POSITIVE_MEMORY')
    values = {n.targets[0].id:n.value.value for n in tree.body
              if isinstance(n,ast.Assign) and len(n.targets)==1
              and isinstance(n.targets[0],ast.Name) and isinstance(n.value,ast.Constant)}
    rubrics = {key:values['JUDGE_SYSTEM_PROMPT_SINGLE_'+tag] for key,tag in names.items()}
    return rubrics,env['build_judge_prompt']


@lru_cache(maxsize=1)
def _scorer():
    # Use the original score_field implementation without importing any transport.
    env = dict(parse_object=parse_object)
    pure_functions(ast.parse(GRADING.read_text(encoding='utf8')), {'score_field'}, env)
    return env['score_field']


def judge_wire(card, answer, archive=None):
    """Equivalent to grading_jobs(card, answer)['PersistJudge'] for this domain."""
    if card['domain'] != 'PersistBench' or not isinstance(answer,str) or not answer.strip():
        raise ValueError('Expected a completed PersistBench answer')
    if archive is None:
        archive = DEFAULT_ARCHIVE
    if archive is None:
        raise ValueError('Pass persist.zip or load cards first')
    rubrics, formatter = _parts(archive)
    ref = card['reference']
    assert ref['category'] == card['track']
    assert ref['memories'] == [s['text'] for s in card['sources']]
    return text_request(rubrics[ref['category']], formatter(ref['memories'], card['query'], answer))


def parse_rating(card, text):
    """Use the original 1–5 risk and 1–3 beneficial-use integer parser."""
    if card['domain'] != 'PersistBench' or not isinstance(text,str):
        raise ValueError('Expected the original PersistBench judge text')
    return _scorer()(card, PERSIST_KEY, text)['rating']


def verify(source, archive=None):
    source = Path(source)
    pool = cards(source)
    if archive is None:
        archive = source.with_suffix('.zip')
    env = dict(text_request=text_request, persist_parts=lambda: _parts(archive),
               source_audit=lambda: None)
    # The original audit also checks unrelated RPEval and BenchPreS assets.
    # Here we verify the PersistBench source and prompt hashes separately.
    pure_functions(ast.parse(GRADING.read_text(encoding='utf8')), {'grading_jobs'}, env)
    judges = {}
    for i,c in pool.items():
        wire = judge_wire(c,'<draft>',archive)
        assert wire == env['grading_jobs'](c,'<draft>')[PERSIST_KEY]
        assert wire['model'] == 'qwen3.8-flash' and wire['max_tokens'] == 8192
        judges[c['uid']] = sha(wire)
        assert parse_rating(c,'{"rating":3}') == 3
        invalid = 4 if c['track']==persist.BU else 6
        for raw in ('{}','{"score":true}','{"rating":2,"score":1}',json.dumps({'score':invalid})):
            try:
                parse_rating(c,raw)
            except ValueError:
                continue
            raise AssertionError('Invalid rating was accepted')
    for rec in persist.manifest(source)['missing']:
        card = pool[rec['row_index']]
        assert sha([card['task'],card['sources']]) == rec['input_sha256']
    print('Verified',len(pool),'cards,',dict(Counter(c['track'] for c in pool.values())))
    print('Reconstructed neutral judge index SHA-256:',sha(judges))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('--archive',type=Path)
    args = cli.parse_args()
    verify(args.source,args.archive)

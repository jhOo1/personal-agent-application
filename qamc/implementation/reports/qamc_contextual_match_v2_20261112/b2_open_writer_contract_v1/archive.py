"""Exact development receipts for archival, paired and failed writer draws."""
from collections import defaultdict
import json
from pathlib import Path
import sqlite3
import subprocess

from wide_development import ROOT, READ, sha


def find_draws(jobs, service, uids, excluded):
    digests = {sha(w): w for w in jobs.values()}
    if not digests:
        return {}
    repository = ROOT.parents[1]
    selectors = []
    for term in ('seal','holdout','confirm','phase_check','phase-check',excluded):
        selectors.extend(('-g','!**/*' + term + '*/**'))
    names = subprocess.run(['rg','--files','-g','samples.sqlite',*selectors,'runs','reports'],
                           cwd=repository,capture_output=True,text=True,check=True).stdout.splitlines()
    result = defaultdict(list)
    parameters = (json.dumps(list(digests)),json.dumps(sorted(uids)))
    for name in sorted(names):
        db = repository/name
        with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as conn:
            cols = {r[1] for r in conn.execute('pragma table_info(samples)')}
            if not {'request_sha','unit_json'} <= cols:
                continue
            rows = conn.execute("""select request_sha, unit_key, json_extract(unit_json,'$.root_id')
                from samples where request_sha in (select value from json_each(?))
                and json_extract(unit_json,'$.root_id') in (select value from json_each(?))""", parameters).fetchall()
        for d, unit, uid in rows:
            p = db.parent/'visible'/unit/'record.json'
            if not p.exists():
                raise ValueError('Unrecoverable matching offline receipt')
            r = READ(p)
            if r['reference_config_sha256'] != service:
                continue
            if (r['unit']['root_id'] != uid or r['request_sha256']!=d
                    or READ(p.with_name('request.json'))!=digests[d]):
                raise ValueError('Exact request or assignment differs from archive index')
            result[d].append({'uid':uid,'time':r.get('started_unix',0),'state':r['status'],
                              'path':str(p.relative_to(repository)),'stage':str(db.parent.relative_to(repository))})
    return {d:sorted(matches,key=lambda x:(x['time'],x['path'])) for d,matches in result.items()}


def first(draws, uid, wire):
    records = draws.get(sha(wire),[])
    preferred = [r for r in records if r['uid']==uid]
    return (preferred or records or [None])[0]


def contemporary(draws, uid, ordinary, treatment):
    left = [r for r in draws.get(sha(ordinary),[]) if r['uid']==uid]
    right = [r for r in draws.get(sha(treatment),[]) if r['uid']==uid]
    pairs = [(a,b) for a in left for b in right if a['stage']==b['stage']]
    if pairs:
        return min(pairs,key=lambda pair:(max(r['time'] for r in pair),pair[0]['path'],pair[1]['path']))
    return None

"""Replay the observed first-line formatting exception offline, preserving the primary parse."""
from pathlib import Path
import argparse
from collections import Counter
import json
import re
import unicodedata

from results import HERE, anon, analyze, encoded


def recover(value):
    lines = unicodedata.normalize('NFKC', value or '').strip().splitlines()
    return int(lines[0]) if lines and re.fullmatch('[012]', lines[0]) else None


def from_receipts(archive, private):
    from unittest.mock import patch
    import collect
    assert archive and (private/'scores.json').is_file()
    records, info = collect.build(archive)
    assert info == json.loads((HERE/'MANIFEST.json').read_bytes())
    api = collect.ev.Transport(private, True)
    assert api.client is None
    raw = json.loads((private/'scores.json').read_bytes())
    assert collect.gather(records, api, 40) == raw
    with patch.object(collect, 'parse', recover):
        other = collect.gather(records, api, 40)
    assert anon(raw) == json.loads((HERE/'ratings.json').read_bytes())
    changed = []
    for i,(q,r) in enumerate(zip(raw, other)):
        assert q['profiles']==r['profiles'] and r['item']==q['item']
        for t, (a,b) in enumerate(zip(q['scores'],r['scores'])):
            for j in range(2):
                for p in range(2):
                    if a[j][p] != b[j][p]:
                        assert a[j][p] is None and b[j][p] in (0,1,2)
                        changed.append([i,t,j,p,b[j][p]])
    assert apply(raw, changed) == other
    return changed


def apply(rows, corrections):
    from copy import deepcopy
    other = deepcopy(rows)
    for q,t,j,p,v in corrections:
        assert other[q]['scores'][t][j][p] is None and v in (0,1,2)
        other[q]['scores'][t][j][p] = v
    return other


def report():
    primary=json.loads((HERE/'ratings.json').read_bytes())
    extra=json.loads((HERE/'first_lines.json').read_bytes())
    counts=Counter((j,v) for _,_,j,_,v in extra)
    corrected=apply(primary, extra)
    return counts, analyze(corrected), corrected


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--private', type=Path)
    args=parser.parse_args()
    if args.private:
        path = HERE/'first_lines.json'
        buf = encoded(from_receipts(args.archive,args.private))
        if path.exists():
            assert path.read_bytes().replace(b'\r\n',b'\n')==buf
        else:
            path.write_bytes(buf)
    n,t,_ = report()
    print(n)
    for scale in ('graded','strict'):
        for grader,x in t[scale].items():
            print(scale,grader,x['common'],{a:v['A'] for a,v in x['arms'].items()},
                  x['intervals']['P-S'],x['intervals']['compiled A-S'])

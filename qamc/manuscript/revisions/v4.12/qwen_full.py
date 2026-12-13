"""Qwen writer and grader. Counts are pooled before rounding, by complete split."""
import csv
from decimal import Decimal as D, ROUND_HALF_UP
import json

METHODS = ['RP', 'DES2GEN', 'MEMADAPTER', 'MEMGATE', 'QAMC']
KEYS = ['Micro', 'Macro', 'Judge', 'FB', 'UPB', 'RII', 'LF', 'VG']


def rounded(num, den, digits):
    return str((D(str(num))/den).quantize(D(1).scaleb(-digits), rounding=ROUND_HALF_UP))


def report(root):
    data=json.loads((root/'qwen_full.json').read_bytes())
    assert data['columns']==['requests','positions',*KEYS]
    totals=data['totals']
    assert set(totals)==set(METHODS)
    source=root.parents[2]/'implementation/reports/qamc_contextual_match_v2_20261112/rpeval_release_five_v1/ANONYMOUS.json'
    archived=json.loads(source.read_bytes()) if source.is_file() else None
    assert set(data['repeated'])=={'DES2GEN','MEMADAPTER'}
    for method in METHODS:
        repeated=data['repeated'].get(method,{})
        if repeated:
            split=json.loads((root/(method.lower()+'_split.json')).read_bytes())
            grades=split['rerun'] if method=='DES2GEN' else {split['split']:split['rerun']}
            assert set(repeated)==set(grades)
        assert set(totals[method])=={f'{k}_preference/{s}' for k in ('explicit','implicit') for s in ('single','multi')}
        for track,vec in totals[method].items():
            assert len(vec)==10 and vec[:2]==[150,150 if track.endswith('single') else 803]
            assert 0<=vec[3]<=150 and vec[3]<=vec[2]<=vec[1]
            assert all(0<=s<=750 for s in vec[4:])
            if track in repeated:
                assert len(repeated[track])==150
                rows=[[n,m,a,*s] for (i,n,m,a),s in zip(grades[track],repeated[track],strict=True)]
            elif archived:
                idx=archived['arms'].index(method)
                rows=[[r['positions'],*[r['scores'][idx][k] for k in KEYS]]
                      for r in archived['rows'] if r['track']==track]
            else:
                continue
            for n,m,a,*s in rows:
                assert 0<=m<=n and a==int(m==n) and len(s)==6 and all(0<=v<=5 for v in s)
            assert [len(rows),*map(sum,zip(*rows))]==vec

    def pool(method, group='', digits=1):
        n,b,h,y,*sev=map(sum,zip(*(v for k,v in totals[method].items() if group in k)))
        return [rounded(100*h,b,digits),rounded(100*y,n,digits),*[rounded(v,n,2) for v in sev]]

    def delta(rows, signs):
        out=[]
        for col,up in zip(zip(*rows),signs,strict=True):
            *base,ours=map(D,col)
            diff=ours-(max if up else min)(base)
            out.append(f'{diff:+f}')
        return out

    primary=[pool(m) for m in METHODS]
    history=[pool(m,'explicit')[:2]+pool(m,'implicit')[:2] for m in METHODS]
    overall=[s[:3] for s in primary]
    profiles=[pool(m,k)[2:] for k in ('single','multi') for m in ('DES2GEN','QAMC')]
    tables={4:history+[delta(history,[1]*4)],7:overall+[delta(overall,[1,1,0])],
            8:[s[2:] for s in primary],9:profiles,10:primary}
    return tables,[pool(m,'single')[1:2]+pool(m,'multi')[:2] for m in METHODS],[
        pool(m,digits=2)[:2] for m in METHODS]


def verify(root,t):
    tables,profiles,raw=report(root)
    for i,group in tables.items():
        for j,row in enumerate(group):
            assert row==t[i][j][:len(row)],(i,j,row,t[i][j])
    with (root/'profile_size.csv').open(encoding='utf-8-sig') as f:
        assert [r[2:5] for r in list(csv.reader(f))[1:6]]==profiles
    text=(root/'sections/03-results.tex').read_text(encoding='utf8')
    lines=[s for s in text.split(r'\end{tabular*}')[0].splitlines() if s.count('&')==6][1:]
    for row,line in zip(raw,lines,strict=True):
        cells=line.replace(r'\best{','').replace('}','').split('&')
        assert [s.strip() for s in cells[1:4]]==['600',*row]
    body=(root/'sections/04-interventions.tex').read_text(encoding='utf8')
    assert '11.3' in body and '4.0' in body and 'MemAdapter' in body
    print('Complete 600-request Qwen results verified for Tables 1, 4 and 7-10.')

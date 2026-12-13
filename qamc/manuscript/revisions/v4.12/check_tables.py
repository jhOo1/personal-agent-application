"""Verify the displayed tables using the data shipped with this revision."""
from pathlib import Path
import re,csv
from decimal import Decimal as D
root=Path(__file__).resolve().parent
def read_tables(directory):
 text='\n'.join(x.read_text(encoding="utf8") for x in sorted((directory/'sections').glob('*.tex')))
 ts=re.findall(r'\\begin\{(?:widetable|tabularx)\}(.*?)\\end\{(?:widetable|tabularx)\}',text,flags=re.S)
 assert len(ts)==6
 out={};bold={}
 for i,t in enumerate(ts,2):
  out[i]=[];bold[i]=[]
  for l in t.splitlines():
   if '&' not in l:continue
   vals=[];emph=[]
   for c in l.split('&')[1:]:
    x=re.sub(r'\\best\{([^}]+)\}',r'\1',c).replace('$','').replace('\\\\','').strip()
    if re.fullmatch(r'[+-]?\d+\.\d+',x):
     vals.append(x);emph.append('\\best' in c)
   if vals:out[i].append(vals);bold[i].append(emph)
 return out,bold
t,bold=read_tables(root)
def verify():
 data=list(csv.DictReader((root/'table_values.csv').open(encoding='utf-8-sig')))
 grader='GLM-5.3-Flash'
 rows=[r for r in data if r['table']=='7' and 6<=(int(r['row'])-1)%10+1<=10]
 assert len(rows)==80 and all(grader+' grader' in r['comparison'] for r in rows)
 panels=(root/'sections/07-appendices.tex').read_text(encoding='utf8')
 assert panels.count(' & '+grader+' & ')==2 and grader+' grades cover' in panels
 assert grader in (root/'sections/03-results.tex').read_text(encoding='utf8')
 for r in data:
  i,j,k=[int(r[f]) for f in ('table','row','metric_index')]
  shown=r['value']
  if i==7 and j>=16 and k<=2:
   from decimal import ROUND_HALF_UP
   shown=str(D(shown).quantize(D('0.1'),rounding=ROUND_HALF_UP))
  assert t[i][j-1][k-1]==shown,(r,t[i][j-1][k-1])
 assert sum(len(row) for rows in t.values() for row in rows)==len(data)
 import check_persist
 cells,pairs,ci,bu,counts,passes=check_persist.report(root)
 assert cells==t[3] and bu==[16.25,42.0]
 assert f'{sum(counts)} matched tasks' in (root/'sections/03-results.tex').read_text(encoding='utf8')
 assert f'{ci[0]:.2f},{ci[1]:.2f}' in panels
 assert [p[1][2:4] for p in pairs]==[[70,71],[41,48],[69,46],[76,77]]
 def leaders(i,rows,up):
  for k,a in enumerate(up):
   vals=[D(t[i][j][k]) for j in rows]
   best=(max if a else min)(vals)
   assert [bold[i][j][k] for j in rows]==[v==best for v in vals],(i,rows,k)
 for i,block,up in [(2,3,[1,0,1,1,1]),(3,3,[1]*4),(4,6,[1]*4),(5,4,[1]*4),
                    (6,2,[1,0,1,1,1]),(7,5,[1,1]+[0]*6)]:
  for start in range(0,len(t[i]),block):
   n=5 if i==4 else block
   leaders(i,range(start,start+n),up)
   if n!=block:
    for k,a in enumerate(up):
     base=(max if a else min)(D(row[k]) for row in t[i][start:start+4])
     assert D(t[i][start+4][k])-base==D(t[i][start+5][k]),(i,k)
 print(f'{len(data)} values in Tables 2-7, column leaders and deltas verified.')

def verify_pairs(release=None):
    """Check the statements about Figure 5 and the multi-preference cases."""
    import json
    from collections import Counter
    from math import comb
    from zipfile import ZipFile

    figure = (root/'sections/04-interventions.tex').read_text(encoding='utf8')
    app = (root/'sections/07-appendices.tex').read_text(encoding='utf8')
    counts = re.findall(r'\\flips\{(\d+)\}\{(\d+)\}', figure)
    discordant = [(int(a), int(b)) for a, b in counts]
    assert discordant == [(28,39), (35,48), (3,6), (1,6)]
    by_size=[(47,32),(16,55),(4,12)]
    assert tuple(map(sum,zip(*discordant[:2])))==tuple(map(sum,zip(*by_size[:2])))==(63,87)
    assert tuple(map(sum,zip(*discordant[2:])))==by_size[2]
    def exact(x, y):
        return min(1, 2*sum(comb(x+y, k) for k in range(min(x,y)+1))/2**(x+y))
    for x, y in [by_size[2], (63, 87), (67, 99)]:
        p = exact(x, y)
        assert ('p<0.001' if p < .001 else f'p={p:.3f}') in figure
    assert '132 of 300' in app and '163 of 300' in app
    assert '1,388 positions and 182 whole answers' in figure
    assert '1,282 of the 1,606' in figure and 'at least 62 mixed' in figure
    assert 182 - 120 == 62 and 300 - 120 == 180
    comparisons = [('multi', 296, 115, 20), ('single', 299, 43, 71),
                   ('multi', 227, 76, 16), ('single', 290, 34, 60)]
    # The first two rows check the archived panel only. Qwen comparisons use paired300.
    if release:
        with ZipFile(release) as z:
            for mode in ('explicit', 'implicit'):
                path = ('RPEval-0f8bce80a03e6b86426485264b14ae7de49cc8f9/'
                        f'benchmark_dataset/{mode}_preference/multi_testset.json')
                labels = [r['intent_type'] for r in json.loads(z.read(path))]
                assert len(labels) == 150
                assert Counter(x for xs in labels for x in xs) == dict(A=641, B=79, C=83)
                assert sum(set(xs)=={'A'} for xs in labels) == 60
                assert sum('A' in xs and len(set(xs))>1 for xs in labels) == 90
        print('Profile mix verified against the pinned RPEval release.')
    repo = root.parents[2]/'implementation/reports/qamc_contextual_match_v2_20261112'
    if not repo.is_dir():
        print('Paired counts and exact tests checked against the bundled values.')
        return
    def scores(name):
        return json.loads((repo/name).read_bytes())
    q = scores('rpeval_release_five_v1/ANONYMOUS.json')
    for r in q['rows']:
        r['scores'] = dict(zip(q['arms'], r['scores']))
    g = scores('rpeval_gpt41_five_release_v1/SCORES.json')
    for j,(group, n, wins, losses) in enumerate(comparisons):
        rows = [r['scores'] for r in (q['rows'] if j<2 else g)
                if group in r['track'] and all(s.get('Micro') is not None for s in r['scores'].values())]
        delta = [s['QAMC']['Macro']-s['DES2GEN']['Macro'] for s in rows]
        assert (len(rows), delta.count(1), delta.count(-1)) == (n,wins,losses)
    a = scores('rpeval_qwen_release_components_v1/SCORES.json')
    multi = [r for r in a if 'multi' in r['track']]
    assert len(a)==600 and len(multi)==300 and sum(r['positions'] for r in multi)==1606
    assert [sum(r['scores']['QAMC'][k] for r in multi) for k in ('Micro','Macro')]==[1388,182]
    for j, (group, arm, changed) in enumerate([
            ('single','ALLOW_READER_DENIAL',163), ('multi','ALLOW_READER_DENIAL',132),
            ('multi','WITHOUT_PROJECTION',55), ('single','WITHOUT_PROJECTION',0)]):
        rows = [r for r in a if group in r['track']]
        assert sum(r['changed'][arm] for r in rows) == changed
        d = [r['scores']['QAMC']['Macro']-r['scores'][arm]['Macro'] for r in rows]
        assert (d.count(-1), d.count(1)) == (by_size[j] if j<3 else (0,0))
    # Complete Qwen splits are verified by qwen_full. Retain the GPT-4.1 intersection.
    matched=[r for r in g if all(v.get('Micro') is not None and v.get('Macro') is not None
                                    for v in r['scores'].values())]
    methods=['RP','DES2GEN','MEMADAPTER','MEMGATE','QAMC']
    def rates(sub,method):
        return [f'{100*sum(r["scores"][method][metric] for r in sub)/n:.1f}'
                for metric,n in [('Micro',sum(r['positions'] for r in sub)),('Macro',len(sub))]]
    aux=list(csv.reader((root/'profile_size.csv').open(encoding='utf-8')))[1:]
    for k,method in enumerate(methods):
        slots=[]
        for ix,kind in enumerate(('explicit','implicit')):
            part=[r for r in matched if r['track'].startswith(kind)]
            assert len(part)==[279,238][ix]
            slots.extend(rates(part,method))
        assert slots==t[4][6+k]
        assert rates(matched,method)==t[7][10+k][:2]
        groups=[rates([r for r in matched if r['track'].endswith(end)],method) for end in ('single','multi')]
        assert aux[5+k][2:5]==[groups[0][1]]+groups[1]
    for ix,kind in enumerate(('explicit','implicit')):
        part=[r for r in a if r['track'].startswith(kind)]
        assert len(part)==300
        y=[r['scores']['QAMC']['Macro'] for r in part]
        scores=[sum(y)]
        for k,arm in enumerate(('ALLOW_READER_DENIAL','WITHOUT_PROJECTION')):
            other=[r['scores'][arm]['Macro'] for r in part]
            d=[v-w for v,w in zip(y,other)]
            assert (d.count(-1),d.count(1))==discordant[2*k+ix]
            scores.append(sum(other))
        assert all(not (r['changed']['ALLOW_READER_DENIAL'] and r['changed']['WITHOUT_PROJECTION']) for r in part)
        scores.append(scores[1]+scores[2]-scores[0])
        assert [f'{n/3:.2f}' for n in scores]==[v[2+ix] for v in t[5]]
    print('Figure 5, QAMC ablations and paired system counts verified against archived grades.')

def verify_paired():
    """Verify all role fractions and paired counts of the two fixed-writer tests."""
    import json
    from math import comb
    rows=json.loads((root/'paired_grades.json').read_bytes())
    assert len({row['row'] for row in rows})==len(rows)==47
    assert sum(row['changed'] for row in rows)==28
    models=['glm-5.3-flash','deepseek-flash']
    names=['empty','irrelevant','full','applicable','double','withheld','writer']
    def get(r,k,m):
        return r["arms"][k][m]
    def ok(r,k,m):
        return get(r,k,m)==''.join('0' if y=='A' else '1' for y in r['roles'])
    # Reference counts used by the two-profile contrast, independent of the layout.
    for m,counts in zip(models,[[2,0,8,32,14,5,7],[4,4,8,28,15,8,13]]):
        assert [sum(ok(r,k,m) for r in rows) for k in names]==counts
    for m,exp in zip(models,[(3,1,45),(5,0,46)]):
        yes=[ok(r,'writer',m)-ok(r,'withheld',m) for r in rows]
        assert (yes.count(1),yes.count(-1),sum(bool(get(r,'writer',m) and get(r,'withheld',m)) for r in rows))==exp
    path=root.parents[2]/'implementation/experiments/paired_advice_v1/outcomes.json'
    if path.exists():
        full=json.loads(path.read_bytes())
        for a,b in zip(rows,full):
            assert (a['row'],a['roles'],a['alt'],a['changed'])==(b['row'],b['roles'],b['alt'],b['qamc']['changed'])
            for k in names:
                assert a['arms'][k]=={t:v for t,v in b['arms'][k].items() if t!='sha256'}
    def suitable(r,k,w,judge):
        return r["arms"][k][w][judge]
    vals=[]
    for js in [[models[0]], [models[1]], models]:
        passes=lambda r,k,w: all(suitable(r,k,w,j)=="1" for j in js)
        fails=lambda r,k,w: all(suitable(r,k,w,j)=="0" for j in js)
        assert all(suitable(r,k,w,j) in ("1","0") for r in rows for k in ("writer","withheld")
                   for w in ("orig","alt") for j in js)
        wins=[r for r in rows if passes(r,"writer","orig") and fails(r,"withheld","orig")]
        losses=[r for r in rows if fails(r,"writer","orig") and passes(r,"withheld","orig")]
        other=[r for r in wins if passes(r,"writer","alt")]
        both=[r for r in other if passes(r,"withheld","alt")]
        nums=[sum(passes(r,k,"orig") for r in rows) for k in ("withheld","writer")] if len(js)==1 else []
        vals.append(nums+[len(wins),len(losses),len(other),len(both)])
    assert vals==[[23,39,16,0,13,13],[19,34,15,0,10,8],[14,0,10,8]]
    assert 133 in {r["row"] for r in both}
    text=(root/'sections/07-appendices.tex').read_text(encoding='utf8')
    assert f'GLM finds {vals[0][2]} wins and DeepSeek {vals[1][2]}' in text
    result=(root/'sections/03-results.tex').read_text(encoding='utf8')
    assert 'GLM accepts 39 answers with memory and 23 without' in result
    assert 'DeepSeek accepts 34 and 19' in result and 'agree on 14 improvements' in result
    for m,after,before in zip(models,[17,17],[2,3]):
        rr=[r for r in rows if "C" in r["roles"] and get(r,"writer",m) and get(r,"withheld",m)]
        assert len(rr)==29
        assert [sum(all(b=="1" for b,y in zip(get(r,k,m),r['roles']) if y=="C") for r in rr)
                for k in ("writer","withheld")]==[after,before]
    print('Matched treatment, suitability wins and shared answers verified.')


def verify_assigned(release=None):
    """Table 1, method-specific grade counts and logical extrema."""
    from runpy import run_path
    import json
    import paper_letters
    report=paper_letters.check(root)
    assert report['advantage']['Des2Gen']['counts']==(134,186)
    trial=json.loads((root/'rpe_followup.json').read_bytes())
    old,new=trial['initial'],trial['followup']
    assert (new['row_index'],new['method'],new['scores']['Micro'],new['scores']['Macro'])==(149,'MEMADAPTER',10,1)
    assert old['Micro']['archived_bounds']==[1050,1062] and old['Macro']['archived_bounds']==[274,276]
    expected = [
        ('523','55.09--56.30','47.83--48.67','215','72--77'),
        ('600','74.76','58.67','241','111'),
        ('600','45.59','38.67','201','31'),
        ('527','50.26--50.47','44.00--44.17','198','66--67'),
        ('535','66.79--68.47','59.83--61.00','209--211','150--155')]
    expected = [
        ('600','66.74','49.17','223','72'),
        ('597','71.25--71.83','55.50--56.00','245--246','88--90'),
        ('599','55.61--55.72','45.83--46.00','220','55--56'),
        ('600','69.57','49.50','208','89'),
        ('600','84.37','67.17','218','185')] + expected
    archived=expected.copy()
    expected[1]=completed_qwen('Des2Gen',release)
    expected[2]=completed_qwen('MemAdapter',release)
    table=(root/'sections/03-results.tex').read_text(encoding='utf8')
    rows=[s for s in table.split(r'\end{tabular*}')[0].splitlines() if s.count('&')==6][1:]
    assert len(rows)==5
    aux=list(csv.reader((root/'profile_size.csv').open(encoding='utf-8')))[1:]
    assert len(aux)==10
    for i,ln in enumerate(rows):
        cells=ln.rstrip('\\').split('&')[1:]
        for w in range(2):
            panel=cells[3*w:3*w+3]
            assert tuple(re.sub(r'\\best\{([^}]+)\}',r'\1',c.strip()) for c in panel)==expected[5*w+i][:3]
            assert tuple(aux[5*w+i][-2:])==expected[5*w+i][3:]
            for j,c in enumerate(panel[1:],1):
                best=max(float(v[j].split('--')[0]) for v in expected[w*5:w*5+5])
                assert (r'\best' in c)==(float(expected[5*w+i][j].split('--')[0])==best)
    assert t[5][3] == [f'{100*x/n:.2f}' for x,n in [(1480,1906),(368,600),(195,300),(173,300)]]
    path=root.parents[2]/'implementation/experiments/paired_advice_v1'
    if (path/'coverage.py').exists():
        totals=list(run_path(str(path/'coverage.py'))['totals']())
        def fmt(t,rate):
            a,b,n=t[:3]
            show=lambda x: f'{100*x/n:.2f}' if rate else str(x)
            return show(a) if a==b else show(a)+'--'+show(b)
        for i,r in enumerate(totals):
            if (r['writer'],r['method'])==('Qwen','MEMADAPTER'):
                for k,delta in [('Micro',10),('Macro',1),('Multi',1)]:
                    a,b,n,m,e=r[k]
                    if k!='Multi':assert [a,b]==old[k]['archived_bounds']
                    assert b-a>=delta
                    r[k]=(a+delta,b,n,m+delta,e)
            assert archived[[4,0,1,2,3,9,5,6,7,8][i]] == (str(r['Macro'][3]),)+tuple(
                fmt(r[k],j<2) for j,k in enumerate(('Micro','Macro','Single','Multi')))
        assert all(totals[i]['Multi'][0]-totals[i+2]['Multi'][1]==n for i,n in [(0,95),(5,39)])
        one,many,overall=run_path(str(path/'combine.py'))['results']()
        assert (one['both_off'],many['both_off'],overall['both_off'],overall['positions_both_off'])==(233,135,368,1480)
        assert (many['wins'],many['losses'])==(67,20)
    print('Complete Qwen splits, GPT-4.1 intervals and joint intervention verified.')



def completed_qwen(method, release=None):
    """Replace whole incomplete splits, keeping the paired panels separate."""
    import json
    from zipfile import ZipFile
    data=json.loads((root/(method.lower()+'_split.json')).read_bytes())
    assert data['method']==method and data['model']=='qwen3.8-flash-next'
    assert data['revision']==json.loads((root/'manifest.json').read_bytes())['version']
    assert data['columns']==['index','positions','Micro','Macro']
    implicit='implicit_preference/multi'
    explicit='explicit_preference/single'
    rerun = {data['split']: data['rerun']} if method=='MemAdapter' else data['rerun']
    assert set(rerun)==({implicit} if method=='MemAdapter' else {implicit,explicit})
    retained=data['retained']
    observed=dict(retained)
    for track,rows in rerun.items():
        assert track not in retained and [r[0] for r in rows]==list(range(150))
        assert all(type(m) is int and 0<=m<=n and a==int(m==n) for i,n,m,a in rows)
        assert all(n==1 if track==explicit else n>1 for _,n,_,_ in rows)
        if release:
            with ZipFile(release) as z:
                split=json.loads(z.read(f"RPEval-{data['revision']}/benchmark_dataset/{track}_testset.json"))
            assert [1 if track==explicit else len(r['intent_type']) for r in split]==[r[1] for r in rows]
        observed[track]=dict(requests=len(rows),positions=sum(r[1] for r in rows),
                             Micro=sum(r[2] for r in rows),Macro=sum(r[3] for r in rows))
    assert set(observed)=={f'{h}_preference/{p}' for h in ('explicit','implicit') for p in ('single','multi')}
    assert all(v['requests']==150 and v['positions']==(150 if k.endswith('/single') else 803)
               for k,v in observed.items())
    old_sum=[sum(x[k] for x in retained.values()) for k in ('positions','Micro','Macro')]
    assert old_sum==([1103,610,239] if method=='MemAdapter' else [953,703,164])
    repo=root.parents[2]/'implementation/reports/qamc_contextual_match_v2_20261112'
    original=repo/'rpeval_release_five_v1/ANONYMOUS.json'
    if original.is_file():
        base=json.loads(original.read_bytes())
        ix=base['arms'].index(method.upper())
        for track,values in retained.items():
            scores=[r['scores'][ix] for r in base['rows'] if r['track']==track]
            assert len(scores)==150
            assert all(sum(x[k] for x in scores)==values[k] for k in ('Micro','Macro'))
    micro=sum(x['Micro'] for x in observed.values())
    one,many=(sum(x['Macro'] for k,x in observed.items() if k.endswith('/'+p)) for p in ('single','multi'))
    return ('600',f'{100*micro/1906:.2f}',f'{100*(one+many)/600:.2f}',str(one),str(many))



def archive_controls(folder):
    """Keep anonymized judgments and stage counts, without answer text or requests."""
    import json
    paired=folder/'experiments/paired_advice_v1'
    logs=folder/'reports/qamc_contextual_match_v2_20261112/frozen_query_only_control_v1'
    read=lambda name: json.loads(name.read_bytes())
    rows=read(logs/'GROUPS.json')
    fields=('tasks','positions','figure14_rp','figure14_memgate_fig17',
            'figure14_query_only','figure14_integrated')
    strata=[[r['group'],r['stratum']]+[r[k] for k in fields] for r in rows]
    restored=[{k:v for k,v in r.items() if k!='sha256'} for r in read(paired/'restored.json')]
    cases=read(folder/'experiments/scope_choice_v1/outcomes.json')
    choices=[]
    for item in cases:
        arm={}
        for key in ('empty','full','double','qamc'):
            state=item[key]
            assert state['choice']==item['order']['ABCD'.index(state['letter'])]
            arm[key]=[state['choice'],len(state.get('stages',[1])),
                      state.get('action') in ('NATIVE_OPEN','SPECIALIST_COMPACT')]
        choices.append([item['item'],item['active'],arm])
    return dict(strata=strata,additional=read(paired/'additional.json'),choices=choices,restored=restored)


def verify_controls():
    from collections import Counter
    import json
    archive=json.loads((root/'new_controls.json').read_bytes())
    impl=root.parents[2]/'implementation'
    if (impl/'experiments/paired_advice_v1/restored.json').exists():
        assert archive==archive_controls(impl)
    grades={r['row']:r for r in json.loads((root/'paired_grades.json').read_bytes())}
    assert len(grades)==47 and set(grades)=={s['row'] for s in archive['additional']}
    judges=['glm-5.3-flash','deepseek-flash']
    for s in archive['additional']:
        for key in ('full','double'):
            grades[s['row']]['arms'][key].update(s[key])
    strata=archive['strata']
    assert len(set(x[0] for x in strata))==35
    records=[]
    for st in ('all_A','B_only','contains_C',None):
        records.append([sum(x[i] for x in strata if st is None or x[1]==st) for i in range(2,8)])
    suitability=[]
    for key in ('full','double','withheld','writer'):
        row=[]
        for judge in judges:
            paired=[tuple(int(x['arms'][key][h][judge]) for h in ('orig','alt')) for x in grades.values()]
            row.extend([sum(v) for v in zip(*paired)]+[paired.count((1,1))])
        suitability.append(row)
    menus={(i,on):arm for i,on,arm in archive['choices']}
    assert len(menus)==32
    decisions=[]
    for key in ('empty','full','double','qamc'):
        a,b=([menus[i,on][key][0] for i in range(16)] for on in (True,False))
        decisions.append([a.count(2),b.count(0),list(zip(a,b)).count((2,0)),
                          sum(x<2 for x in a),sum(x%2 for x in a+b),
                          sum(arm[key][1] for arm in menus.values())])
    assert [sum(menus[i,on]['qamc'][2] for i in range(16)) for on in (True,False)]==[15,0]
    assert sum(menus[i,True]['qamc'][2] and menus[i,True]['qamc'][0]==2 and
               menus[i,False]['qamc'][0]==0 for i in range(16))==11
    restored=archive['restored']
    assert len(restored)==10 and all(s['prior_equal'] for s in restored)
    assert list(map(sum,zip(*(r['columns'] for r in restored))))==[8,18,6]
    assert Counter(grades[r['row']]['roles'][i] for r in restored for i in r['removed'])==dict(A=18,B=6,C=1)
    for r in restored:
        grades[r['row']]['arms']['restored']=r
    control=[]
    keys=('double','restored','writer')
    for key in keys:
        row=[]
        for j in judges:
            valid=[r for r in restored if all(grades[r['row']]['arms'][k][j] for k in keys)]
            used=whole=total=0
            for r in valid:
                g=grades[r['row']]
                flags=g['arms'][key][j]
                whole+=flags==''.join('0' if c=='A' else '1' for c in g['roles'])
                for idx in r['removed']:
                    if g['roles'][idx]=='A':
                        used+=int(flags[idx])
                        total+=1
            n=sum(int(grades[r['row']]['arms'][key]['orig'][j]) for r in restored)
            row.extend([f'{used}/{total}',f'{whole}/{len(valid)}',f'{n}/10'])
        control.append(row)
    assert records[-1]==[148,805,539,548,669,710]
    assert suitability==[[47,38,38,40,29,28],[41,33,30,36,24,21],[23,44,21,19,38,19],[39,36,30,34,30,25]]
    assert [row[2] for row in decisions]==[0,13,11,11]
    assert control==[['3/15','2/8','8/10','5/18','3/10','8/10'],
                     ['2/15','1/8','8/10','3/18','3/10','7/10'],
                     ['3/15','1/8','8/10','2/18','2/10','7/10']]
    print('Binding constraints, profile changes, paired suitability and instruction controls verified.')


def verify_further(release=None):
    import json
    import breadth
    import persist_two
    import route_bounds

    def load(filename):
        return json.loads((root/filename).read_bytes())

    repo=root.parents[2]/'implementation'
    files=['breadth.py','breadth.json','persist_two.py','persist.json','route_inputs.json','route_bounds.py']
    if (repo/'experiments/profile_switch_v1').exists():
        for file in files:
            assert (root/file).read_text(encoding='utf8')==(repo/'experiments/profile_switch_v1'/file).read_text(encoding='utf8'),file
        for module, file in [(breadth,'breadth.json'),(persist_two,'persist.json'),(route_bounds,'route_inputs.json')]:
            module.BASE=repo/'reports/qamc_contextual_match_v2_20261112'
            assert module.extract()==load(file)
    src=(root/'sections/04-interventions.tex').read_text(encoding='utf8')
    data=load('breadth.json')
    stats=breadth.counts(data)
    import paired300
    if release:
        paired300.verify_release(root, release)
    current=paired300.check(root)
    source=root.parents[2]/'implementation/experiments/mixed_prior_v1'
    if source.is_dir():
        for name in ['paired300.py','refresh300.json']:
            assert (root/name).read_text(encoding='utf8')==(source/name).read_text(encoding='utf8')
    assert current['stats']['manynet']==[40,79] and current['stats']['net']==[76,76]
    assert current['stats']['mixednet']==[4,66] and current['indexed']['net']==22
    assert '1,282 of the 1,606' in src and '1,388 positions and 182' in src
    assert stats['GPT-4.1']==[227,19,10,57,6,60]
    assert stats['veto']==[300,18,13,37,3,39] and stats['projection']==[300,9,3,3,1,8]
    ex,im=[breadth.counts(data,k)['veto'] for k in ('explicit','implicit')]
    assert ex[3:5]==[14,1] and im[3:5]==[23,2]
    x=load('route_inputs.json')
    details=list(route_bounds.slices(x))
    assert [f'{s:.2f}' for s in details[0][3]]==['63.63','49.41','32.71']
    assert [n for _,n,_,_ in details[1:]]==[234,156]
    for _,n,counts,v in details[1:]:
        assert all(f'{value:.2f}' in src for value in v[:2])
    print('Paired error counts, emphasis subgroups and source data verified.')


def verify_switch(release=None):
    from collections import Counter
    from pathlib import Path
    import analyze,format_panels,roster,json
    data,labels=analyze.load(root)
    manifest=json.loads((root/'manifest.json').read_bytes())
    if release:
        assert roster.build(Path(release))[1]==manifest
    repo = root.parents[2]/'implementation/experiments/profile_switch_v1'
    if repo.is_dir():
        for file in ['full.json','full_labels.json','query_swap.json','manifest.json',
                     'analyze.py','format_panels.py','roster.py']:
            assert (root/file).read_text(encoding='utf8')==(repo/file).read_text(encoding='utf8'),file
    assert sum(r['plan'] for r in data[::3])==20
    assert all(r['arms'][k]['sha'] for r in data for k in analyze.ARMS)
    trace=analyze.readers(data,'compiled')
    assert trace['target']==[1,0,18] and trace['isolated']==17
    assert format_panels.mechanism(data)[0][::2]==[11,9]
    assert format_panels.mechanism(data)[1]==[18,25,18,22]
    assert format_panels.mechanism(data)[3]==[19,18,19,13]
    for i,j in enumerate(analyze.JUDGES):
        paired=analyze.contrast(data,j)
        assert [round(paired[k],1) for k in ('delta','lo','hi','win','loss')]==[
            [28.3,16.7,40.,13,0],[33.3,20.,48.3,13,0]][i]
        order=['raw','compiled','empty','deployed']
        assert [analyze.metrics(data,k,j)['whole'] for k in order]==[[12,29,30,29],[14,34,32,33]][i]
    pairs=json.loads((root/'query_swap.json').read_bytes())
    assert [r['id'] for r in pairs]==manifest['ids']
    swap={row['id']:row['paired'] for row in pairs}
    assert all(i!=k and swap[k]==i for i,k in swap.items())
    for r,case in zip(pairs,data[2::3]):
        visible='M'+str(case['target']) in case['arms']['compiled']['visible']
        assert case['id']==r['id'] and r['original']['visible']==visible
    kept=Counter((r['original']['visible'],r['swapped']['visible']) for r in pairs)
    assert kept=={(True,False):17,(True,True):1,(False,False):2}
    prior=[r for r in pairs if r['original']['first']==r['swapped']['first']=='IPE']
    assert len(prior)==15 and all(r['original']['visible'] for r in prior)
    assert sum(r['swapped']['visible'] for r in prior)==1
    rating=Counter((r['original']['role'],r['swapped']['role']) for r in pairs)
    assert rating=={('C','A'):14,('C','B'):3,('C','C'):1,('B','A'):1,('B','B'):1}
    for i,j in enumerate(analyze.JUDGES):
        assert analyze.tags(labels,j)==[62,114,[66,64][i]]
        tally=Counter((a,b) for row in labels if row['judge']==j and row['guess']
                      for a,b in zip(row['gold'],row['guess']))
        assert tally['C','C']==19 and tally['A','B']==[47,48][i]
        group=[analyze.metrics(data,arm,j,'C') for arm in ['empty','compiled','raw']]
        assert [(g['suitable'],g['quality_n']) for g in group]==[
            [(10,19),(20,20),(19,20)],[(7,20),(16,20),(17,20)]][i]
        assert [analyze.metrics(data,arm,j)['suitable'] for arm in ['empty','compiled','raw']]==[
            [48,58,59],[43,53,55]][i]
    print('Profile controls, assignment contrasts and question exchanges verified.')



def verify_prior(release):
    from pathlib import Path
    import json
    import prior_counts as pc
    import scope_steps
    import analyze,roster
    repo=root.parents[2]/'implementation/experiments/profile_switch_v1'
    if repo.is_dir():
        for path in ['scope_steps.py','prior_counts.py','prior_full.json']:
            assert (root/path).read_text(encoding='utf8')==(repo/path).read_text(encoding='utf8'),path
    if release:
        assert roster.check_overlap(Path(release))==dict(frozen=102,whole_strings=101,repeated_ids=[147])
    data,_=analyze.load(root)
    stages,ids=scope_steps.study(data)
    assert ids==[8,62,148,164,181]
    rows=pc.read()
    import trace_support
    trace_support.check(root)
    assert 'Five questions exhibit both patterns' in (root/'sections/controls.tex').read_text(encoding='utf8')
    independent=[r for r in rows if r['id']!=147]
    for i,j in enumerate(analyze.JUDGES):
        assert [pc.total(rows,k,j,'ABC')['whole'] for k in ['raw','gate','compiled']]==[
            [12,24,29],[14,29,34]][i]
        assert [pc.total(independent,k,j,'ABC')['whole'] for k in ['raw','compiled']]==[
            [12,29],[14,33]][i]
        assert pc.paired(rows,j,b='gate',group='ABC')[-1]==0.0625
        assert list(scope_steps.exposed(stages,j))[3][1:3]==[(17,7),(18,9)][i]
        assert pc.paired(rows,j)==[[3,8,9,-25,-55,5,0.2265625],[4,7,9,-15,-45,20,0.548828125]][i]
        assert [pc.total(independent,k,j,'D')['whole'] for k in ['compiled','prior']]==[[3,8],[5,8]][i]
        assert all(pc.total(rows,k,j)['delivered']==80 for k in pc.KEYS)
        assert all(pc.total(rows,k,j,'D')['graded']==20 for k in pc.KEYS)
    assert all('M'+str(r['labels'].index('B')) not in r['arms']['prior']['visible'] for r in rows[3::4])
    assert sum(all(r['arms']['prior'][j]['use'][r['labels'].index('B')]=='1' for j in analyze.JUDGES)
               for r in rows[3::4])==10
    assert sum(bool(r['arms']['compiled']['visible'])!=bool(r['arms']['prior']['visible']) for r in rows)==4
    for exposed,n in [(True,8),(False,3)]:
        sub=[r for r in rows[3::4] if ('M'+str(r['labels'].index('B')) in r['arms']['compiled']['visible'])==exposed]
        assert len(sub)==10
        assert sum(all(r['arms']['compiled'][j]['use'][r['labels'].index('B')]=='1'
                       for j in analyze.JUDGES) for r in sub)==n
    shared = [r for r in rows if r['arms']['compiled']['visible'] and
              r['arms']['compiled']['visible']==r['arms']['prior']['visible']]
    assert len(shared)==16 and len({r['id'] for r in shared})==11
    assert all(len(r['arms']['compiled']['visible'])==1 and
               r['arms']['compiled']['packet']!=r['arms']['prior']['packet'] for r in shared)
    assert [[pc.total(shared,k,j)['whole'] for j in pc.JUDGES] for k in ('prior','compiled')]==[[10,9],[7,8]]
    for case,exposed,before,after in [(62,['M2'],'1110','0010'),(8,['M3'],'1001','0001')]:
        r=next(r for r in rows if r['id']==case and r['role']=='C')
        assert r['arms']['compiled']['visible']==exposed
        for j in pc.JUDGES:
            for arm,flags in [('raw',before),('compiled',after)]:
                assert r['arms'][arm][j]==dict(use=flags,suitable='1')
    print('Matched-access checks, mixed profiles and repeated-record sensitivity verified.')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--release', help='Optional pinned RPEval source ZIP for role counts')
    args = parser.parse_args()
    verify()
    verify_pairs(args.release)
    verify_paired()
    verify_assigned(args.release)
    import qwen_full
    qwen_full.verify(root,t)
    verify_controls()
    verify_further(args.release)
    verify_switch(args.release)
    verify_prior(args.release)

    import screen19
    measures, labels=screen19.paired(root)
    chart=(root/'channels.tex').read_text(encoding='utf8')
    labels=['Empty','Full','Both off','Access only','Prior Drive','Kept records alone','Compiled']
    for name,key in zip(labels, screen19.ARMS):
        cells=[r'\pairscore{'+str(a)+'}{'+str(b)+'}' for a,b,*rest in
               (measures[key,j] for j in screen19.JUDGES)]
        assert name+' & '+' & '.join(cells) in chart
    assert [measures['off',j][-1] for j in screen19.JUDGES]==[[24.6,10.5,38.6],[29.8,14.0,45.6]]
    appendix=(root/'sections/07-appendices.tex').read_text(encoding='utf8')
    assert '10.5,38.6' in appendix and '14.0,45.6' in appendix
    assert screen19.finance(root)==[[94,123012,93314],[141,202912,81930],[141,211804,90822],[211,356382,82915]]
    assert '141 calls, against 211' in (root/'sections/03-results.tex').read_text(encoding='utf8')
    assert screen19.supplements(root)['1']==58
    print('Verified the 19-question comparison, cost and supplementary grades.')
    import mechanism_panels
    mechanism_panels.check(root)
    import verify_scope
    verify_scope.check(root)
    print('Writer inputs, source selection, and all four paired judgments verified.')
    import paired_summary
    paired_summary.check_extra(root)
    import fresh_weights
    assert fresh_weights.evaluate(root, args.release) == [15.33333333, 30.5]
    assert '3^{17}' in appendix and '53 and 49 suitable answers with 17 openings' in appendix
    intervention=(root/'sections/04-interventions.tex').read_text(encoding='utf8')
    assert 'at least 62' in intervention
    assert '185 of 300' in intervention and 'solves 109' in intervention
    assert '218 and 245' in intervention and (185-109)+(218-245)==49
    import trace47
    import json as raw_json
    from re import findall
    records, profiles, suitability = [raw_json.loads((root/name).read_bytes())
        for name in ('packet47.json','mixed47.json','paired_grades.json')]
    traced=trace47.check(records, profiles, suitability)
    seen=paired_summary.results(root/'mixed47.json')
    compact=(root/'exposure.tex').read_text(encoding='utf8')
    for name,k in zip(['Full','Prior Drive','Drive + Support',r'\rowcolor{ours}Compiled'], paired_summary.ARMS):
        macro=[seen[g]['counts'][k][2] for g in paired_summary.GRADERS]
        cells=list(map(str,seen['seen'][k])) + [(r'\best{'+str(v)+'}') if k=='drive' else str(v) for v in macro]
        assert name+' & '+' & '.join(cells)+r'\\' in compact
    counts=traced['by_stage']
    chart=findall(r'\\roleline\{(\w+)\}((?:\{\d+\}){4}) & \\splitbar((?:\{[\d.]+\}){4})',compact)
    assert [x[0] for x in chart]==['I','S','D','All']
    for ix,(_,row,sizes) in enumerate(chart):
        cells=[sum(v) if ix==3 else v[ix] for v in counts.values()]
        assert cells==list(map(int,findall(r'\d+',row)))
        bars=list(map(float,findall(r'[\d.]+',sizes)))
        assert len(bars)==4 and abs(sum(bars)-52)<.01
        assert all(abs(52*v/sum(cells)-bar)<.015 for v,bar in zip(cells,bars))
    print('Checked source attrition, common-writer figure, paired deployed judgments and links.')

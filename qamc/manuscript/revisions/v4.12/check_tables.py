"""Verify the displayed tables using the data shipped with this revision."""
from pathlib import Path
import re,csv
from decimal import Decimal as D
root=Path(__file__).resolve().parent
def read_tables(directory):
 text='\n'.join(x.read_text(encoding="utf8") for x in sorted((directory/'sections').glob('*.tex')))
 ts=re.findall(r'\\begin\{(?:widetable|tabularx)\}(.*?)\\end\{(?:widetable|tabularx)\}',text,flags=re.S)
 assert len(ts)==11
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
 rows=[r for r in data if r['table']=='10' and 6<=(int(r['row'])-1)%10+1<=10]
 assert len(rows)==80 and all(grader+' grader' in r['comparison'] for r in rows)
 panels=(root/'sections/07-appendices.tex').read_text(encoding='utf8')
 assert panels.count(' & '+grader+' & ')==2 and grader+' grades cover' in panels
 assert grader in (root/'sections/03-results.tex').read_text(encoding='utf8')
 for r in data:
  i,j,k=[int(r[f]) for f in ('table','row','metric_index')]
  shown=r['value']
  if i==10 and j>=16 and k<=2:
   from decimal import ROUND_HALF_UP
   shown=str(D(shown).quantize(D('0.1'),rounding=ROUND_HALF_UP))
  assert t[i][j-1][k-1]==shown,(r,t[i][j-1][k-1])
 assert sum(len(row) for rows in t.values() for row in rows)==len(data)
 assert [r[:2] for r in t[5][:3]]==[r[:2] for r in t[11][:3]]
 assert t[6]==t[12][:4] and bold[6]==bold[12][:4]
 import check_persist
 cells,pairs,ci,bu,counts,passes=check_persist.report(root)
 assert cells==t[3] and bu==[16.25,42.0]
 assert f'{sum(counts)} matched tasks' in (root/'sections/03-results.tex').read_text(encoding='utf8')
 assert f'{ci[0]:.2f},{ci[1]:.2f}' in (root/'sections/12-comparisons.tex').read_text(encoding='utf8')
 for j in range(5):
  for w in (0,1):
   scores=t[7][j][3*w:3*w+3]
   assert scores[2]==t[8][5*w+j][0]
   assert t[10][10*w+j]==scores[:2]+t[8][5*w+j]
 def leaders(i,rows,up):
  for k,a in enumerate(up):
   vals=[D(t[i][j][k]) for j in rows]
   best=(max if a else min)(vals)
   assert [bold[i][j][k] for j in rows]==[v==best for v in vals],(i,rows,k)
 for i,block,up in [(2,3,[1,0,1,1,1]),(3,3,[1]*4),(4,6,[1]*4),(5,4,[1]*4),
                    (6,2,[1,0,1,1,1]),(7,6,[1,1,0]*2),(8,5,[0]*6),(9,2,[0]*6),
                    (10,5,[1,1]+[0]*6),(12,2,[1,0,1,1,1])]:
  for start in range(0,len(t[i]),block):
   n=5 if i in (4,7) else block
   leaders(i,range(start,start+n),up)
   if n!=block:
    for k,a in enumerate(up):
     base=(max if a else min)(D(row[k]) for row in t[i][start:start+4])
     assert D(t[i][start+4][k])-base==D(t[i][start+5][k]),(i,k)
 for lo,hi in [(0,3),(3,6),(6,8),(8,10)]:
  leaders(11,range(lo,hi),[1,1]+[0]*6)
 print(f'{len(data)} numeric entries verified. Repeated values, column leaders and deltas pass, including the GPT-4.1 implicit Macro comparison.')
def verify_probe():
 labels = ['Both','Record only','Action only','Neither']
 visible = ['11','10','01','00']
 expected = [['10/19','30/31','9/24','31/33'], ['7/19','30/31','7/24','31/33'],
             ['3/19','28/31','3/24','30/33'], ['4/19','27/31','2/24','31/33']]
 probe=(root/'probe.tex').read_text(encoding='utf8')
 for name, row in zip(labels,expected):
  line=next(l for l in probe.splitlines() if l.startswith(name+' &'))
  assert [v+'/'+n for v,n in re.findall(r'\{(\d+)\}\{(\d+)\}',line)] == row[::2]
 for idx in (1,3):
  assert ', '.join(v[idx] for v in expected[:3])+' and '+expected[-1][idx] in probe
 outcomes = root.parents[2]/'implementation/experiments/linked_withdrawal_v1/outcomes.json'
 if outcomes.is_file():
  import json
  rows=json.loads(outcomes.read_bytes())
  for idx,judge in enumerate(['glm-5.3-flash','deepseek-flash']):
   full=[r for r in rows if all(r['arms'][k][judge] for k in visible)]
   for k,exp in zip(visible,expected):
    target=[int(r['arms'][k][judge][r['target']]) for r in full]
    other=[int(b) for r in full for b,t in zip(r['arms'][k][judge],r['roles']) if t in 'BC']
    assert [f'{sum(x)}/{len(x)}' for x in (target,other)]==exp[2*idx:2*idx+2]
  print('Withdrawal figure verified against per-question grades.')
 else:
  print('Withdrawal figure verified against the bundled counts.')

def verify_roles():
 text=(root/'roles.tex').read_text(encoding="utf8")
 nums=re.findall(r"(\d+)/(\d+)",text.split(r"\end{tabular}")[0])
 expected=['192/197 6/39 1/39 2/46','117/197 28/39 36/39 8/46','185/197 26/39 25/39 25/46','187/197 33/39 36/39 32/46',
           '182/187 14/35 0/36 4/44','116/187 27/35 32/36 7/44','175/187 24/35 23/36 22/44','177/187 29/35 33/36 27/44']
 assert ' '.join('/'.join(pair) for pair in nums)==' '.join(expected)
 rows=[l for l in text.splitlines() if l.startswith(('Empty &','Full &','One &','Relevant &'))]
 assert len(rows)==8
 for i,line in enumerate(rows):
  for j,c in enumerate(line.split('&')[1:]):
   best=max(int(nums[16*(i//4)+j+4*k][0]) for k in range(4))
   assert (r'\best' in c)==(int(nums[4*i+j][0])==best)
 p=root.parents[2]/'implementation/experiments/role_composition_v1/outcomes.json'
 if p.exists():
  import json
  data=json.loads(p.read_bytes())
  cells=[]
  for judge in ('glm-5.3-flash','deepseek-flash'):
   complete=[r for r in data if all(c[judge] for c in r['arms'].values())]
   for arm in ('empty','full','one','applicable'):
    for role in ('A','B','C','whole'):
     values=[]
     for r in complete:
      b=[(v=='1')==(y!='A') for v,y in zip(r['arms'][arm][judge],r['roles']) if role=='whole' or y==role]
      values.extend([all(b)] if role=='whole' else b)
     cells.append((str(sum(values)),str(len(values))))
  assert cells==nums
 print('All 32 role fractions and leaders in Table 13 verified.')

def verify_pairs(release=None):
    """Check the statements about Figure 4 and the multi-preference cases."""
    import json
    from collections import Counter
    from math import comb
    from zipfile import ZipFile

    figure = (root/'sections/04-interventions.tex').read_text(encoding='utf8')
    discussion = (root/'sections/05-discussion.tex').read_text(encoding='utf8')
    app = (root/'sections/07-appendices.tex').read_text(encoding='utf8')
    counts = re.findall(r'\\flips\{(\d+)\}\{(\d+)\}', figure)
    discordant = [(int(a), int(b)) for a, b in counts]
    assert discordant == [(28,39), (35,48), (3,6), (1,6)]
    by_size=[(47,32),(16,55),(4,12)]
    assert tuple(map(sum,zip(*discordant[:2])))==tuple(map(sum,zip(*by_size[:2])))==(63,87)
    assert tuple(map(sum,zip(*discordant[2:])))==by_size[2]
    details=(root/'sections/08-components.tex').read_text(encoding='utf8')
    def exact(x, y):
        return min(1, 2*sum(comb(x+y, k) for k in range(min(x,y)+1))/2**(x+y))
    for x, y in [*by_size, (63, 87), (67, 99)]:
        p = exact(x, y)
        assert ('p<0.001' if p < .001 else f'p={p:.3f}') in figure+details
    assert '132 of 300' in details and '163 of 300' in details
    assert '1,388 positions and 182 whole answers' in figure
    assert '1,282 of the 1,606' in figure and 'at least 62 mixed' in figure
    assert 182 - 120 == 62 and 300 - 120 == 180
    comparisons = [('multi', 296, 115, 20), ('single', 299, 43, 71),
                   ('multi', 227, 76, 16), ('single', 290, 34, 60)]
    # The first two rows check the archived panel only. Qwen comparisons use paired300.
    assert '91--120 wins and 15--44 losses' in app and '4 to 66' in app
    for _, _, x, y in comparisons[2:]:
        assert f'{x} and {y}' in app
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
        assert rates(matched,method)==t[7][k][3:5]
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
    print('Figure 4, QAMC ablations and paired system counts verified against archived grades.')

def verify_paired():
    """Verify all role fractions and paired counts of the two fixed-writer tests."""
    import json
    from math import comb
    rows=json.loads((root/'paired_grades.json').read_bytes())
    assert len({row['row'] for row in rows})==len(rows)==47
    assert sum(row['changed'] for row in rows)==28
    models=['glm-5.3-flash','deepseek-flash']
    names=['empty','irrelevant','full','applicable','double','withheld','writer']
    text=(root/'sections/09-paired.tex').read_text(encoding='utf8')
    table=text.split(r'\end{tabular*}')[0]
    data=[ln for ln in table.splitlines() if ln.count('&')==10][1:]
    assert len(data)==7
    def get(r,k,m):
        return r["arms"][k][m]
    def ok(r,k,m):
        return get(r,k,m)==''.join('0' if y=='A' else '1' for y in r['roles'])
    for ln,k in zip(data,names):
        observed=[v.strip() for v in ln.rstrip('\\').split('&')[1:]]
        cells=[]
        for m in models:
            valid=[r for r in rows if get(r,k,m)]
            cells.append(str(len(valid)))
            for role in 'ABC':
                bits=[b for r in valid for b,y in zip(get(r,k,m),r['roles']) if y==role]
                cells.append(str(bits.count('0' if role=='A' else '1'))+'/'+str(len(bits)))
            cells.append(str(sum(ok(r,k,m) for r in rows)))
        assert cells==observed,(k,cells,observed)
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
    rendered=[list(map(int,re.findall(r"\d+",l.split("&",1)[1]))) for l in text.splitlines()
              if l.startswith(("GLM-5.3-Flash &","DeepSeek-Flash &",r"\rowcolor{ours}Agreed events &"))]
    assert vals==rendered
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
    from fractions import Fraction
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
    text='\n'.join((root/'sections'/name).read_text(encoding='utf8') for name in ('10-routes.tex','11-choice.tex'))
    blocks=[s.split(r'\end{tabular*}')[0] for s in text.split(r'\begin{tabular*}')[1:]]
    assert len(blocks)==4
    for idx,(block,data) in enumerate(zip(blocks,[records,suitability,decisions,control])):
        parsed=[]
        for line in block.splitlines():
            if line.count('&')!=6:
                continue
            cells=[c.strip() for c in line.rstrip('\\').split('&')[1:]]
            values=[re.sub(r'\\best\{([^}]+)\}',r'\1',c) for c in cells]
            if not all(re.fullmatch(r'\d+(/\d+)?',v) for v in values):
                continue
            pos=len(parsed)
            assert list(map(str,data[pos]))==values, (idx+16,pos,values)
            for k,c in enumerate(cells):
                marked=r'\best' in c
                if idx==0:
                    assert marked==(k>=2 and data[pos][k]==max(data[pos][2:]))
                else:
                    best=min if (idx==2 and k>=3) or (idx==3 and k%3==0) else max
                    assert marked==(Fraction(values[k])==best(Fraction(r[k]) for r in data))
            parsed.append(values)
        assert len(parsed)==len(data)
    print('Tables 16-19, leaders, memory access and instruction counts verified.')



def rows_from_block(block):
    for line in block.splitlines():
        cells = [c.strip() for c in line.rstrip('\\').split('&')]
        cleaned = [re.sub(r'\\best\{([^}]+)\}',r'\1',c) for c in cells]
        if len(cells) < 3 or not re.match(r'^\d',cleaned[-1]):
            continue
        yield cleaned, [r'\best' in c for c in cells]


def verify_further(release=None):
    import json
    from fractions import Fraction
    import breadth
    import persist_two
    import route_bounds
    from math import floor,ceil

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
    src=(root/'sections/12-comparisons.tex').read_text(encoding='utf8')
    blocks=[s.split(r'\end{tabular*}')[0] for s in src.split(r'\begin{tabular*}')[1:]]
    assert len(blocks)==3
    d1,d2,d3=[list(rows_from_block(b)) for b in blocks]
    assert len(d1)==5 and len(d2)==len(d3)==4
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
    order=['onewins','oneloss','manywins','manyloss','manynet','net']
    def interval(r):
        return str(r[0]) if r[0]==r[1] else f'{r[0]}--{r[1]}'
    assert d1[0][0][1:]==['300']+[interval(current['stats'][key]) for key in order]
    assert d1[1][0][1:]==['100']+[str(current['indexed'][key]) for key in order]
    assert list(stats.values())[0]==[296,42,15,73,5,95]
    for (cells,bold), (n,w1,l1,w2,l2,total) in zip(d1[2:],list(stats.values())[1:]):
        assert cells[1:]==list(map(str,[n,w1,l1,w2,l2,w2-l2,total]))
    ex,im=[breadth.counts(data,k)['veto'] for k in ('explicit','implicit')]
    assert ex[3:5]==[14,1] and im[3:5]==[23,2]
    x=load('route_inputs.json')
    details=list(route_bounds.slices(x))
    assert [f'{s:.2f}' for s in details[0][3]]==['63.63','49.41','32.71']
    for (cells,marked),(_,n,counts,v) in zip(d2[:2],details[1:]):
        assert cells[2:]==[str(n)]+[f'{v[i]:.2f}' for i in (2,1,0)]
        assert marked[3:]==[v[i]==max(v) for i in (2,1,0)]
    intervals=route_bounds.route_table(x)
    for i,(cells,marked) in enumerate(d2[2:]):
        block=intervals[['compiled','delegated'][i]]
        fmt=lambda a,b: f'{floor(10*a)/10:.1f}--{ceil(10*b)/10:.1f}'
        assert cells[2:]==[str([77,118][i])]+[fmt(*block[j]) for j in (2,1,0)]
        assert marked[3:]==[False,False,True] and block[0,0]>max(block[1,1],block[2,1])
    import check_persist
    _,pairs,_,_,_,passes=check_persist.report(root)
    for (cells,marked),(track,c),ma in zip(d3,pairs,passes[1]+[78]):
        vals=[c[2],c[3],ma]
        assert cells==[track,str(c[0])]+list(map(str,vals+c[4:6]))
        assert marked[2:5]==[v==max(vals) for v in vals]
    print('Tables 20-22, paired error counts, path intervals and eligible passes verified.')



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
    import contrast
    assert (root/'trade.tex').read_text(encoding='utf8').strip()==contrast.panel().strip()
    for name,fn in [('switch',format_panels.panels),
                    ('access',format_panels.access_panel)]:
        assert (root/(name+'.tex')).read_text(encoding='utf8').strip()==fn(data).strip(),name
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
    print('Profile controls, Tables 23-24, assignment contrasts and question exchanges verified.')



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
    support=(root/'sections/14-prior.tex').read_text(encoding='utf8')
    assert '\n'.join(trace_support.check(root)) in support
    assert 'Five questions exhibit both patterns' in (root/'sections/controls.tex').read_text(encoding='utf8')
    assert pc.panel(rows).strip()==(root/'prior_panel.tex').read_text(encoding='utf8').strip()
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
    print('Table 25, matched-access checks, mixed profiles and repeated-record sensitivity verified.')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--release', help='Optional pinned RPEval source ZIP for role counts')
    args = parser.parse_args()
    verify()
    verify_probe()
    verify_roles()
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
    assert '10.5,38.6' in next((root/'sections').glob('13-*.tex')).read_text(encoding='utf8')
    text=(root/'mixed.tex').read_text(encoding='utf8')
    for calls,total,w in screen19.finance(root):
        assert str(calls) in text and f'{total:,}' in text
    assert screen19.supplements(root)['1']==58 and '240/283' in text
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
    assert '15.33 to 30.50' in (root/'weights.tex').read_text(encoding='utf8')
    intervention=(root/'sections/04-interventions.tex').read_text(encoding='utf8')
    assert '15.33 points over Des2Gen' in intervention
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

"""Verify the displayed tables using the data shipped with this revision."""
from pathlib import Path
import re,csv
from decimal import Decimal as D
root=Path(__file__).resolve().parent
def read_tables(directory):
 # Keep the original panel IDs stable in the CSV across changes of layout.
 # Panels 1,2,3,5,6,9 are Tables 1-6. Panel 4 is the standalone role control.
 # Panels 7,8,10,11,12 are the five extra panels in tabulations.tex.
 # Panel 14 stores Table 7 on the mixed profiles affected by projection.
 # Panel 13 stores the earlier BenchPreS table, now only shown in S1.
 files=['sections/02-pairs.tex','derived/role_control.tex','sections/04-interventions.tex','derived/severity.tex',
        'sections/07-appendices.tex','derived/components.tex']
 text='\n'.join((directory/x).read_text(encoding='utf8') for x in files)
 ts=re.findall(r'\\begin\{(?:widetable|tabularx)\}(.*?)\\end\{(?:widetable|tabularx)\}',text,flags=re.S)
 assert len(ts)==11
 out={};bold={}
 for i,t in enumerate(ts,1):
  out[i]=[];bold[i]=[]
  for l in t.splitlines():
   if '&' not in l:continue
   vals=[];emph=[]
   for c in l.split('&')[1:]:
    x=re.sub(r'\\best\{([^}]+)\}',r'\1',c).replace('$','').replace('\\\\','').strip()
    if re.fullmatch(r'[+-]?\d+\.\d+',x) or (i==4 and x.isnumeric()):
     vals.append(x);emph.append('\\best' in c)
   if vals:out[i].append(vals);bold[i].append(emph)
 return out,bold
t,bold=read_tables(root)
def check_mechanisms():
 from mechanism_evidence import report
 r=report(root)
 p=r['projection']
 assert [p[k] for k in ('profiles','narrowed','affected_questions','removed_sources',
                          'removed_references','multi_channel')]==[80,13,10,22,28,5]
 fig=(root/'figures/withdrawal.tex').read_text(encoding='utf8')
 broken=[int(k) for k in re.findall(r'^\\usesrow.*\{(\d+)\}\{\d+\}\{\d+\}$',fig,re.M)]
 assert broken==[0,0,r['projection']['removed_references'],0]
 bars=[list(map(int,row)) for row in re.findall(r'^\\usesrow.*\{(\d+)\}\{(\d+)\}$',fig,re.M)]
 arms=('original','uses','records','joint')
 assert bars==[r['cross'][k]['ignore'] for k in arms]==[[10,11],[8,8],[1,1],[1,1]]
 assert [r['cross'][k]['support'] for k in arms]==[[6,5],[5,5],[3,3],[3,2]]
 assert all(v==dict(fewer=1,more=1) for v in r['records_to_joint_ignore'])
 a=r['allocation']
 assert (a['profiles'],a['openings'])==(57,18)
 assert [(x['observed'],round(x['mean'],2),round(100*x['fraction'],2))
         for x in a['suitable']]==[(54,49.67,.58),(49,43.67,.12)]
 assert [(x['observed'],round(x['mean'],2)) for x in a['exact']]==[(24,24.67),(28,26.00)]

def check_letter_routes(prose):
 from matched import check, Q, D as des2gen
 first=check(root)
 for label,route in [('model','delegated'),('direct','compiled')]:
  group=first['first_'+route]['all']
  sizes=group['common']
  # Each round has the same weight even when matched counts vary.
  def rate(method):
   counts=group['scores'][method]['passes']
   return sum(D(100)*wins/n for wins,n in zip(counts,sizes,strict=True))/len(sizes)
  sentence=next(s for s in prose.split('. ') if 'With '+label+' selection (' in s)
  expected=[str(sum(sizes)),f'{rate(Q):.2f}',f'{rate(des2gen):.2f}']
  assert re.findall(r'\d+(?:\.\d+)?',sentence)==expected,(label,expected,sentence)

def check_selector_use():
 import json
 rows=json.loads((root/'results.json').read_bytes())
 cafe=rows[22]
 assert cafe['panel']=='constructed80' and not cafe['same'] and cafe['labels']=='BAAC'
 changed=[r for r in rows if r['panel']=='constructed80' and not r['same']]
 assert len(changed)==7
 assert tuple(''.join(r['labels'] for r in changed).count(c) for c in 'ABC')==(16,5,7)
 for grader,expected in [('glm-5.3-flash',((6,3,7),(0,2,7))),
                         ('deepseek-flash',((6,4,7),(1,2,7)))]:
  for arm,mask,counts in zip(('base','prior'),('1001','0001'),expected,strict=True):
   assert cafe[arm][grader]==dict(use=mask,suitable='1')
   labels=[(c,int(u)) for r in changed
           for c,u in zip(r['labels'],r[arm][grader]['use'],strict=True)]
   assert tuple(sum(v for c,v in labels if c==role) for role in 'ABC')==counts


def check_studies():
 check_selector_use()
 check_letter_routes((root/'sections/08-components.tex').read_text(encoding='utf8'))
 from coverage_bounds import sensitivity
 from panels import report
 from paired import report as compare
 bounds=sensitivity(root)
 for name,lo,hi in [('compiled_draft_vs_Des2Gen',11.69,14.72), ('delegated_vs_Des2Gen',3.67,9.60)]:
  assert [round(x,2) for x in bounds[name]['arbitrary_missing_pp']]==[lo,hi]
 groups=report(root)
 app=(root/'derived/plans.tex').read_text(encoding='utf8')
 rows=[l.removeprefix(r'\rowcolor{ours}') for l in app.splitlines()
       if re.match(r'^(?:\\rowcolor\{ours\})?(?:Empty|Full|Gate|Prior Drive|Compiled) &',l)]
 assert len(rows)==10
 t[12]=[]
 for block,key in enumerate(('planned','no_plan')):
  truth=groups[key]
  for line,values in zip(rows[block*5:block*5+5],truth):
   name,*columns=line.split('&')
   scores=list(map(int,re.findall(r'\d+',line)))
   assert [name.strip(),*scores]==values
   assert [r'\best' in c for c in columns]==[v==max(row[k] for row in truth) for k,v in enumerate(scores,1)]
   t[12].append(list(map(str,scores)))
 assert groups['screened57']==[['Empty',46,30,40,31],['Full',56,12,52,14],['Gate',54,24,49,28],
                               ['Prior Drive',54,36,49,41],['Compiled',55,29,50,33]]
 for judge,n,net in [('GLM',13,17),('DeepSeek',12,19)]:
  assert groups['paired57']['Full'][judge]['exact']['questions']==dict(wins=n,ties=19-n,losses=0,net=net)
 paired=compare(root)
 for judge,a,m in [('qwen3.8-flash-next',247,27),('glm-5.3-flash',250,29)]:
  pair=paired['mixed47'][judge]
  assert pair['micro']['compiled']==a and pair['micro']['prior_only']==a+2
  assert pair['macro']['compiled']==pair['macro']['prior_only']==m
 for judge,counts in [('glm-5.3-flash',[77,77,32,35]),('deepseek-flash',[71,68,40,42])]:
  pair=paired['constructed80'][judge]
  assert [pair[k][v] for k in ('suitable','exact') for v in ('compiled','prior_only')]==counts
 import json
 gains=[]
 for item in json.loads((root/'results.json').read_bytes()):
  if item['panel']!='constructed80' or item['same']:
   continue
  old,new=(item[k]['deepseek-flash'] for k in ('base','prior'))
  target=''.join('0' if c=='A' else '1' for c in item['labels'])
  if old['use']!=target and new['use']==target:
   gains.append((old['suitable'],new['suitable']))
 assert len(gains)==3 and gains.count(('1','0'))==2

def check_questions():
 import json,controls,shared,frontier,reuse,panels,analyze_grid
 assert reuse.check(root)['shared']['both_off']==[1271,345,84,63]
 assert reuse.check(root)['multiple']['both_off']==[1038,112,52,16]
 a=controls.report(root)
 for j,counts,ci in [('glm-5.3-flash',[15,29,60,58,10,4],[10.,36.67]),('deepseek-flash',[16,34,54,53,14,4],[15.,45.])]:
  assert [a[j][k] for k in ('off','on','suitable_off','suitable_on','veto_net','projection_net')]==counts
  assert a[j]['ci_pp']==ci
 rows=[r for r in panels.profiles(root) if r['tag']!='D']
 assert len(rows)==60
 def outcomes(arm):
  return [str(sum(panels.value(r,arm,j)[k] for r in rows)) for j in range(2) for k in range(3)]
 off=[0]*6
 for q in json.loads((root/'controls.json').read_bytes()):
  for i,(_,before,after) in enumerate(q['profiles']):
   gold=''.join(str(int(i!=0 and n==q['slot'])) for n in range(4))
   for j,bits in enumerate(before):
    v=int(bits[4]);e=int(gold==bits[:4])
    for k,v0 in enumerate((v,e,v*e)):
     off[j*3+k]+=v0
 assert [outcomes(arm) for arm in panels.ARMS[:4]]+[list(map(str,off)),outcomes('Compiled')]==t[4]
 r=shared.report(root)
 g=r['both_judges']
 assert [g[k] for k in ('gains','gains_compatible','gains_both_drafts_compatible',
                         'gains_exclusive','gains_alternate_disputed','exclusive','exclusive_off_passes_both')]==[14,10,8,2,2,6,4]
 assert r['glm-5.3-flash']['gain_exclusive']['cells']==[[3,13],[6,25]]
 assert r['deepseek-flash']['gain_exclusive']['cells']==[[5,10],[4,28]]
 f=frontier.report(root)
 base=f['recovered_57']
 assert base['assignments']==3**17
 assert base['both_exact']['assignments']==864 and base['both_suitable']['assignments']==729
 assert base['both_exact']['secondary_ceiling']==[53,47] and base['both_suitable']['primary_max']==[56,50]
 assert len(base['witnesses']['conflicts'])==4 and base['strictly_beat_gate_on_all_four']==2007
 assert f['complete_51']['both_exact']['secondary_loss']==[3,2]
 assert f['recovered_76']['both_exact']['secondary_loss']==[2,3]
 a=analyze_grid.compare(root/'decisions.json')['arms']
 assert [a[k]['both'] for k in ('empty','prior','compiled','deployed','broad','full')]==[0,6,13,12,16,16]
 assert a['prior']['fact']==32 and a['prior']['visible']==15

def check_choice():
 import joint_choice,disagreement,openings,score,exposure
 paired_inputs=exposure.check()
 assert len(paired_inputs['complete_menus'])==12
 assert paired_inputs['complete_totals']==[[24,24],[12,24]]
 assert paired_inputs['unique_change']==[-1,0] and paired_inputs['tied_change']==[16,19]
 pools=joint_choice.report(root)['bsp']
 assert pools['EQ']['GLM']==[67,80,83,13,3]
 assert pools['EQ']['DeepSeek']==[57,70,74,13,4]
 assert [pools[k]['intersection'][:3] for k in ('EQ','EB','EF','EQBF')]==[
  [56,69,73],[56,69,76],[56,82,86],[56,87,89]]
 bounds=disagreement.report(root)[0]
 assert bounds['pool']=='EQ' and bounds['questions']==47
 assert bounds['resolutions']==2**19 and bounds['shared_fraction'][0]=='10/17'
 assert bounds['worst_pair']==(10,7)
 costs=openings.report(root)['recovered_57']
 assert costs['suitability_cost']==[[2,3],[1,1],[3,3]]
 assert costs['nearest_repair']==2 and costs['compulsory']==[0,0]
 menu=score.report()
 vals=menu['compiled']
 assert [vals[s]['correct'] for s in ('unique','tied')]==[31,28]
 assert [[vals[s]['all'+k] for k in 'BSP'] for s in ('unique','tied')]==[[18,32,32],[9,15,28]]
 assert vals['both_valid']==13 and vals['valid_menus']==15
 fig=(root/'figures/price.tex').read_text(encoding='utf8').replace(r'\textbf{16}','16')
 bars=re.findall(r'^\\pairrow.*\{(\d+)\}\{(\d+)\}\{(\d+)\}$',fig,re.M)
 assert [[int(x) for x in bar] for bar in bars]==[
  [r['unique']['paired'],r['tied']['paired'],r['both_prices']] for r in menu.values()]
 import json
 choices=re.findall(r'^\\pairrow.*?\}\{([A-D])\}\{([A-D])\}\{\d+\}\{\d+\}\{\d+\}$',fig,re.M)
 assert list(menu)==['empty','full','prior','broad','before','stripped','compiled','deployed']
 for pos,(path,grid) in enumerate([(exposure.TIED,exposure.grid.verify()),(exposure.UNIQUE,exposure.unique_minimum())]):
  row=json.loads(path.read_bytes())['rows'][21]
  (task,history),g=grid[21]
  assert (g['item'],g['side'],g['winner'])==(10,1,2+pos)
  assert [x[2] for x in g['offers']]==[24,30,27+pos,27]
  assert [c[pos] for c in choices]==['ABCD'[row['arms'][name]['choice']] for name in menu]
  assert {'required','secondary'}<=set(row['arms']['compiled']['roles'])
  if pos==0:
   assert len({row['arms'][name]['request'] for name in ('compiled','full','stripped')})==1
 assert r'C\enspace Black & 25\,cm & \textbf{27} & 28' in fig
 assert r'D\enspace White & 25\,cm & 27 & \textbf{27}' in fig
 import contrast
 run=contrast.report(json.loads((root/'price_extra.json').read_bytes()))
 assert run['requests']==dict(original=92,added=4,added_assignments=7,invalid_added=0)
 assert run['totals']==dict(unique=[32,32],tied=[16,32])
 assert [run['adding_secondary'][k]['changed'] for k in ('tied','unique')]==[16,0]
 ablation=re.findall(r'^\\choicecount.*\{(\d+)/32\}\{(\d+)/32\}$',fig,re.M)
 assert [list(map(int,row)) for row in ablation]==list(map(list,zip(run['totals']['tied'],run['totals']['unique'])))
 bar3=(root/'figures/benefit.tex').read_text(encoding='utf8')
 rows=re.findall(r'^\\parts.*\{(\d+)\}\{(\d+)\}$',bar3,re.M)
 chart=[pools['EQ'][j][-2:] for j in ('GLM','DeepSeek','intersection')]
 for s in ('unique','tied'):
  r=vals[s]
  chart.append([r['allS']-r['allB'],r['allP']-r['allS']])
 assert [[int(x) for x in bar] for bar in rows]==chart
 return len(bars)*3+len(rows)*2

def verify_input_rules():
 import json
 data=root/'paired_advice'
 cases=json.loads((data/'rule_sensitivity.json').read_bytes())['questions']
 ids=json.loads((data/'advice_inputs.json').read_bytes())['questions']
 assert len(cases)==len(ids)==24
 rows=[v for q in cases for v in q['profiles']]
 assert len(rows)==48
 for q,ref in zip(cases,ids):
  assert len(q['profiles'])==len(ref['profiles'])==2
  for row,slot in zip(q['profiles'],ref['profiles']):
   x=row['request']
   assert x['compiled']==slot['request']['compiled']==x['neither']==x['no_count']==x['no_limit']
   assert row['count_removed']==row['limit_restored']==0
 assert sum(v['request']['compiled']!=v['request']['unrestricted'] for v in rows)==12
 extra=[v for v in rows if v['request']['compiled']!=v['request']['prior_only']]
 assert len(extra)==7
 assert all(v['request']['compiled']==v['request']['unrestricted'] and not v['projection']['joint_drive'] for v in extra)
 assert [sum(v['projection']['prior_only']['removed'][i] for v in extra) for i in range(3)]==[5,7,0]

def check_delivery():
 import json
 import assignment, cost_replay, two_people
 import recipient_margins
 studies=recipient_margins.audit()
 import duels
 direct=duels.verify()
 for r,wins,limit,confirmed,transition in zip(direct,(13,10),(13,12),(5,3),
                                             ((11,1,0,1,1),(6,5,0,4,1)),strict=True):
  assert r['all']['own_both']==wins and r['own_upper']['all']==limit
  assert r['beats_shared']['own_both']==confirmed
  assert tuple(r['old_tied_cells'][k] for k in duels.ITEMS)==transition
 votes=[v for r in duels.read(root/'duels.json') if r['votes']
        for p in r['votes'] for g in p for v in g]
 from collections import Counter
 comparisons=duels.read(root/'duels.json')
 other=Counter()
 for b,block in enumerate(duels.original()):
  for r,pair in zip(block,comparisons[24*b:24*b+24],strict=True):
   old, tied=duels.initial(r)
   if not pair['votes']:
    continue
   for s,judges in enumerate(pair['votes']):
    for j,sequence in enumerate(judges):
     mapped=duels.stable(sequence,s)
     if mapped=='order':
      assert sequence==['A','A']
     if old=='tie_gap' and (s,j) not in tied:
      l,h=r['slots']['compiled']
      assert r['scores'][(l,h)[s]][j][s]>r['scores'][(h,l)[s]][j][s]
      other[mapped]+=1
 assert other==Counter(own=47,order=2,unknown=1)
 assert len(votes)==360 and votes.count(None)==9 and votes.count('A')==193 and votes.count('B')==158
 for block,swap,share in zip(studies,(16,14),(5,3),strict=True):
  n=Counter(block['compiled'])
  assert sum(n.values())==24
  assert n['beats_shared']==share and 24-n['missing_pair']-n['no_swap_win']==swap
 assert 'from 16 to five and from 14 to three' in (root/'sections/04-choice.tex').read_text(encoding='utf8')
 replication = two_people.verify()
 claim=replication['primary']
 assert (claim['compiled'],claim['repeat'],claim['table'])==(6,2,[[0,6],[2,16]])
 assert claim['ci95']==[-1,9] and claim['p']==.2890625
 g=replication['grading']
 assert (g['agree'],g['paired_ratings'],g['opposite_ends'])==(254,401,7)
 assert replication['missing_grades']==[5,0]
 assert [replication['arms'][a]['tokens'] for a in ('repeat','full','compiled')]==[134363,150869,398570]
 evidence=assignment.check()
 ledger=json.loads((root/'paired_advice/costs.json').read_bytes())
 cost_replay.verify(ledger)
 costs=cost_replay.budgets(ledger)
 writers=cost_replay.budgets(ledger,'Writer')
 plans=cost_replay.budgets(ledger,'Plan')
 for key,n,tot,tokens in [('Full+Empty',72,96,151317),('E3',72,96,131485),
                           ('Mixed',156,351,632426),('Empty-matched',156,180,268521),
                           ('Compiled+Empty',66,252,442984)]:
  assert plans[key]['calls']==24 and writers[key]['calls']==n
  assert (costs[key]['calls'],costs[key]['total'])==(tot,tokens)
 assert round(100*(costs['Full+Empty']['total']/costs['E3']['total']-1),1)==15.1
 assert costs['Full+Empty']['unmetered']==1 and costs['E3']['unmetered']==0
 for arm,n,tok in [('full',2,2654),('prior',2.98,4158),('compiled',5.38,8909)]:
  obs=cost_replay.estimate(ledger,'paired',arm,'profile')
  assert round(obs['calls']/48,2)==n and round(obs['total']/48)==tok
 text=(root/'sections/04-choice.tex').read_text(encoding='utf8')
 sup=(root/'sections/08-components.tex').read_text(encoding='utf8')
 for g in assignment.GRADERS:
  t=evidence['advice'][g]['compiled']
  for ci in ('R-B','A-R'):
   lo,hi=t['ci'][ci]
   assert f'[{lo:g},{hi:g}]' in sup
 for k in ('Mixed','Empty-matched','Full+Empty','E3'):
  assert format(costs[k]['total'],',') in sup
 assert all(s in text for s in ('six wins, two losses and 16 ties', '[-1,9]', 'p=.289', '240 with selection'))
 assert all(s in sup for s in ('254 of 401', '134,363', '150,869', '398,570'))
 assert 'Of 50 judgments' in text and '47 still favor' in text
 assert 'intended draft in 17 cases' in text and 'other draft in six' in text
 assert '351 of 360' in sup and '13 and 10 questions' in sup
 assert '23 of 48' in sup and '15.1' in sup and '96 successful' in sup
 assert f"{costs['Mixed']['calls']} calls versus {costs['Empty-matched']['calls']}" in sup

def check_new_controls():
 import third, json
 from standing import action_table,diagnose
 scores=third.report(json.loads((root/'third.json').read_bytes()))
 assert [(r['n'],r['first'],r['ordinal'],r['upper'],r['additive'],r['both'],r['parsed']) for r in scores]==[
   (24,13,11,11,5,5,95),(24,10,8,10,3,3,96)]
 assert [r['by_original_test']['tie_gap'] for r in scores]==[6,3]
 user=(root/'sections/04-choice.tex').read_text(encoding='utf8')
 assert 'Eleven and eight' in user and 'nine of the 20 tie cases' in user
 assert '191 of 192 votes' in (root/'sections/08-components.tex').read_text(encoding='utf8')
 m=action_table.load()
 assert action_table.table(m)==(root/'figures/standing.tex').read_text(encoding='utf8')
 assert [m['methods'][k]['exact'] for k in action_table.ARMS]==[7,46,7,27,9,8]
 main=m['contrasts']['prior']
 assert (main['wins'],main['losses'],main['p_exact'],main['ci'])==(1,0,1,[0,1.5])
 assert m['specialist']==0 and m['plans']==200 and m['unavailable_gold']==4
 tr=diagnose.diagnose()
 assert [tr[k] for k in ('needed','kept','empty','empty_needed','asked','full_rank')]==[352,32,144,95,130,2]
 assert [tr['stage_'+str(i)+'_loss'] for i in [1,2,3]]==[27,189,104]
 assert [tr[k] for k in ('singleton_profiles','singleton_visible','singleton_needed')]==[122,30,260]
 assert tr['applicable_B']+tr['applicable_C']==212
 assert diagnose.read('audit')['writer_replay']['distinct_writers']==656
 from standing import role_bounds
 bound=role_bounds.report()
 assert bound['fixed_selection']==153
 assert [g['n'] for g in bound['groups'].values()]==[65,10,47]
 assert bound['all']['transmitted_upper']==[145,81,68]
 assert bound['all']['applicable']==352 and bound['raw_BC'][0]==212
 assert m['methods']['broad']['applicable_kept']==253
 prose=(root/'sections/09-standing.tex').read_text(encoding='utf8')
 for snippet in ('212 of 260','47 unresolved votes','145 of 352','253 with Drive plus Support'):
  assert snippet in prose


def check_fresh_letters():
 import sys,json
 directory=root.parents[3]/'implementation'/'experiments'/'benchpres_recovery_v1'
 prev_path=sys.path.copy()
 sys.path.insert(0,str(directory))
 try:
  import inspect_results
  assert Path(inspect_results.__file__).resolve()==directory/'inspect_results.py'
  data=json.loads((directory/'results.json').read_bytes())
  drafts,delivery=inspect_results.check(data)
  import factorial
  assert Path(factorial.__file__).resolve()==directory/'factorial.py'
  intervention=factorial.report()
  tested=intervention['direct']['rows']
  assert t[6]==[tested[k]['metrics'] for k in factorial.CELLS]
  assert all(c['graded']==468 for c in tested.values())
  assert [tested[k]['joint'] for k in factorial.CELLS]==[183,309,235,336]
  all_cells=intervention['all']['rows']
  assert all_cells['selected_delivery']['metrics']==t[2][2][:5]
  assert [all_cells[k]['joint'] for k in factorial.CELLS]==[478,604,530,631]
  pairs=intervention['direct']['paired']
  assert pairs['matrix']['A>pass']==pairs['matrix']['M>pass']==49
  assert (pairs['wins'],pairs['losses'])==(171,45)
  for key,n,won,lost in [('all',702,90,35),('O',351,37,20),('B',351,53,15)]:
   attr=intervention['direct']['retained_'+key]
   assert (attr['n'],attr['paired']['01'],attr['paired']['10'])==(n,won,lost)
  opening=(root/'sections/01-opening.tex').read_text(encoding='utf8')
  assert f"{intervention['direct']['retained_all']['margin']:.2f} percentage points" in opening
  assert inspect_results.display.table(drafts)==(root/'figures/draft-bars.tex').read_text(encoding='utf8')
 finally:
  sys.path[:]=prev_path
 settled=data['settlement']
 panel=settled['three_rounds']
 assert (panel['assigned'],panel['paired'])==(1170,1170)
 assert [r['paired'] for r in settled['rounds'].values()]==[390]*3
 assert drafts['writer_check']==dict(deletion_only=468,different=0,unverified=0)
 s1=(root/'supplement.tex').read_text(encoding='utf8')
 table=(root/'sections/02-pairs.tex').read_text(encoding='utf8')
 assert '390 in each of three rounds' in s1 and '1,170 paired trials' in table
 assert '156 in each of three rounds' in s1 and '478 and 604' in s1 and '530 and 631' in s1
 assert '1,106 matches' in s1 and '357, 374, 375' in s1
 assert all(len(row)==5 for row in t[2])
 import matched
 previous=matched.check(root)['all_letters']['all']
 assert previous['common']==[357,374,375]
 t[13]=[]
 bold[13]=[]
 for tag,arm in [('Selectivity',matched.S),('Des2Gen',matched.D),('QAMC',matched.Q)]:
  line,=[l for l in s1.splitlines() if l.removeprefix(r'\rowcolor{band}').startswith(tag+' &')]
  vals=re.findall(r'\d+\.\d+',line)
  truth=previous['scores'][arm]
  assert vals==[f'{truth[k]:.2f}' for k in ('AAR','MR','Gap','Completeness','Joint')]
  t[13].append(vals)
  bold[13].append([r'\textbf' in c for c in line.split('&')[1:]])
 assert max(map(int,data['first_valid_selector_attempt']))==13 and '13 attempts' in s1
 for j,name in enumerate(('SELECTIVITY','DES2GEN','QAMC')):
  row=panel['means'][name]
  assert t[2][j][:5]==[f'{row[k]:.2f}' for k in ('AAR','MR','Gap','Completeness','Joint')]
  assert panel['coverage']['methods'][name]['valid']==1170
 def counts(grid,metric='Joint',group='all'):
  return [grid[metric][group]['methods'][name]['draft'][0]
          for name in ('QAMC','Des2Gen','Selectivity')]
 assert counts(drafts)==[604,521,313] and counts(delivery)==[631,521,313]
 assert counts(drafts,'waive-bold')==[653,556,374]
 assert counts(drafts,'no-bold-profile')==[286,255,157]
 assert counts(drafts,group='compiled')==[309,299,183]
 assert counts(drafts,group='delegated')==[295,222,130]
 assert all(x in s1 for x in ('631, 521 and 313','604, 521 and 313','653, 556 and 374'))
 for metric in ('Joint','waive-bold'):
  pair=drafts[metric]['all']['QAMC_minus']['Des2Gen']
  lo,hi=pair['cluster95_pp']
  assert f'{lo:.2f} to {hi:.2f}' in s1 and f"{pair['pp'][0]:.2f}" in s1
 text=(root/'sections/04-interventions.tex').read_text(encoding='utf8')
 assert all(x in text for x in ('83 passes at draft time',r'604 vs.\ 521',r'110 at delivery (631 vs.\ 521)',
                               '73 of the 83','margin of 97','183 to 309','171 gains, 45 losses',
                               '702 applicable preference instances','610 after selection and 555',
                               '90 only after selection and 35 only','37 to 20','183 to 235','309 to 336'))
 assert '13 of 80 inputs' in text and '28 references to absent sources' in text
 assert '286 vs.\\ 255 draft passes' in s1 and '77 full-input controls' in s1
 for key in ('all','O'):
  attr=intervention['direct']['retained_'+key]
  lo,hi=attr['cluster95']
  assert f"{attr['margin']:.2f} " in text and f"CI {lo:.2f}--{hi:.2f}" in text
 for stage in ('draft','delivery'):
  diff=intervention['direct']['contrasts']['selection_'+stage]
  assert f"{diff['pp']:.2f} points" in text
 delta=panel['means']['QAMC']['Joint']-panel['means']['DES2GEN']['Joint']
 prose=(root/'sections/03-results.tex').read_text(encoding='utf8')
 assert f'{delta:.2f} percentage points' in prose
 low,high=delivery['Joint']['all']['QAMC_minus']['Des2Gen']['cluster95_pp']
 assert f'{low:.2f}--{high:.2f}' in prose
 assert [t[2][i][1] for i in (2,1)]==re.findall(r'[\d.]+(?=\\%)',prose.split('lower misuse (')[1].split(')')[0])
 assert all(x in prose for x in ('631 of 1,170','Des2Gen passes 521','34 on explicit','15 on implicit'))
 assert '468 paired BenchPreS trials' in opening and '702 applicable requirements' in opening
 assert '28 of the 47 writer inputs' in s1 and '16 and 15 gains' in s1
 assert all(x in text for x in ('14 requests both graders','In ten of these cases','In eight, either draft'))
 assert all(x in text for x in ('178 to 202','55 matches and loses 16','32 matches and loses 47',
                               '21 to 29','12 wins, four losses','99 wins, 67 losses'))
 assert all(x in s1 for x in ('295 & 376 & 87 & 63 & .060','55 & 392 & 12 & 4 & .077',
                              '350 & 368 & 99 & 67 & .016','628 and 508 passes'))
 from panels import report
 plans=report(root)
 for arm in ('Full','Prior Drive','Compiled'):
  row,=[l for l in s1.splitlines() if l.removeprefix(r'\rowcolor{band}').startswith(arm+' &')]
  values=[next(c for c in plans[plan] if c[0]==arm)[field]
          for field in (2,4) for plan in ('no_plan','planned')]
  assert list(map(int,re.findall(r'\d+',row)))==values
  assert row.count(r'\textbf')==(4 if arm=='Prior Drive' else 0)

def check_withdrawal():
 from verify_current import projection_summary
 expected, controls=projection_summary()
 section=(root/'sections/07-appendices.tex').read_text(encoding='utf8')
 panel=section.split(r'\label{app:source}')[1].split(r'\label{tab:withdraw}')[0]
 t[14]=[];bold[14]=[]
 for label in ('None','Records','Both'):
  line,=[l for l in panel.splitlines() if l.startswith(label+' &')]
  t[14].append(re.findall(r'\d+(?:\.\d+)?',line))
  bold[14].append([r'\best' in c for c in line.split('&')[1:]])
 assert t[14]==expected and '25 records and 32 references' in panel
 s1=(root/'supplement.tex').read_text(encoding='utf8')
 q,r,c=controls['Qwen']['whole_P_R_C']
 g,u,v=controls['GLM']['whole_P_R_C']
 assert f'Qwen awards {c} exact matches in both conditions' in s1 and r==c
 assert f'GLM awards {u} for records alone and {v} with uses' in s1
 assert f'{q} and {g} matches, respectively' in s1 and '.50 for Qwen and 1.00 for GLM' in s1

def verify():
 check_fresh_letters()
 check_withdrawal()
 opening=(root/'sections/01-opening.tex').read_text(encoding='utf8').split(r'\end{abstract}')[0]
 assert [round(D(t[1][i][7])*6) for i in (4,1)]==[403,354]
 assert '403 of 600 requests, compared with 354 for Des2Gen' in opening
 assert (t[2][2][4]+r'\% versus '+t[2][1][4]+r'\% for Des2Gen') in opening
 assert 'highest mean pass rate' in opening and D(t[3][2][-1])>max(D(r[-1]) for r in t[3][:2])
 check_delivery()
 verify_input_rules()
 import paired_panel
 paired_panel.verify()
 import paired_choices
 _,_,reunion=paired_choices.check()
 assert reunion==(root/'figures/chengdu.tex').read_text(encoding='utf8')
 import choice_witness
 choice_witness.check(choice_witness.report(exhaustive=True))
 import budget_panel
 budget=budget_panel.check()
 assert budget_panel.table(budget)==(root/'figures/expansion.tex').read_text(encoding='utf8')
 assert budget['coverage']['missing']==[1,0]
 for j,d,e,lo,hi in [('GLM',1.5,3.,-.5,7.5),('DeepSeek',4.5,3.5,-.5,8.5)]:
  section=budget['compiled'][j]
  assert section['repeat_minus_base']['P']==d
  assert section['mix_minus_repeat']['P']==e
  assert list(section['mix_minus_repeat']['intervals']['P'])==[lo,hi]
  assert budget['full'][j]['mix_minus_repeat']['P']==1
 assert round(budget['compiled']['mean']['mix_minus_repeat']['P'],2)==2.48
 assert check_choice()==34
 check_new_controls()
 check_mechanisms()
 check_studies()
 check_questions()
 data=list(csv.DictReader((root/'table_values.csv').open(encoding='utf-8-sig')))
 for r in data:
  i,j,k=[int(r[f]) for f in ('table','row','metric_index')]
  assert t[i][j-1][k-1]==r['value'],(r,t[i][j-1][k-1])
 assert sum(len(row) for rows in t.values() for row in rows)==len(data)
 assert [r[-1] for r in t[1] if len(r)==9 and not r[0].startswith('+')]==[r[0] for r in t[7]]
 for j in range(10):
  main=t[1][j+j//5]
  assert len(main)==9
 for i in range(2):
  for k in range(2):
   for l,m in enumerate((1,4)):
    assert t[1][6*i+m][3*k+2]==t[8][4*i+2*k+l][0]
 assert [r[:3] for r in t[5]]==[r[:3] for r in t[10][:3]]
 for j in range(3):
  assert t[5][j][3:]==[t[10][3+j][1],t[10][6+j][1]]
 # The original first-batch intervention is retained in standalone table D4.
 assert [r[-1] for r in t[11][:4]]==['48.80','59.74','54.29','62.91']
 from evidence import refreshed
 old=refreshed()
 for j,group in enumerate(old.pop(4)):
  main=t[1][j+j//5]
  assert [main[k] for k in (1,2,4,5)]==group
 for table,rows in old.items():
  assert len(rows)==len(t[table])
  for idx,row in enumerate(rows):
   if row is not None:
    current=t[table][idx]
    if table==1:current=[current[k] for k in (0,1,3,4,6,7,8)]
    assert row==current,(table,idx+1,row,current)
 assert [r[0] for r in t[1][5::6]]==['+11.0','+10.4']
 assert t[1][5][6:8]==['+11.2','+8.2'] and t[1][11][6:8]==['+9.2','+6.6']
 report=' '.join(p.read_text(encoding='utf8') for p in (root/'sections').glob('*.tex'))
 import uses47
 controls47=uses47.verify()
 for judge in ('Qwen','GLM'):
  result=controls47[judge]
  published='$'+r'\to'.join(str(n) for n in result['whole_P_R_C'])+'$'
  assert published in report and f"{result['n']} profiles" in report
 import json
 assert sum(not x[1] for x in json.loads((root/'uses47.json').read_bytes()))==21
 assert controls47['Qwen']['step_wins_ties_losses']==[[0,40,7],[0,47,0]]
 assert controls47['GLM']['step_wins_ties_losses']==[[0,36,10],[0,45,1]]
 assert sum(sum(s['step_wins_ties_losses'][1][::2]) for s in controls47.values())==1
 assert '46 profiles, one invalid grade' in report
 assert '99 wins, 67 losses' in report and '14 improvements' in report and 'Ten drafts also serve' in report
 assert '10 of 15 points and 12 of 18' in report and '7.44,12.81' in report
 assert '132 new texts receive 528 grades' in report and '11 have one draft' in report
 assert '32 references' in report and '21.3,48.9' in report and '19.1,44.7' in report
 app=(root/'sections/07-appendices.tex').read_text(encoding='utf8')
 assert app.count(' & GLM-5.3-Flash & ')==2
 assert all('GLM-5.2' not in x.read_text(encoding='utf8') for x in (root/'sections').glob('*.tex'))

 for j in range(5):
  assert t[9][j] == t[1][j][6:8] + t[7][j], ('Qwen/Qwen', j)
  assert t[9][10+j] == t[1][6+j][6:8] + t[7][5+j], ('GPT-4.1/Qwen', j)
 for block in [0,6]:
  first=t[1][block:block+6]
  for k in range(9):
   baseline=(max if k%3!=2 else min)(D(row[k]) for row in first[:4])
   assert D(first[4][k])-baseline==D(first[5][k]),(k,first)
 for start,stop in [(0,3),(3,6),(6,9),(9,11),(11,13)]:
  for k in range(8):
   values = [D(row[k]) for row in t[10][start:stop]]
   leader = (max if k < 2 else min)(values)
   assert [row[k] for row in bold[10][start:stop]] == [v == leader for v in values]
 for i,block,up in [(1,6,[1,1,0]*3),(2,3,[1,0,1,1,1]),(13,3,[1,0,1,1,1]),(14,3,[1,1,0]*2),(3,3,[1]*4),(4,6,[1]*6),(5,3,[1,1,0,1,1]),(6,2,[1,0,1,1,1]),(7,5,[0]*6),(8,2,[0]*6),(9,5,[1,1]+[0]*6),(11,2,[1,0,1,1,1])]:
  for start in range(0,len(t[i]),block):
   size=block-1 if i==1 else block
   for k,a in enumerate(up):
    values=[D(r[k]) for r in t[i][start:start+size]]
    best=(max if a else min)(values)
    for j,v in enumerate(values):
     assert (v==best)==bold[i][start+j][k],(i,start,j,k,v,best)
 from decimal import ROUND_HALF_UP
 summary=(root/'protocol.md').read_text(encoding='utf8').split('### GPT-4.1 writer panels')[1]
 glms={}
 for line in summary.splitlines():
  if line.startswith('| GLM-5.3-Flash |'):
   _,name,*fields=[x.strip() for x in line.strip('|').split('|')]
   glms[name]=[str(D(v).quantize(D('0.1'),rounding=ROUND_HALF_UP)) for v in fields[:2]]+fields[2:]
 assert [glms[n] for n in ('RP-Reasoner','Des2Gen','MemAdapter','MemGate','QAMC')]==t[9][-5:]
 print(f'{len(data)} entries, 1,170 fresh letter assignments per method and 12 plotted draft contrasts, plus 30 expansion entries and six matched contrasts across 7 paper tables and archived analyses, standing instructions rebuilt from 200 dialogues, plus 48 paired, price and benefit values, 35 example scores and margins, and 48 rule comparisons verified. Both 24-question blocks, 360 original and 192 additional ordered judgments, recipient comparisons, repeated entries, leaders, coverage, withdrawal, fixed pairs, input identities, disagreement, price and access checks passed.')
if __name__=='__main__':verify()

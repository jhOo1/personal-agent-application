import sys,json
from pathlib import Path
d=Path.cwd()/'reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1'
sys.path.insert(0,str(d))
from c_loss_trace import measure,generate,sha
wires={}; terminal={}
def capture(t,s,request):
 def obs(tag,w):
  if tag in ('Writer','Actor'):wires[sha(w)]=w
  return request(tag,w)
 return generate(t,s,obs)
measure(generator=capture,terminal=terminal)
print(json.dumps({u:wires[h] for u,(t,h) in terminal.items() if u.startswith('rpeval/')},ensure_ascii=False))

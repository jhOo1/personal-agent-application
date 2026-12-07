"""Count distinct successful specialist texts on recoverable whole-answer cases."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from runpy import run_path
from qamc.common import sha, parse_object

here=Path(__file__).resolve().parent
with redirect_stdout(io.StringIO()):
    replay=run_path(str(here/"specialist_headroom.py"))
wide=replay["wide"]
methods=replay["specialists"]
requests=replay["requests"]
answers={(u,m):text for u,m,text in replay["read"](wide/"ANSWERS.json") if (u,m) in requests}
for u in replay["archive"]["wires"]:
    perfect=[]
    for m in ["qamc",*sorted(methods)]:
        if (u,m) in requests:
            rec=replay["found"][sha(requests[u,m])]
            if rec["status"]=="OK" and parse_object(rec["answer"]).get("full_match") is True:
                perfect.append(m)
    if perfect and "qamc" not in perfect:
        print(json.dumps(dict(specialists=perfect,distinct=len({answers[u,m] for m in perfect}))))

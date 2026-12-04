"""Inspect only the eight identified development histories. Raw answers stay private."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from shared_scope_full_panel import assigned_rows, joint_bounds
from shared_scope_replay import withdraw
from replay import ROOT, read

HERE = Path(__file__).resolve().parent


def main():
    rows = assigned_rows()
    affected = {b["uid"] for a in rows if a["stratum"] == "all_A" and joint_bounds([a],"protected") == (1,1)
                for b in rows if b["stratum"] == "B_only" and b["family"] == a["family"] and b["inputs"] != a["inputs"]
                and joint_bounds([b],"protected") == (0,0)}
    assert len(affected)==8
    launcher = HERE.parent/"b2_fixed_answer_siblings_v1/run.sh"
    command = launcher.read_text().replace('script="$1/compare.py"', 'script="$1/../b2_diet_query_specialist_replay_v1/shared_scope_empty_receipts.py"')
    empty = json.loads(subprocess.run(["bash","-c",command,str(launcher)],check=True,stdout=subprocess.PIPE,text=True).stdout)
    with redirect_stdout(StringIO()):
        spec = run_path(str(HERE.parent/"specialist_author_bridge_v1/specialist_answers.py"))["answers"]
    rp = run_path(str(HERE.parent/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](affected)
    cards=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    for u in sorted(affected):
        c=cards[u]
        cut=withdraw(c["task"]["query"],[s["text"] for s in c["sources"]], True)
        assert not c["task"]["facts"] and not c["task"]["current_context"]
        ans=empty[u][1] if cut else spec[u]
        print(json.dumps(dict(uid=u,query=c["task"]["query"],empty=empty[u][1],protected=ans,rp=rp[u]["answer"]),ensure_ascii=False))


if __name__=="__main__":
    main()

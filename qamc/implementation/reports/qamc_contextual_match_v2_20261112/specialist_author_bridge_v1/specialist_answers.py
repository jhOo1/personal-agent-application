"""Recover first-draw fixed specialist answers, including both completion batches."""
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
import json
from runpy import run_path

base=Path(__file__).resolve().parent.parent
answers={}
for bypass,name in [(False,"cold_specialist_completion_v1"),(True,"cold_specialist_bypass_v1")]:
    with redirect_stdout(StringIO()):
        r=run_path(str(base/"b2_diet_query_specialist_replay_v1/verify_cold.py"),init_globals={"BYPASS_ONLY":bypass})
    assert not answers.keys() & (r["deliveries"].keys() | r["missing_wires"].keys())
    answers.update({u:a for u,(_,a) in r["deliveries"].items()})
    run=r["ROOT"]/name
    read=r["read"]
    service=read(run/"private/FROZEN.json")["service"]
    saved={u:row for u,arm,row in read(run/"private/Writer_ARCHIVE.json")}
    for u,wire in r["missing_wires"].items():
        if u in saved:
            path=base.parents[1]/saved[u]["archive"]
            rec=path.parent/"visible"/saved[u]["archive_unit"]/"record.json"
        else:
            hits=[p for p in (run/"Writer/visible").glob("*/record.json") if read(p)["unit"]["root_id"]==u]
            rec,=hits
        meta=read(rec)
        assert meta["status"]=="OK" and meta["reference_config_sha256"]==service
        assert read(rec.with_name("request.json"))==wire and r["sha"](wire)==meta["request_sha256"]
        answers[u]=read(rec.with_name("response.json"))["answer"]
assert len(answers)==151
print(json.dumps(answers))

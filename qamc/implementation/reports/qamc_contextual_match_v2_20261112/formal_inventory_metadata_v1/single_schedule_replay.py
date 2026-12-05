"""Replay both frozen schedules from the same first-draw single-preference receipts."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json

from single_writer_exposure import read, sha
from serve_correspondence import generate as original
from serve_scheduled import generate as scheduled


def analyze(tasks, run, *, record_paths=None):
    assert len(tasks) == 16 and all("/reserve_dev_v1/" in u for u in tasks)
    pin = read(run / "private/FROZEN.json")
    assert sha(tasks) == pin["inputs"]
    records = defaultdict(list)
    for path in sorted(run.glob("Wave*/visible/*/record.json")):
        row = read(path)
        assert row["reference_config_sha256"] == pin["service"]
        records[row["request_sha256"]].append((path,row))
    original_results = read(run / "private/ANSWERS.json")

    def collect(generator):
        traces = {}
        for uid, card in tasks.items():
            trace = []
            def request(stage, wire):
                fingerprint = sha(wire)
                options = records[fingerprint]
                own = [x for x in options if x[1]["unit"]["root_id"] == uid]
                if len(own or options) != 1:
                    raise ValueError("Ambiguous or missing archived request")
                path, record = (own or options)[0]
                assert record["unit"]["method"] == stage and record["status"] == "OK"
                trace.append((stage, fingerprint, path, record["usage"]["total_tokens"]))
                return dict(status="OK", answer=read(path.with_name("response.json"))["answer"])
            task = dict(query=card["query"], current_context=card["current_context"], facts=card["fixed_facts"])
            sources = [{k:m[k] for k in ("memory_id","text")} for m in card["memories"]]
            output = generator(task,sources,request)
            assert (output["status"],output["answer"]) == ("OK",original_results[uid]["answer"])
            traces[uid] = trace
        return traces

    old,new = collect(original),collect(scheduled)
    if record_paths is not None:
        for name, traces in (("frozen", old), ("scheduled", new)):
            for uid, trace in traces.items():
                record_paths[uid, name] = [row[2] for row in trace]
    skipped = Counter()
    for uid in tasks:
        assert old[uid][-1] == new[uid][-1]
        assert not (Counter(new[uid]) - Counter(old[uid]))
        skipped.update(k[0] for k in (Counter(old[uid])-Counter(new[uid])).elements())
    def usage(traces):
        requests = [r for trace in traces.values() for r in trace]
        physical = {r[2]:r[3] for r in requests}
        return dict(cold_calls=len(requests),distinct_receipts=len(physical),reported_tokens=sum(physical.values()))
    return dict(tasks=len(tasks),identical_terminal_requests=len(tasks),original=usage(old),
                scheduled=usage(new),omitted_logical=dict(skipped))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("tasks",type=Path)
    p.add_argument("run",type=Path)
    a=p.parse_args()
    print(json.dumps(analyze(read(a.tasks),a.run),indent=2))

"""Trace final-policy endpoints before and after bypassing valid reader denials."""
from collections import Counter
from contextlib import contextmanager, redirect_stdout
from io import StringIO
import inspect
import json
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
RESEARCH = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(BASE / "integrated_candidate_v1"))


@contextmanager
def bypass():
    import serve_shared_scope
    import readers
    original = serve_shared_scope.generate_specialist
    # Preserve the actual rank parsing and every consumer of the unmodified ranks.
    predicate = 'if any(order.startswith("C") for order in core.rankings(public, ipe).values()):'
    source = inspect.getsource(original)
    assert source.count(predicate) == 1
    namespace = dict(original.__globals__)
    exec(compile(source.replace(predicate, "if ipe is not None:"), "<valid-admission-ablation>", "exec"), namespace)
    decision = readers.reader_decision

    def allow_valid(*args):
        action, status = decision(*args)
        return ("KEEP", status) if action == "CLOSE" else (action, status)

    with patch.object(serve_shared_scope, "generate_specialist", namespace[original.__name__]), patch.object(readers, "reader_decision", allow_valid):
        yield


def prepare():
    with redirect_stdout(StringIO()):
        verified = run_path(str(BASE / "integrated_candidate_v1/verify.py"))
    from entry_render import generate
    from qamc.common import sha
    from qamc.transport_helpers import atomic_json
    cards = {u:c for u,c in verified["cards"].items() if c["domain"] == "RPEval"}
    assert len(cards) == 151
    private = verified["root"] / HERE.name / "private"
    private.mkdir(exist_ok=True, parents=True, mode=0o700)

    class Stop(Exception):
        pass

    records = {}
    with bypass():
        for uid, c in cards.items():
            oldstage, oldhash = verified["terminal"][uid]
            oldwire = verified["terminal_wires"][oldhash]
            upstream = {h:r for _,h,r in verified["traces"][sha([c["task"],c["sources"]])] if r}
            def dispatch(stage, wire):
                digest = sha(wire)
                if stage in ("Writer","Actor") or digest not in upstream:
                    records[uid] = dict(stage=stage, wire=wire, production=oldwire,
                                        production_stage=oldstage, trace=upstream)
                    raise Stop
                return upstream[digest]
            try:
                generate(c["task"],c["sources"],dispatch)
            except Stop:
                pass
    assert records.keys() == cards.keys()
    trace = private/"TRACE.json"
    if trace.exists():
        assert json.loads(trace.read_bytes()) == records
    else:
        atomic_json(trace, records)
    counts = Counter("unchanged" if r["wire"]==r["production"] else r["stage"] for r in records.values())
    print(json.dumps(counts))


if __name__=="__main__":
    prepare()

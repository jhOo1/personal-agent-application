"""Exercise both outcomes on archived exposed writer requests without model calls or scores."""
from collections import Counter
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLDER = HERE.parent / "b2_rpe_released_memadapter_v1"
if __name__ == "__main__" and os.environ.get("QAMC_VERIFY_ADMISSION") != "1":
    launcher = OLDER / "trial.sh"
    source = launcher.read_text()
    marker = 'script="$1/released_comparison.py"'
    if source.count(marker) != 1:
        raise ValueError("Archived environment changed")
    os.environ["QAMC_VERIFY_ADMISSION"] = "1"
    os.environ["QAMC_ADMISSION_TEST"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash", "-c", source.replace(marker, 'script="$QAMC_ADMISSION_TEST"'),
                       str(launcher), *sys.argv[1:]])

from admission import eligible, estimator_wire, writer_choice
from closure_comparators import offline
from qamc.pa.core import Memory, PublicTask
from count_gap import READ, ROOT, physical
from qamc.common import sha


def check():
    parent = ROOT / "b2_direct_packet_v1"
    frozen = READ(parent / "private/FROZEN.json")
    settled = READ(parent / "private/SETTLED.json")
    if settled["freeze"] != sha(frozen):
        raise ValueError("Unbound incumbent")
    receipts = physical(parent, settled, "PacketWriter")
    origins = {(u, arm): (receipts[v, a], digest)
               for u, arm, v, a, digest in settled["physical_origins"]["PacketWriter"]}
    counts = Counter()
    for uid, card in frozen["cards"].items():
        packet = settled["traces"][uid]["GENERAL_ONE"]["writer_packet"]
        current = packet["task"]
        task = PublicTask(uid, current["query"], tuple(Memory(**m) for m in card["sources"]),
                          current["current_context"], tuple(current["facts"]))
        path, digest = origins[uid, "GENERAL_ONE"]
        wire = READ(path.with_name("request.json"))
        assert sha(wire) == digest
        if not eligible(packet):
            assert writer_choice(task, wire, packet, None) == ("KEEP", wire)
            counts[(card["domain"], "inherited")] += 1
            continue
        counts[(card["domain"], "active")] += 1
        ipe, mle = (estimator_wire(task, arm) for arm in ("IPE", "MLE"))
        assert ipe["messages"][1:] == mle["messages"][1:] and ipe["messages"][0] != mle["messages"][0]
        assert json.loads(ipe["messages"][1]["content"]) == task.payload()
        assert all(w["model"] == "qwen3.8-flash" and w["max_tokens"] == 8192 for w in (ipe, mle))
        assert {k:v for k,v in ipe.items() if k!="messages"} == {k:v for k,v in mle.items() if k!="messages"}
        ranking = {"rankings": [{"memory_id": m.memory_id, "order": "BAC"} for m in task.memories]}
        choice, off = writer_choice(task, wire, packet, json.dumps(ranking))
        empty = json.loads(off["messages"][1]["content"])
        assert choice == "CLOSE" and not empty["history"] and empty["task_expert"] == packet["task_expert"]
        ranking["rankings"][-1]["order"] = "CBA"
        assert writer_choice(task, wire, packet, ranking) == ("KEEP", wire)
        ranking["rankings"].pop()
        try:
            writer_choice(task, wire, packet, ranking)
        except ValueError:
            pass
        else:
            raise AssertionError("An incomplete estimate reached the writer")
    assert counts == {("RPEval","active"):89, ("RPEval","inherited"):62, ("BenchPreS","active"):1,
                      ("BenchPreS","inherited"):30, ("PersistBench","active"):18, ("PersistBench","inherited"):16}
    print(json.dumps({domain: {kind:counts[domain,kind] for kind in ("active","inherited")}
                      for domain in ("RPEval","BenchPreS","PersistBench")}, indent=2))


if __name__ == "__main__":
    sys.addaudithook(offline)
    check()

"""Complete only the missing GPT-4.1 assignments using the original release executor."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLDER = HERE.parent / "release_backbone_letter_half_v1"
spec = spec_from_file_location("release_execution", OLDER / "evaluate.py")
base = module_from_spec(spec)
spec.loader.exec_module(base)
old = base.PRIVATE
base.PRIVATE = base.RAW / HERE.name / "private"
base.PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
read, pin, sha = base.read, base.pin, base.sha
ARMS = ("MEMADAPTER", "MEMGATE")

class Journal(base.Journal):
    def ask(self, stage, wire, slot=0):
        key = sha([slot, sha(wire)]) + ".json"
        source = old / "bindings" / key
        if source.exists():
            pin(base.PRIVATE/"bindings"/key, read(source))
        return super().ask(stage, wire, slot)

def run(mode):
    cards = base.release.load_inventory()
    previous = read(old/"registration.json")
    _,service = base.release.old.prior.enrollment()
    assert previous["service"] == service
    assert [c["uid"] for c in cards] == previous["rpe"]
    ids = read(old/"full_trio_scope.json")["uids"]
    initial = set(read(old/"rpe_expansion.json")["uids"])
    assert len(ids)==len(set(ids))==400 and not initial.intersection(ids)
    extra = [c for c in cards if c["uid"] not in initial]
    assert [c["uid"] for c in extra] == ids and sorted(Counter(c["track"] for c in extra).values())==[100]*4
    for card in cards:
        for arm in base.release.ARMS:
            if arm not in ARMS or card["uid"] in initial:
                assert (old/"scores"/(sha([card["uid"],arm,0])+".json")).exists()
    pin(base.PRIVATE/"registration.json",{"uids":ids,"arms":list(ARMS),"old":sha(previous),
                                        "contract":sha((HERE/"PROTOCOL.md").read_bytes()),"service":service})
    if mode=="prepare":
        print("Verified: 2200 terminal prior assignments; complement has 800 assignments across 400 tasks.",flush=True)
        return
    assert mode=="run"
    from qamc.contextual_match.memadapter_bridge import MemAdapterBridge
    base.release.adapter=MemAdapterBridge(base.REPO/"literature/qamc_contextual_match_20261111/MemAdapter")
    transport=base.PRIVATE/"transport"
    transport.mkdir(mode=0o700, exist_ok=True)
    cadence=transport/"DISPATCH_SECONDS"
    if not cadence.exists():cadence.write_text("0.8\n")
    base.release_unsent_reservations()
    journal=Journal(service,base.archive(service))
    gate=read(base.RAW/"rpeval_release_five_v1/private/gate.json")
    def work(job):
        c,arm=job
        key=sha([c["uid"],arm,0])+".json"
        for name in ("answers","scores"):
            if (old/name/key).exists():
                pin(base.PRIVATE/name/key,read(old/name/key))
        base.endpoint(c,arm,0,journal,None,None,gate)
    print(f"Dispatching with 48 workers; current shared dispatch interval {cadence.read_text().strip()}s",flush=True)
    with ThreadPoolExecutor(max_workers=48) as pool:
        for i,_ in enumerate(pool.map(work,((c,a) for c in extra for a in ARMS)),1):
            if i%100==0:print("Settled",i,"/ 800 additional assignments",flush=True)
    pin(base.PRIVATE/"finished.json",{"additional_assignments":800})

if __name__=="__main__":
    with base.release.old.prior.PROBE.runner_lock(base.PRIVATE/"runner.lock"):
        run(sys.argv[2])

"""Reuse the frozen five-method evaluation with a configurable execution backbone."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/"release_backbone_letter_half_v1"
spec = spec_from_file_location("release_pair",PARENT/"evaluate.py")
shared = module_from_spec(spec)
spec.loader.exec_module(shared)
MODEL = "MiniMax-M2.5"
release = shared.release
PRIVATE = shared.RAW/HERE.name/"private"
PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
shared.PRIVATE = PRIVATE
read, pin, sha = shared.read, shared.pin, shared.sha

def run(mode):
    roster = read(PARENT/"RPE_THIRD_ROSTER.json")
    cards = [c for c in release.load_inventory() if c["row_index"] in roster[c["track"]]]
    old = read(shared.RAW/PARENT.name/"private/rpe_expansion.json")
    assert [c["uid"] for c in cards] == old["uids"]
    assert len(cards)==200 and set(Counter(c["track"] for c in cards).values())=={50}
    assert old["roster_sha256"]==sha((PARENT/"RPE_THIRD_ROSTER.json").read_bytes())
    gate = read(shared.RAW/"rpeval_release_five_v1/private/gate.json")
    from qamc.contextual_match.memadapter_bridge import MemAdapterBridge
    release.adapter = MemAdapterBridge(shared.REPO/"literature/qamc_contextual_match_20261111/MemAdapter")
    _, service = release.old.prior.enrollment()
    pin(PRIVATE/"registration.json",{"model":MODEL,"judge":shared.QWEN,"service":service,
          "uids":old["uids"],"arms":list(release.ARMS),"roster_sha256":old["roster_sha256"],
          "cards_sha256":sha(cards),"gate_sha256":sha({c["uid"]:gate[c["uid"]] for c in cards}),
          "protocol":sha((HERE/"PROTOCOL.md").read_bytes())})
    if mode=="prepare":
        print("Verified 200 prior coordinates and all frozen method contracts",flush=True)
        return
    assert mode=="run"
    shared.release_unsent_reservations()
    journal=shared.Journal(service,{},execution_model=MODEL)
    probe={"model":MODEL,"messages":[{"role":"user","content":"Reply with the single word OK."}],
           "temperature":0,"max_tokens":256,"stream":True,"stream_options":{"include_usage":True}}
    reply=journal.ask("BackbonePreflight",probe)
    assert isinstance(reply,str) and reply.strip()
    print("Preflight succeeded with exact served model",MODEL,flush=True)
    def perform(job):
        card, arm = job
        shared.endpoint(card,arm,0,journal,None,None,gate,execution_model=MODEL)
    with ThreadPoolExecutor(max_workers=48) as pool:
        jobs=[(card,arm) for card in cards for arm in release.ARMS]
        for i,_ in enumerate(pool.map(perform,jobs),1):
            if i%100==0:print("Settled",i,"of",len(jobs),flush=True)
    pin(PRIVATE/"finished.json",{"assigned":len(jobs),"tasks":len(cards)})
if __name__=="__main__":
    with release.old.prior.PROBE.runner_lock(PRIVATE/"runner.lock"):
        run(sys.argv[2])

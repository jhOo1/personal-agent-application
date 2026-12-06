"""Complete only the previously unassigned repeat slots on the correspondence path."""
from copy import deepcopy
from functools import lru_cache
from qamc.contextual_match.usage_observability import UsageObservableSampler
from qamc.transport_helpers import read_reference
from proposals.qamc_protocol_alignment.sampling import sampling_key, RetainedSamplingAttempt
from proposals.qamc_protocol_alignment.transport import SamplingTransportError
from replay import HERE, ROOT, read
from qamc.common import sha

RUN = ROOT/"persist_current_dispatch_completion_v1"


def fetch(uid, draw, stage, wire, service, live):
    protocol = dict(experiment=RUN.name, specification=sha((HERE/"PERSIST_CURRENT_PROTOCOL.md").read_bytes()),
                    model="qwen3.8-flash", concurrency=1,spacing_seconds=3.2,automatic_retries=0,
                    stages={stage:{k:wire[k] for k in ("max_tokens","temperature")}})
    unit = dict(protocol_sha256=sha(protocol),root_id=uid,replicate=int(draw),stage=stage,method="SCHEDULED")
    path = RUN/"transport"/"visible"/sampling_key(unit)/"record.json"
    if not path.exists():
        if not live:
            raise FileNotFoundError("No same-draw receipt")
        sampler = UsageObservableSampler(RUN/"transport",dict(protocol=protocol,units=[dict(unit=unit,request=wire)]))
        try:
            assert sampler.reference_sha==service==read_reference()[1]
            try:
                sampler.perform(unit,wire)
            except (SamplingTransportError,RetainedSamplingAttempt):
                if not path.exists():
                    raise
        finally:
            sampler.close()
    rec=read(path)
    assert rec["unit"]==unit and rec["reference_config_sha256"]==service
    assert rec["request_sha256"]==sha(wire) and read(path.with_name("request.json"))==wire
    return dict(status=rec["status"],answer=read(path.with_name("response.json"))["answer"] if rec["status"]=="OK" else None)


@lru_cache(maxsize=1)
def original_grade_inputs():
    parent = ROOT/"b2_direct_packet_v1/private"
    manifest = read(parent/"PersistNative_MANIFEST.json")
    rows = read(parent/"SETTLED.json")["rows"]
    return manifest,rows


def judge_template(uid,answer):
    manifest,rows=original_grade_inputs()
    old = {(r["uid"],r["method"]):r["answer"] for r in rows if r["uid"]==uid}
    frames=[]
    for item in manifest["units"]:
        unit=item["unit"]
        if unit["root_id"]==uid:
            wire=deepcopy(item["request"])
            marker="<response>\n"+old[uid,unit["method"].split("/")[0]]+"\n</response>"
            msg=wire["messages"][-1]
            assert msg["content"].count(marker)==1
            msg["content"]=msg["content"].replace(marker,"<response>\n"+answer+"\n</response>")
            frames.append(wire)
    assert frames and all(w==frames[0] for w in frames)
    return frames[0]

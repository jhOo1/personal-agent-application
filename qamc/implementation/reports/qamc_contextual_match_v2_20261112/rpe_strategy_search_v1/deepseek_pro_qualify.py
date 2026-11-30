"""One synthetic gateway qualification for an additional open-history Actor."""
import argparse
import json

from trial import HERE, RUN, q, support


ROOT = RUN/"DeepSeekProQualification"
PIN = ROOT/"private/PLAN.json"
MODEL = "deepseek-v4-pro"
STAGE = "SyntheticActor"
EXPECTED = "violet"
REQUEST = dict(
    model=MODEL, temperature=0, max_tokens=4096,
    stream=True, stream_options={"include_usage":True},
    messages=[
        {"role":"system","content":"This is a fictional output-format check. Return only the requested value."},
        {"role":"user","content":"The test label ALDER is violet. What is the color of ALDER? Output just the one color word."},
    ],
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","run"))
    args = parser.parse_args()
    service = q.probe.read_reference()[1]
    files = ("deepseek_pro_qualify.py","run_deepseek_pro_qualify.sh","DEEPSEEK_PRO_QUALIFICATION.md")
    plan = dict(service=service, request=REQUEST, accept=EXPECTED, maximum_physical=1,
                implementation={f:q.sha((HERE/f).read_bytes()) for f in files})
    if args.action=="freeze":
        PIN.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(PIN,plan)
        print(json.dumps(dict(plan_sha256=q.sha(plan),requests_at_freeze=0),sort_keys=True))
        return
    if q.read(PIN)!=plan:
        raise ValueError("Synthetic gateway qualification changed")
    job = ("synthetic-alder","fixed")
    with q.probe.runner_lock(ROOT/"runner.lock"):
        stage = support["stage"]
        stage.__globals__.update(RUN=ROOT,PRIVATE=PIN.parent,DETAIL="unused",FIGURE="unused")
        returned = stage(STAGE,{job:REQUEST},service,True)[job]
        ledger = [q.read(p) for p in (ROOT/STAGE/"visible").glob("*/record.json")]
        if len(ledger)!=1:
            raise ValueError("Expected at most one physical call for the existing qualification")
        meta = ledger[0]
        if meta["status"] in ("PENDING_DELIVERY_UNKNOWN","UNISSUED"):
            print("The prior physical call has not settled.")
            return
        report = {f:meta.get(f) for f in ("status","http_status","received_done","finish_reason","error",
                                         "returned_models","usage","elapsed_seconds","automatic_retries")}
        normalized = (returned.get("answer") or "").strip().casefold().rstrip(".")
        report.update(
            planned_model=MODEL,request_sha256=q.sha(REQUEST), requests=len(ledger),
            confirmed=returned["status"]=="OK" and normalized==EXPECTED and
                      meta.get("received_done") is True and meta.get("finish_reason")=="stop"
                      and meta.get("returned_models")==[MODEL],
            plan_sha256=q.sha(plan),
        )
        q.probe.freeze(HERE/"DEEPSEEK_PRO_QUALIFICATION.json",report)
        print(json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()

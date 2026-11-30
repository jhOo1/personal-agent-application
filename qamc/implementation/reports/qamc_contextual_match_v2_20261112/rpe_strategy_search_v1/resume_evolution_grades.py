"""Recover only the first two pending grade stages after the two terminal Actor stream errors."""
import argparse
from hashlib import sha256
import json
import sqlite3
import time

from actor_usage import EVOLUTION, load_stage

GRADE_STAGES = ("DetailedJudge", "Figure14Judge")
STOP = "cross_stage_transport_failure"


def disposition():
    assigned = load_stage(EVOLUTION,"StrategyActor")
    if len(assigned)!=90 or any(r is None or r["status"] not in
            ("OK","KNOWN_LENGTH_FAILURE","FAILED_DELIVERY_UNKNOWN") for _,r in assigned):
        raise ValueError("Actor receipts must be terminal for the original 90 requests")
    errors = [r for _,r in assigned if r["status"]=="FAILED_DELIVERY_UNKNOWN"]
    if len(errors)!=2 or any(r.get("error")!="stream_in_band_error" for r in errors):
        raise ValueError("Unexpected reason or count of failed Actor deliveries")
    stages = {}
    for stage in GRADE_STAGES:
        rows = load_stage(EVOLUTION,stage)
        if len(rows)!=83 or any(record is not None for _,record in rows):
            raise ValueError("Recovery only applies to the original unissued grade stages")
        path = EVOLUTION/"private"/f"{stage}_MANIFEST.json"
        stages[stage] = dict(requests=len(rows),manifest_sha256=sha256(path.read_bytes()).hexdigest())
    return errors, stages


def reset(dry_run):
    errors, stages = disposition()
    uri = str(EVOLUTION/"route.sqlite") if not dry_run else (EVOLUTION/"route.sqlite").as_uri()+"?mode=ro"
    pin = EVOLUTION/"private/GRADING_RECOVERY.json"
    with sqlite3.connect(uri,uri=dry_run) as db:
        if not dry_run:
            db.execute("BEGIN IMMEDIATE")
        reason, cooldown = db.execute("SELECT hard_stop,cooldown_until FROM dispatch WHERE id=1").fetchone()
        health = db.execute("SELECT streak,failures FROM stage_health WHERE id=1").fetchone()
        if reason != STOP or health!=(2,2):
            raise ValueError("Pause state changed; do not reset an unrelated or already resumed batch")
        now = time.time()
        if now < cooldown:
            raise ValueError("The preexisting cooldown has not elapsed")
        audit = dict(cooldown_elapsed=True, paused_by=reason, previous_health=list(health),
                     previously_dispatched_actors=90, actor_errors=sorted(r["request_sha256"] for r in errors),
                     planned_grades=stages, previously_dispatched_grades=0)
        if not dry_run:
            if pin.exists():
                raise ValueError("A recovery record already exists")
            with pin.open("x") as out:
                json.dump(audit,out,sort_keys=True,indent=2)
                out.write("\n")
            db.execute("UPDATE dispatch SET hard_stop=NULL WHERE id=1")
            db.execute("UPDATE stage_health SET streak=0,failures=0 WHERE id=1")
        print(json.dumps(audit,sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply-once",action="store_true")
    args = parser.parse_args()
    reset(dry_run=not args.apply_once)

"""Resume the same panel with per-wire transient recovery after the author's scheduling change."""
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
from pathlib import Path
import sys
import threading
import time
from urllib.error import HTTPError

import trial

old = trial.old
read, pin, sha = old.read, old.pin, old.sha
previous = trial.private
active = previous.parent/"retry-scheduler/private"
active.mkdir(parents=True,exist_ok=True,mode=0o700)
assert (previous/"transport/STOP").exists()
first_result = read(previous/"RESULT.json")
assert not first_result["physical"]["statuses"].get("PENDING_DELIVERY_UNKNOWN")
base_index = old.archive_index
raw_dispatch = old.Dispatcher
schedule = dict(workers=32, spacing=3.1, additional_transient_attempts=2,
                global_cooldown="only explicit server Retry-After", base_code=sha(Path(trial.__file__).read_bytes()),
                driver=sha(Path(__file__).read_bytes()), preceding=sha(first_result))
pin(active/"SCHEDULE.json",schedule)


def index(cards, service):
    hits = base_index(cards,service)
    for f in (previous/"bindings").glob("*.json"):
        path=trial.research/read(f)["path"]
        if path.is_file():
            hits[f.stem]=[(0,str(path),"BOUND")]
        elif path.is_relative_to(previous/"transport"):
            assert not path.with_name("request.json").exists() and not path.with_name("response.json").exists()
        else:
            hits[f.stem]=[(0,str(path),"UNRESOLVED")]
    return hits


class Control(old.DispatchControl):
    def cooldown(self):
        # Ordinary stream or connection errors use per-request recovery.
        pass

    def server_delay(self, raw):
        if not raw:
            return
        try:
            delay=float(raw) if raw.isdigit() else (parsedate_to_datetime(raw)-datetime.now(timezone.utc)).total_seconds()
        except (ValueError,TypeError,OverflowError):
            return
        if delay>0:
            with self.lock:
                self.db.execute("UPDATE dispatch SET cooldown_until=MAX(cooldown_until,?) WHERE id=1",(self.clock()+delay,))
                self.db.commit()


class Observe:
    def __init__(self,opener,control):
        self.opener,self.control=opener,control

    def open(self,*args,**kwargs):
        try:
            return self.opener.open(*args,**kwargs)
        except HTTPError as exc:
            if exc.code in (429,503):
                self.control.server_delay(exc.headers.get("Retry-After"))
            raise


def transient(path):
    if not path.is_file():
        return False
    rec=read(path)
    if rec["status"]=="HTTP_ERROR":
        return rec.get("http_status") in (408,429,500,502,503,504)
    return rec["status"]=="FAILED_DELIVERY_UNKNOWN" and rec.get("error") in {
        "stream_in_band_error","stream_missing_done","RemoteDisconnected","TimeoutError",
        "ConnectionResetError","IncompleteRead","URLError","SSLEOFError","BrokenPipeError"}


class Recovery(raw_dispatch):
    def ask(self, uid, arm, track, wire):
        assert wire["model"]==old.MODEL
        digest=sha(wire)
        with self.guard:
            guard=self.locks.setdefault(digest,threading.Lock())
        with guard:
            binding=active/"bindings"/(digest+".json")
            if binding.is_file():
                saved=read(binding)
                path=trial.research/saved["path"]
                origin="shared/"+saved["origin"]
            else:
                known=self.index.get(digest)
                path=Path(min(known)[1]) if known else None
                origin="archive"
                attempts=0
                if path and path.is_relative_to(previous/"transport") and transient(path):
                    attempts=1
                    path=None
                while path is None:
                    path=self.send_one(uid,arm,track,wire,digest,attempts)
                    origin="retry" if attempts else "new"
                    if attempts>=2 or not transient(path):
                        break
                    attempts+=1
                    path=None
                pin(binding,{"path":str(path.relative_to(trial.research)),"origin":origin})
            result=self.reply(path,digest,wire)
            with self.guard:
                self.stats[track][origin]+=1
                self.stats[track]["status/"+result["status"]]+=1
            return result

    def send_one(self,uid,arm,track,wire,digest,attempt):
        protocol=dict(study=trial.HERE.name,registration=sha(self.reg),schedule=sha(schedule),request=digest,
                      model=old.MODEL,concurrency=1,spacing_seconds=3.1,automatic_retries=0,
                      stages={track:{k:wire[k] for k in ("temperature","max_tokens")}})
        # A wire has one stable claim key even when another equivalent task reaches it first.
        unit=dict(protocol_sha256=sha(protocol),method="matched",stage=track,root_id=digest,replicate=attempt)
        sampler=old.UsageObservableSampler(active/"transport",{"protocol":protocol,"units":[{"unit":unit,"request":wire}]})
        try:
            assert sampler.reference_sha==self.reg["service"]
            sampler.control.close()
            sampler.control=Control(old.PACING,3.1)
            sampler.opener=Observe(sampler.opener,sampler.control)
            path=sampler.root/"visible"/old.sampling_key(unit)/"record.json"
            if not path.is_file():
                try:
                    sampler.perform(unit,wire)
                except RuntimeError:
                    pass
            return path
        finally:
            sampler.close()


if __name__=="__main__":
    trial.private=active
    old.WORKERS=32
    old.archive_index=index
    old.Dispatcher=Recovery
    with old.prior.PROBE.runner_lock(active/"lock"):
        trial.run()

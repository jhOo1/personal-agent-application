"""Shared, persistent request identities for the one-draw release evaluation."""
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError

from qamc.common import sha
from qamc.transport_helpers import atomic_json
from qamc.contextual_match.usage_observability import UsageObservableSampler
from proposals.qamc_protocol_alignment.sampling import sampling_key
from proposals.qamc_protocol_alignment.transport import DispatchControl
import json
import math

REGISTERED_SPACING = 3.1
DISPATCH_SPACING = 2.5

class Control(DispatchControl):
    def __init__(self, path, cadence_file):
        # Initialize the original shared queue, retaining hard stops, reservations
        # and Retry-After. Only subsequent reservations use the new cadence.
        super().__init__(path, REGISTERED_SPACING)
        self.cadence_file = cadence_file

    def wait(self, stopped=lambda: False):
        def poll():
            if stopped():
                return True
            try:
                spacing = float(self.cadence_file.read_text())
            except FileNotFoundError:
                spacing = DISPATCH_SPACING
            if not math.isfinite(spacing) or spacing <= 0:
                raise ValueError("Expected a positive finite dispatch interval")
            self.spacing = spacing
            return False
        return super().wait(poll)

    def cooldown(self):
        # The operator chose per-wire retries for stream failures.
        pass

class Headers:
    def __init__(self, opener, control):
        self.opener, self.control = opener, control

    def open(self, *args, **kwargs):
        try:
            return self.opener.open(*args,**kwargs)
        except HTTPError as exc:
            raw=exc.headers.get("Retry-After")
            if raw and exc.code in (429,503):
                try:
                    delay=float(raw) if raw.isdigit() else (parsedate_to_datetime(raw)-datetime.now(timezone.utc)).total_seconds()
                except (ValueError,TypeError,OverflowError):
                    delay=0
                if delay>0:
                    with self.control.lock:
                        self.control.db.execute("UPDATE dispatch SET cooldown_until=MAX(cooldown_until,?) WHERE id=1",
                                                (self.control.clock()+delay,))
                        self.control.db.commit()
            raise

def request(private, service, stage, wire, digest):
    root=private/"transport"
    protocol=dict(study=private.parent.name,model=wire["model"],request=digest,
                  concurrency=1,spacing_seconds=REGISTERED_SPACING,automatic_retries=0,
                  stages={stage:{k:wire[k] for k in ("temperature","max_tokens")}})
    for attempt in range(3):
        unit=dict(protocol_sha256=sha(protocol),method="shared",stage=stage,root_id=digest,replicate=attempt)
        path=root/"visible"/sampling_key(unit)/"record.json"
        if not path.exists():
            sampler=UsageObservableSampler(root,{"protocol":protocol,"units":[{"unit":unit,"request":wire}]})
            try:
                assert sampler.reference_sha==service
                sampler.control.close()
                sampler.control=Control(private.parents[1]/"b2_candidate_persist_fr3_v1/private/transport/dispatch.sqlite",
                                        root/"DISPATCH_SECONDS")
                sampler.opener=Headers(sampler.opener,sampler.control)
                try:
                    sampler.perform(unit,wire)
                except RuntimeError:
                    if not path.is_file():raise
            finally:
                sampler.close()
        record=json.loads(path.read_bytes())
        retry=record.get("status")=="HTTP_ERROR" and record.get("http_status") in (408,429,500,502,503,504)
        retry|=record.get("status")=="FAILED_DELIVERY_UNKNOWN" and record.get("error") in {
            "stream_in_band_error","stream_missing_done","RemoteDisconnected","TimeoutError","ConnectionResetError",
            "IncompleteRead","URLError","SSLEOFError","BrokenPipeError"}
        if not retry:break
    return path

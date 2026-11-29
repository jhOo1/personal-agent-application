"""Persist pacing and one transport circuit for all stages in a development run."""
import json
from pathlib import Path
import urllib.request

from proposals.qamc_protocol_alignment import transport
from proposals.qamc_protocol_alignment.sampling import sampling_key
from qamc.contextual_match.usage_observability import UsageObservableSampler

CONNECT_OR_READ_TIMEOUT = 90
FAILURES_TO_STOP = 2


class BoundedOpener:
    """Clamp the connect and idle-read timeout without modifying requests."""
    def __init__(self, opener):
        self.opener = opener

    def open(self, request, *, timeout):
        return self.opener.open(request, timeout=min(timeout, CONNECT_OR_READ_TIMEOUT))


class RunDispatch(transport.DispatchControl):
    def __init__(self, path, spacing, **kwargs):
        super().__init__(path, spacing, **kwargs)
        with self.lock:
            self.db.execute("CREATE TABLE IF NOT EXISTS stage_health ("
                            "id INTEGER PRIMARY KEY, streak INTEGER NOT NULL, failures INTEGER NOT NULL)")
            self.db.execute("INSERT OR IGNORE INTO stage_health VALUES (1,0,0)")
            self.db.commit()

    def cooldown(self):
        with self.lock:
            self.db.execute("UPDATE dispatch SET cooldown_until=MAX(cooldown_until,?) WHERE id=1",
                            (self.clock() + 60,))
            self.db.commit()

    def observe(self, receipt):
        status = receipt["status"]
        if status != "OK" and status not in ("FAILED_DELIVERY_UNKNOWN", "HTTP_ERROR"):
            return
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            if status == "OK":
                self.db.execute("UPDATE stage_health SET streak=0 WHERE id=1")
            else:
                self.db.execute("UPDATE stage_health SET streak=streak+1, failures=failures+1 WHERE id=1")
                streak, failures = self.db.execute("SELECT streak,failures FROM stage_health WHERE id=1").fetchone()
                if streak >= FAILURES_TO_STOP or failures >= 3:
                    self.db.execute("UPDATE dispatch SET hard_stop=COALESCE(hard_stop,?) WHERE id=1",
                                    ("cross_stage_transport_failure",))
            self.db.commit()

    def stopped(self):
        with self.lock:
            return self.db.execute("SELECT hard_stop FROM dispatch WHERE id=1").fetchone()[0]


class GuardedSampler(UsageObservableSampler):
    """Use exact old payloads and journals with a run-level failure circuit."""
    def __init__(self, root, manifest, *, config=None, opener=None, clock=None, sleep=None):
        opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}), transport.NoRedirect())
        super().__init__(root, manifest, config=config, opener=BoundedOpener(opener), clock=clock, sleep=sleep)
        self.control.close()
        self.control = RunDispatch(Path(root).parent / "route.sqlite", self.protocol["spacing_seconds"],
                                   clock=clock, sleep=sleep)

    def _send(self, unit, public):
        try:
            return super()._send(unit, public)
        finally:
            path = self.root / "visible" / sampling_key(unit) / "record.json"
            if path.is_file():
                self.control.observe(json.loads(path.read_text()))

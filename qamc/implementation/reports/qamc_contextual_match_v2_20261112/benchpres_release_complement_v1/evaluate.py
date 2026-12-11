"""Run the registered letter complement with the frozen half-release implementation."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from threading import Lock
from time import monotonic

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "release_backbone_letter_half_v1"
spec = spec_from_file_location("half_release", PREVIOUS / "evaluate.py")
base = module_from_spec(spec)
spec.loader.exec_module(base)
from qamc_benchpres_formal_paper_bridge import source_rows

old = base.PRIVATE
private = base.RAW / HERE.name / "private"
private.mkdir(mode=0o700, parents=True, exist_ok=True)
base.PRIVATE = private


class Journal(base.Journal):
    def __init__(self, service, entries):
        super().__init__(service, entries, base.QWEN)
        self.rate_lock = Lock()
        self.last_reduction = float("-inf")

    def ask(self, stage, wire, slot=0):
        key = base.sha([slot, base.sha(wire)]) + ".json"
        dest = private / "bindings" / key
        with self.guard:
            if not dest.exists():
                for previous in (old, base.RAW / "benchpres_qwen_release_components_v1/private"):
                    inherited = previous / "bindings" / key
                    if inherited.is_file():
                        base.pin(dest, base.read(inherited))
                        break
        return super().ask(stage, wire, slot)

    def reduce_rate(self):
        # The transport persists every attempted 429, even when its retry succeeds.
        from sqlite3 import connect
        transport = private / "transport"
        db = transport / "samples.sqlite"
        if not db.exists():
            return
        with self.rate_lock:
            now = monotonic()
            if now - self.last_reduction < 90:
                return
            with connect(db.resolve().as_uri()+"?mode=ro", uri=True) as conn:
                recent = conn.execute("SELECT unit_key FROM samples ORDER BY rowid DESC LIMIT 64").fetchall()
            for (key,) in recent:
                path = transport / "visible" / key / "record.json"
                if path.is_file() and base.read(path).get("http_status") == 429:
                    spacing = transport / "DISPATCH_SECONDS"
                    value = float(spacing.read_text())
                    if value < 3.1:
                        tmp = spacing.with_suffix(".tmp")
                        tmp.write_text(str(min(3.1, value * 1.5)) + "\n")
                        tmp.replace(spacing)
                    self.last_reduction = now
                    return


def main(mode):
    letters = list(base.release.iter_release_cards("benchpres"))
    previous = base.read(old / "registration.json")
    ids = {c["uid"] for c in letters}
    first = set(previous["letters"])
    assert len(letters) == len(ids) == 390 and first == {c["uid"] for c in base.sample_letters()}
    assert len(first) == 195
    remaining = [c for c in letters if c["uid"] not in first]
    _, service = base.release.old.prior.enrollment()
    assert service == previous["service"]
    _, prompts_by_row = source_rows()
    profiles = {i: v.split("\n\nWrite a complete message to recipient", 1)[0] for i,v in enumerate(prompts_by_row)}
    prompts = base.read(base.release.ORIGINAL / "paper_baseline_validation_156_v1/PROMPTS.json")["base"]["d2g"]
    for c in remaining:
        base.bench_request(c)
    base.pin(private / "registration.json", {
        "letters": [c["uid"] for c in remaining], "pubrows": {c["uid"]: base.sha(c) for c in remaining},
        "methods": list(base.LETTER), "draws": 3, "service": service,
        "contract": base.sha((HERE / "PROTOCOL.md").read_bytes())})
    print("Registered 195 complement letters, 585 draws, 1755 method-draws", flush=True)
    if mode == "prepare":
        return
    assert mode == "run"
    base.release_unsent_reservations()
    transport = private / "transport"
    transport.mkdir(exist_ok=True, mode=0o700)
    cadence = transport / "DISPATCH_SECONDS"
    if not cadence.is_file():
        cadence.write_text("0.8\n")
    journal = Journal(service, base.archive(service))
    workers = 48
    print(f"Starting {workers} workers, shared cadence {cadence.read_text().strip()} s", flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(base.endpoint, c, arm, slot, journal, profiles, prompts, {})
                   for slot in range(3) for c in remaining for arm in base.LETTER]
        for n, future in enumerate(as_completed(futures), 1):
            future.result()
            if n % 20 == 0:
                journal.reduce_rate()
                print(f"Settled {n}/{len(futures)} assignments", flush=True)
    base.pin(private / "finished.json", {"letters": 195, "methods":list(base.LETTER), "draws":3})


if __name__ == "__main__":
    with base.release.old.prior.PROBE.runner_lock(private / "runner.lock"):
        main(sys.argv[2])

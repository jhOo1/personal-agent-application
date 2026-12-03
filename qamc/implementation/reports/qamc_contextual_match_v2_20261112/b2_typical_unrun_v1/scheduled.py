"""Run the exact registered units with one larger worker pool and shared pacing."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import os
import sys
import time

import trial
from qamc.transport_helpers import atomic_json

WORKER_LIMIT = 20
LIMIT_HEADERS = (
    "x-ratelimit-limit-requests", "x-ratelimit-limit-tokens",
    "x-ratelimit-limit-concurrent-requests", "x-ratelimit-limit-concurrency",
)


class ServicePacing(trial.DispatchControl):
    def cooldown(self):
        # NativeSampler invokes cooldown inside its exception handler. A complete
        # length-limited stream is a terminal output failure for that unit.
        cause = sys.exc_info()[1]
        if (type(cause).__name__ == "SamplingTransportError"
                and str(cause) == "finish_length"):
            return
        super().cooldown()


class LimitObserver:
    def __init__(self, opener, path):
        self.opener = opener
        self.path = path

    def open(self, *args, **kwargs):
        response = self.opener.open(*args, **kwargs)
        limits = {}
        for name in LIMIT_HEADERS:
            value = response.headers.get(name, "")
            if value.isascii() and value.isdigit() and len(value) <= 18:
                limits[name] = int(value)
        if limits:
            atomic_json(self.path, limits)
        return response


class ObservedSampler(trial.UsageObservableSampler):
    def __init__(self, root, manifest):
        super().__init__(root, manifest)
        key = trial.sampling_key(manifest["units"][0]["unit"])
        self.opener = LimitObserver(self.opener, Path(root) / "visible" / key / "numeric_limits.json")


def run():
    os.umask(0o077)
    trial.DispatchControl = ServicePacing
    trial.UsageObservableSampler = ObservedSampler
    panel = trial.read(trial.PRIVATE / "panel.json")
    available, _, parent = trial.setup()
    cards = [available[u] for u in panel["uids"]]
    pin, grading = trial.register(panel, cards, parent)
    if (pin != trial.read(trial.HERE / "REGISTRATION.json")
            or grading != trial.read(trial.HERE / "EVALUATION_PIN.json")):
        raise ValueError("Expected exact registered generation and grading")
    jobs = [(card, draw, method) for card in cards for draw in range(1, card["draws"] + 1)
            for method in (trial.METHOD, trial.opponent_name(card))]
    jobs.sort(key=lambda job: (trial.sha([trial.HERE.name, job[0]["uid"], job[1]]), job[2]))
    with trial.runner_lock(trial.PREVIOUS / "generation.lock"), trial.runner_lock(trial.PRIVATE / "generation.lock"):
        receipts = list((trial.PRIVATE / "transport/visible").glob("*/record.json"))
        if any(trial.read(p)["status"] == "PENDING_DELIVERY_UNKNOWN" for p in receipts):
            raise RuntimeError("Inspect unresolved previous deliveries before resuming")
        epoch = trial.PRIVATE / "schedule_epochs"
        epoch.mkdir(exist_ok=True)
        stamp = time.time_ns()
        atomic_json(epoch / f"{stamp}.json", {"started_unix": stamp / 1e9, "workers": WORKER_LIMIT,
                    "spacing_seconds": trial.SPACING, "previous_receipts": len(receipts)})
        with ThreadPoolExecutor(max_workers=WORKER_LIMIT) as pool:
            futures = [pool.submit(trial.settle, card, draw, method, pin, grading) for card, draw, method in jobs]
            try:
                for count, future in enumerate(as_completed(futures), 1):
                    future.result()
                    if count % 10 == 0 or count == len(jobs):
                        print(f"{count}/{len(jobs)} settled", flush=True)
            finally:
                for future in futures:
                    future.cancel()


if __name__ == "__main__":
    run()

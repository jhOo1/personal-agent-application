"""Qualify a different user-provided gateway alias without research data."""

from pathlib import Path

from qamc.common import canonical, sha
from value_alias_support import data, ENGINE, PROBE


HERE = Path(__file__).resolve().parent
RUN = data.ROOT / HERE.name
PRIVATE = RUN / "private"
STAGE = "KimiWriterRoute"
ALIAS = "kimi-k2.6"
EXPECTED = "copper"
REQUEST = {
    "model": ALIAS,
    "temperature": 0,
    "max_tokens": 4096,
    "stream": True,
    "stream_options": {"include_usage": True},
    "messages": [
        {"role": "system", "content": "Answer the fictional inventory check in one word."},
        {"role": "user", "content": "The prop marked LARCH is copper. What material is LARCH made of?"},
    ],
}


def main():
    service = PROBE.read_reference()[1]
    plan = {"service": service, "expected": EXPECTED, "request": REQUEST, "max_physical": 1,
            "script_sha256": sha(Path(__file__).read_bytes())}
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with PROBE.runner_lock(RUN / "runner.lock"):
        PROBE.freeze(PRIVATE / "FROZEN.json", plan)
        ENGINE.OUT = PROBE.OUT = PRIVATE
        ENGINE.RUN = PROBE.RUN = RUN
        ENGINE.CAP = {STAGE: 1}
        key = ("synthetic-larch", "KIMI")
        result = ENGINE.stage(STAGE, {key: REQUEST},
                              {"experiment_sha256": sha(plan), "service_reference_sha256": service},
                              True, [])[key]
        receipt, = [data.READ(f) for f in (RUN / STAGE).glob("visible/*/record.json")]
        output = {k: receipt.get(k) for k in ("status", "http_status", "elapsed_seconds",
                  "finish_reason", "received_done", "returned_models", "usage", "automatic_retries")}
        output["qualified"] = (
            result["status"] == "OK"
            and result.get("answer", "").strip().casefold().rstrip(".") == EXPECTED
            and receipt.get("received_done") is True
            and receipt.get("finish_reason") == "stop"
            and receipt.get("returned_models") == [ALIAS]
        )
        output["model_alias"] = ALIAS
        output["plan_sha256"] = sha(plan)
        PROBE.freeze(PRIVATE / "SETTLED.json", output)
        print(canonical(output))


if __name__ == "__main__":
    main()

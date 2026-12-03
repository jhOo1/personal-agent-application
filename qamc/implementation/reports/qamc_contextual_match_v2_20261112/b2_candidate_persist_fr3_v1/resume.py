"""Resume the registered unit journal, also accepting the observable reader's error class."""
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
# Keep the registered program and all wire/unit digests unchanged.
trial = run_path(str(HERE / "trial.py"))
probe = trial["probe"]
reader = probe.UsageObservableSampler.__mro__[1]
error = reader._send.__globals__["SamplingTransportError"]
assert issubclass(error, RuntimeError)
# Dynamic module loading gives the observable reader its own exception class.
# A failed call is consumable only when the sampler saved a matching physical receipt.
trial["receipt"].__globals__["SamplingTransportError"] = (error, trial["SamplingTransportError"])
trial["main"]()

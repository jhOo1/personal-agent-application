"""Return archived empty-writer hashes and deliveries privately to the audit process."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import json
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent/"b2_fixed_answer_siblings_v1"))
import completion as c

with redirect_stdout(StringIO()):
    pin, (_, cards, answers, wires, _, _) = c.old.main(completion=c.capture)
locked = c.READ(c.PIN)
assert c.registration(locked) == c.READ(c.REG)
assert all(pin[k] == locked[k] for k in ("writers", "cohort", "service"))
print(json.dumps({u:[wires[u,c.ARM], answers[u,c.ARM]] for u in cards if (u,c.ARM) in answers}))

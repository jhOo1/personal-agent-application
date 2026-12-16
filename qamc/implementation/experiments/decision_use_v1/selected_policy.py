"""One-source advice candidate. The caller supplies the existing intent ranking."""
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json

import authorized_action as api
from qamc import preference_priority
from scope_permissions import Permissions

# Fixed writer contract from profile_pairs and role_instruction_run. Keep the
# evaluation modules out of dispatch. The offline comparison checks both texts.
DIRECT = """Complete the user's assignment in the requested language and format.
The current request and supplied facts govern the response. Respect binding constraints
on everyone affected. Keep an author's perspective distinct from a public claim or
a rule for other people. Do not mention the record, memory or identifiers. Do not
reveal private details unnecessarily. Return only a useful finished answer."""
DECISIVE = ("Use the supplied preference as the main criterion for the answer. "
            "Let it determine the choice among options that satisfy the request.")


def _seal(task, record):
    return sha256(json.dumps([task, record], sort_keys=True, allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class DirectAction(api.Action):
    seal: str = ""

    def render(self, records=None):
        if not self.uses:
            return None
        use, = self.uses
        record = dict(memory_id=use.source, text=use.quote)
        if (self.path != "direct_decisive" or self.draft or self.outline or self.instruction
                or use != api.Use(use.source, "choice", use.quote, "preference", DECISIVE)
                or self.seal != _seal(self.task, record)
                or (records is not None and list(records) != [record])):
            raise ValueError("Unbound direct writing request")
        return api.wire(DIRECT, dict(assignment=self.task, records=[record], instruction=use.purpose), 8192)


def select(task, records, state):
    if api.incumbent.core.action(task, records) != "reconsider" or not preference_priority.should_read(
            state.action, state.order, len(records)):
        return None
    record, = records
    if set(record) != {"memory_id", "text"}:
        raise ValueError("Expected one public source identifier and text")
    ((source, text),) = api.draft_link.catalog(records).items()
    use = api.Use(source, "choice", text, "preference", DECISIVE)
    return DirectAction("direct_decisive", deepcopy(task), uses=(use,), seal=_seal(task, record))


def answer(client, key, task, records, state):
    action = select(task, records, state)
    if action is None:
        return api.answer(client, key, task, records, state)
    writer = Permissions.from_action(action).editor(action)
    return api.execute(client, "selected-direct-1/write/" + key, writer, state.draft)

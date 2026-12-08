"""Reuse preparation for explicitly requested alternative drafts of one fixed task."""

from copy import deepcopy

from qamc.common import sha


PREPARATION = frozenset({
    "Route", "Select", "Selector", "ExtensionRoute", "PacketPreparation",
    "ExtensionPlan", "IPE", "MLE",
})


class DraftSession:
    """Keep one task snapshot and reuse only successful parts of its first draft.

    This API is for interactive revisions with intentionally fixed preparation.
    Instantiate once per immutable task in a single user session and call draft
    serially. Each completed draft invokes the writer again. Independent
    benchmark draws use the original entry.
    """

    def __init__(self, generator, task, sources, *, profile=None, stages=PREPARATION):
        self.generator = generator
        self._task, self._sources = deepcopy((task, sources))
        self._profile = profile
        self.stages = frozenset(stages)
        if not self.stages <= PREPARATION:
            raise ValueError("Only preparation stages can be reused")
        self._prepared = None

    def draft(self, request):
        prepared = self._prepared
        observed = {}

        def submit(stage, wire):
            if stage not in self.stages:
                return request(stage, wire)
            key = stage, sha(wire)
            if prepared is not None and key in prepared:
                return deepcopy(prepared[key])
            result = request(stage, wire)
            if result["status"] == "OK" and isinstance(result.get("answer"), str) and result["answer"].strip():
                observed[key] = {"status": "OK", "answer": result["answer"]}
            return result

        result = self.generator(self._task, self._sources, submit, self._profile)
        answer = result.get("answer")
        if prepared is None and result["status"] == "OK" and isinstance(answer, str) and answer.strip():
            statuses = result.get("statuses", {})
            # Some paths continue with explicit fallbacks after invalid controls.
            self._prepared = {key: receipt for key, receipt in observed.items()
                              if statuses.get(key[0], "OK") == "OK"}
        return result

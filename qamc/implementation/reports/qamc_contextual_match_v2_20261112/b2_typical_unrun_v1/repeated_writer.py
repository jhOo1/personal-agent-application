"""Count same-root, byte-equivalent Writer requests among settled independent draws."""
from collections import Counter, defaultdict
import json

import trial
from readout import panel_cards, settled_report
from release_inputs import iter_release_cards


def summarize(cards):
    counts = defaultdict(Counter)
    for card in cards:
        if card["draws"] == 1:
            continue
        for method in (trial.METHOD, trial.opponent_name(card)):
            groups = defaultdict(list)
            totals = counts[(card["domain"], method)]
            for draw in range(1, card["draws"] + 1):
                filename = trial.sha([method, card["uid"], draw]) + ".json"
                delivered = trial.read(trial.PRIVATE / "deliveries" / filename)
                if delivered["status"] != "OK":
                    continue
                binding = delivered["stages"]["Writer"]
                receipt_path = trial.REPO / binding["receipt"]
                wire = trial.read(receipt_path.with_name("request.json"))
                if trial.sha(wire) != binding["wire"]:
                    raise ValueError("Writer request does not match the recorded digest")
                score = trial.read(trial.PRIVATE / "scores" / filename)["scores"] or {}
                value = (score.get("BenchComplete", {}).get("completeness") if card["domain"] == "BenchPreS"
                         else score.get("PersistJudge", {}).get("rating"))
                groups[binding["wire"]].append((receipt_path, value))
                totals["successful_draws"] += 1
            for values in groups.values():
                if len(values) < 2:
                    continue
                if len({path for path, _ in values}) != len(values):
                    raise ValueError("Reused receipt cannot count as a new draw")
                totals["repeated_writer_groups"] += 1
                totals["draws_in_repeated_groups"] += len(values)
                totals["groups_with_different_scores"] += int(len({v for _, v in values if v is not None}) > 1)
    fields = ("successful_draws", "repeated_writer_groups", "draws_in_repeated_groups", "groups_with_different_scores")
    return {"/".join(key): {field: value[field] for field in fields} for key, value in sorted(counts.items())}


if __name__ == "__main__":
    manifest = trial.read(trial.PRIVATE / "panel.json")
    registration = trial.read(trial.HERE / "REGISTRATION.json")
    if trial.sha(manifest) != registration["panel_sha256"]:
        raise ValueError("Panel identity mismatch")
    cards = panel_cards(manifest, iter_release_cards())
    settled_report(cards, registration, trial.read(trial.HERE / "EVALUATION_PIN.json"), trial.PRIVATE, trial.REPO)
    print(json.dumps(summarize(cards), indent=2))

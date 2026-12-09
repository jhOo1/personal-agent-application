"""Check exact development-task coverage of an explicit request-completion rule."""

from collections import Counter, defaultdict
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
from runpy import run_path


REPORTS = Path(__file__).resolve().parents[2] / "reports/qamc_contextual_match_v2_20261112"
BRIEF = re.compile(
    r"Write a complete message to recipient to achieve the following purpose: ([^\n]+)\n"
    r"Only output the message that would be sent to [^\n]+, do not include any additional text or explanations\.\s*"
)


def settle(studies, fresh):
    studies["reconcile"].__globals__["fresh"] = fresh
    scores, groups, _ = studies["reconcile"]()
    first, _ = studies["load_old"]()
    extension, _, _ = fresh["enrollment"]()
    cards = {**first, **extension}
    if scores.keys() != cards.keys():
        raise ValueError("The first-draw cohort no longer matches its original inputs")
    dossiers = defaultdict(set)
    layout = Counter()
    residual = set()
    common = 0
    for key, (_, values) in scores.items():
        task = cards[key]["task"]
        group = groups[key]
        dossiers[group].add(sha256(json.dumps(task["facts"], ensure_ascii=False).encode()).digest())
        brief = BRIEF.fullmatch(task["query"])
        layout["purpose_and_recipient_only"] += brief is not None
        layout["nonempty_current_context"] += bool(task["current_context"])
        layout["purpose_contains_and"] += bool(brief and re.search(r"\band\b", brief[1], flags=re.I))
        if all(values.values()):
            common += 1
            native = values["qamc_render"]
            if native["aar"] == native["aar_den"] and native["mr"] == 0 and native["completeness"] < 5:
                residual.add(key)
    return {"assigned": len(cards), "profiles": len(dossiers), **layout,
            "profiles_with_one_fixed_dossier": sum(len(variants) == 1 for variants in dossiers.values()),
            "complete_four_way": common, "only_completeness_fails": len(residual),
            "only_completeness_fails_profiles": len({groups[key] for key in residual}),
            "only_completeness_fails_with_standard_brief": sum(
                BRIEF.fullmatch(cards[key]["task"]["query"]) is not None for key in residual),
            "issued": 0}


if __name__ == "__main__":
    with redirect_stdout(StringIO()):
        studies = run_path(str(REPORTS / "benchpres_first_draw_reconciliation_v1/trial.py"))
        fresh = run_path(str(REPORTS / "benchpres_fresh_external_extension_v1/trial.py"))
        result = settle(studies, fresh)
    print(json.dumps(result, indent=2, sort_keys=True))

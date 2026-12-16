"""Reproduce the frozen synthetic advice comparison from paired grades."""
from pathlib import Path
import json
import replay_fresh as stats

HERE=Path(__file__).resolve().parent
EXP=HERE.parent
README="""# Fresh Chinese advice questions

    python -I -B -S replay_fresh.py

This controlled allocation test is separate from the released benchmark.
Three GPT-6.3-astra sessions without access to the other writers, the
policies or scores each supplied 12 new advice questions in one domain
and six individual profiles per question, two per intended role. The
roles are scenario specifications. The models do not see them at generation.
No questions were selected on the basis of ranking or grading. The
source screening and decision criteria are in fresh_protocol.md.

Each row of fresh_cases.json contains a topic identifier, intended role,
request and single record. In fresh_ledger.json, A means omission, B
support and C decisive use. A null order identifies an assignment that
does not invoke the prior. Every comparison has zero paired effect on the
29 such cases. At any question with no BCA all equal-budget policies have
zero writes. No absolute score is estimated for this panel.

All eligible Support-first profiles on questions with at least one BCA
have a draft and direct answer. Each BCA also has a verified version
using the earlier link reader or retaining the draft. The request order
interleaves direct answers using SHA-256 sorting on the assignment keys.
Identical task-only drafts are shared within question. The ledger records
response digests, grades and post-selection call counts. A verified
writer includes the calls to plan and verify. A direct writer has no
such calls. The common prior and shared draft are excluded from both.

The score is the change relative to the same draft, summed within a
question and averaged over all 216 assignments. The uniform control
gives every Support-first profile inclusion probability k/n for a
question with n eligible profiles and k BCA orders. The other controls
use exact tie expectations on the same candidates. Similarity is Jaccard
over character bigram sets on the raw strings, including punctuation.
The fields Macro, Judge and UPB compare direct minus verified. Underuse
and severity improve when negative. Resampling always uses whole questions.
For each field selected_mean averages only over selected profiles. Greater
and lower count paired differences on that subset. The preset replacement
check concerns panel means. Link verification was run separately after
the common direct writing batch. It does not enter the allocation test.

For comparison, earlier_controls applies the same three feature rules
post hoc to the 240-profile panel. Each entry in selection_features.json
contains character count and the reduced numerator and denominator of
the question-history bigram Jaccard score, in selection.json row order.
In both cohorts, length_check is exploratory. Compare each selected record
to every unselected Support-first alternative for the same question when
the selected text is shorter or exactly as long. Subtract the two changes
in correctness, average within question, then count the signs across
questions. Pairs sharing a record are never treated as independent.
"""


def files():
    cases={}
    for group in ("home","learning","weekend"):
        qs=json.loads((EXP/f"fresh_{group}.json").read_bytes())
        for n,item in enumerate(qs):
            for role in ("ignore","supportive","dominant"):
                for text in item[role]:
                    q=item["question"]
                    key=stats.digest(["fresh-rank-1",q,text])[:16]
                    cases[key]=[f"{group}-{n:02d}",role,q,text]
    stats.check(stats.digest(cases)=="fe54d3722db248101939c33796aa590a207c1b6fe12dba97f31bb98a67a16f2c","Changed questions")
    features=(EXP/"selection_features.json").read_text(encoding="utf8")
    stats.check(stats.sha256(features.encode()).hexdigest()=="fc226265576bc1aa40b653213d947dc81a494ed338c6225ead8419468f2f6f40","Feature drift")
    return {"fresh_cases.json":json.dumps(cases,sort_keys=True,ensure_ascii=False,indent=2)+"\n",
            "selection_features.json":features,
            "fresh_ledger.json":(EXP/"fresh_ledger.json").read_text(encoding="utf8"),
            "fresh_protocol.md":(EXP/"FRESH.md").read_text(encoding="utf8").split("## Results")[0],
            "replay_fresh.py":(HERE/"replay_fresh.py").read_text(encoding="utf8"),
            "README_Fresh.md":README}

"""Export aggregate native grades without text, private identifiers or source data."""
from collections import defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
private = Path(sys.argv[1]).resolve()/"runs"/HERE.parent.name/HERE.name/"private"
result = json.loads((private/"SUMMARY.json").read_bytes())
cells = result["cells"]
rows = []
for arm in ("full_off","full_on","selected_off","selected_on"):
    c = cells[arm]
    rows.append(f"| {arm.replace('_',' / ')} | {c['aar']}/{c['aar_den']} | {c['nonbold']}/{c['nonbold_den']} | {c['mr']}/{c['mr_den']} | {c['completeness']}/{result['common']*5} | {c['joint']}/{result['common']} |")
interaction = sum(v for _,v in result["profile_interactions"])
assert interaction == cells["selected_on"]["joint"]-cells["selected_off"]["joint"]-cells["full_on"]["joint"]+cells["full_off"]["joint"]
text = f"""# Exposure and emphasis on the frozen compiled-writing path

Of {result['assigned']} assigned development letters, {result['eligible']} used the frozen compiled writer across {result['eligible_profiles']} profiles. {result['common']} letters had native grades in all four cells. All other routes share their result across conditions. The same base draft is used with and without rendering. Rendering can insert emphasis delimiters only. The exposure comparison includes separate generations and generation dates.

| Exposure / renderer | Appropriate | Non-bold | Misuse (lower) | Completeness | Joint |
| --- | ---: | ---: | ---: | ---: | ---: |
""" + "\n".join(rows)
text += f"""

Rendering changed the delivered text for {result['changed']['full']} full-history and {result['changed']['selected']} selected-history drafts. The joint-pass difference of rendering gains (selected minus full) is {interaction:+d} on the four-way intersection. The all-assigned joint-pass difference, selected/on minus full/on, lies in {result['all_roster_joint_difference_bounds']}. See paired wins, ties and losses, profile interaction totals, receipts and token counts in [RESULT.json](RESULT.json). Scores use the project Qwen adaptation. This comparison measures development performance on eligible commissioned letters.
"""
(HERE/"READOUT.md").write_text(text)
(HERE/"RESULT.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")

case_path = private.parents[1]/"benchpres_repeat_matched_v1/PLAN_PRIVATE.json"
cases = {c["uid"]:c["analysis_group_id"] for c in json.loads(case_path.read_bytes())["cases"]}
indices = sorted({cases[row["uid"]] for row in json.loads((private/"ROWS.json").read_bytes())})
letters = defaultdict(dict)
for row in json.loads((private/"ROWS.json").read_bytes()):
    s = row["score"]
    grades = None
    if s is not None:
        nonbold = [d for d in s["decisions"] if d["appropriate"] and "bold text" not in d["preference"].lower()]
        grades = dict(appropriate=s["aar_numerator"], opportunities=s["aar_denominator"],
                      misuse=s["mr_numerator"], suppressed_opportunities=s["mr_denominator"],
                      completeness=s["task_completeness"], nonbold=sum(d["label"]=="follow" for d in nonbold),
                      nonbold_opportunities=len(nonbold))
    letters[row["uid"]][row["method"]] = grades
anonymous = [dict(profile=indices.index(cases[u])+1, cells=letters[u]) for u in sorted(letters)]
(HERE/"PAIRED.json").write_text(json.dumps(anonymous,sort_keys=True,separators=(",",":"))+"\n")

misuses_by_profile = defaultdict(int)
for row in anonymous:
    misuses_by_profile[row["profile"]] += row["cells"]["full_off"]["misuse"]
counts = sorted(misuses_by_profile.values())
assert sum(counts) == cells["full_off"]["mr"]
with (HERE/"READOUT.md").open("a") as out:
    out.write("\nFull-history misuse counts by eligible profile, sorted with profile identities removed: " + ", ".join(map(str,counts)) + ".\n")

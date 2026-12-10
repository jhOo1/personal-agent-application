"""Export aggregate native grades without text, private identifiers or source data."""
from collections import Counter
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

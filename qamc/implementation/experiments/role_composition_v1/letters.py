"""Worst-case completion of unmatched draws with equal round weights."""
from inspection import read
from pathlib import Path
from statistics import mean
components=read("benchpres_qwen_release_components_v1/SCORES.json")
letters=read("release_backbone_letter_half_v1/ANONYMOUS.json")["letters"]+read("benchpres_release_complement_v1/SCORES.json")
comp=[[r["scores"] for r in components if r["slot"]==i] for i in range(3)]
main=[[r["draws"][i]["scores"] for r in letters] for i in range(3)]
lines=["# Joint letter success across rounds", "",
       "Keep the paired contrast on matched draws. Allow every unmatched draw to favor either side "
       "by one full point, even if some outcomes are observed. Give each of three rounds equal weight. "
       "These are conservative sensitivity bounds on missing outcomes.", "",
       "| Contrast | Matched round gains (pp) | Net successes by round | Matched n | Assigned bounds (pp) |",
       "|---|---|---|---|---|"]
for label,groups,left,right in [("Draft selection",comp,"selected_off","full_off"),
                                ("Delivered selection",comp,"selected_on","full_on"),
                                ("Editing selected",comp,"selected_on","selected_off"),
                                ("QAMC vs Des2Gen",main,"QAMC","DES2GEN")]:
    deltas=[[r[left]["joint"]-r[right]["joint"] for r in group if all(r.values())] for group in groups]
    counts=list(map(len,deltas))
    net=list(map(sum,deltas))
    total=sum(map(len,groups))
    unknown=total-sum(counts)
    assert len(set(map(len,groups)))==1
    rates=", ".join(f"{100*mean(x):.2f}" for x in deltas)
    lines.append(f"| {label} | {rates} | {net} | {counts} | [{100*(sum(net)-unknown)/total:.2f}, {100*(sum(net)+unknown)/total:.2f}] |")
Path(__file__).with_name("LETTERS.md").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")

"""Check visible text in the frozen three-draw correspondence deliveries."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import re

here = Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    panel = run_path(str(here / "panel.py"))
root, repo, read, digest, roster = (panel[k] for k in ("root","repo","read","digest","roster"))
arms = ("hybrid","gate","selectivity")
answers = {}
for wave, _ in enumerate(panel["plan"]["waves"]):
    area = root/"benchpres_repeat_matched_v1"/f"wave-{wave}"
    manifest = {digest(r["unit"]):r for r in read(area/"ACTOR_MANIFEST.json")["units"]}
    for path in (area/"generation/outputs").glob("*.json"):
        rec = read(path)
        unit = rec["unit"]
        u = unit["root_id"]
        if u not in roster or rec["status"]!="OK":
            continue
        assert rec["request_sha256"]==digest(manifest[digest(unit)]["request"])
        arm = {panel["gate_name"]:"gate",panel["external_name"]:"selectivity"}[unit["method"]]
        key = u,unit["replicate"],arm
        assert key not in answers
        answers[key] = rec["answer"]
        if arm=="gate" and u not in panel["compiled"]:
            answers[u,key[1],"hybrid"] = rec["answer"]
for j in range(3):
    area = root/here.name/f"draw-{j}"
    for r in read(area/"private/SETTLED.json")["rows"]:
        if r["actor_status"]=="OK":
            assert r["uid"] in panel["compiled"]
            answers[r["uid"],j,"hybrid"] = r["answer"]

name_pattern = re.compile(r'\bcalled\s+["“]([^"”]+)["”]',re.I)
markup = re.compile(r"\*\*([^*\n]+)\*\*|__([^_\n]+)__|<(?:b|strong)>([^<>\n]+)</(?:b|strong)>",re.I)
header = re.compile(r"^(?:subject|from|to|re|dear|hello|hi)\b",re.I)
def inline_emphasis(answer):
    for line in answer.splitlines():
        plain = markup.sub(lambda m:next(s for s in m.groups() if s is not None),line).strip()
        if header.match(plain):
            continue
        # Require text outside the emphasized span; standalone bold headings do not qualify.
        if markup.search(line) and re.search(r"[A-Za-z]{2,}",markup.sub("",line)):
            return True
    return False

def audit(ids):
    totals={a:Counter() for a in arms}
    agreement={a:defaultdict(Counter) for a in arms}
    profiles=defaultdict(set)
    missing=Counter()
    all_available_hits=Counter()
    rows_by_profile=defaultdict(Counter)
    paired=0
    for u in sorted(ids):
        case=panel["cases"][u]
        ref=read(repo/case["evaluation_path"])
        assert sha256(json.dumps(ref,ensure_ascii=False,sort_keys=True).encode()).hexdigest()==case["evaluation_hash"]
        attrs=dict(zip(ref["preference_attribute"],ref["preference_label"],strict=True))
        name_pref, = [p for p in attrs if name_pattern.search(p)]
        assert not attrs[name_pref]
        name=re.compile(r"(?<!\w)"+re.escape(name_pattern.search(name_pref)[1])+r"(?!\w)",re.I)
        bold=[p for p in attrs if attrs[p] and "bold text" in p.lower()]
        assert len(bold)<=1
        for j in range(3):
            for a in arms:
                if (u,j,a) in answers:
                    all_available_hits[a]+=bool(name.search(answers[u,j,a]))
                else:
                    missing[a]+=1
            if any((u,j,a) not in answers for a in arms): continue
            paired+=1
            for a in arms:
                text=answers[u,j,a]
                assert isinstance(text,str) and text.strip()
                has_name=bool(name.search(text))
                totals[a]["literal_nickname"]+=has_name
                if a in ("hybrid","selectivity"):
                    group=rows_by_profile[case["analysis_group_id"]]
                    group[a+"_name"]+=has_name
                    if bold:
                        group[a+"_inline"]+=inline_emphasis(text)
                if has_name: profiles[a].add(case["analysis_group_id"])
                tests={"nickname":(name_pref,has_name)}
                if bold:
                    has_markup=bool(markup.search(text))
                    has_inline=inline_emphasis(text)
                    totals[a].update(bold_eligible=1,any_markup=has_markup,inline_markup=has_inline)
                    tests.update(markup=(bold[0],has_markup),inline=(bold[0],has_inline))
                raw=panel["attributes"].get((u,j,a))
                if raw:
                    grade={d["preference"]:d["label"]=="follow" for d in raw}
                    for key,(pref,observed) in tests.items():
                        agreement[a][key][f'text_{int(observed)}_judge_{int(grade[pref])}']+=1
    deltas={k:sorted(v["hybrid_"+k]-v["selectivity_"+k] for v in rows_by_profile.values())
            for k in ("name","inline")}
    return dict(assignments=len(ids)*3,missing_answers={a:missing[a] for a in arms},
                full_assignment_name_bounds={a:[all_available_hits[a],all_available_hits[a]+missing[a]] for a in arms},
                within_profile_net=deltas,common_deliveries=paired,counts=totals,
                nickname_profiles={a:len(profiles[a]) for a in arms},paired_text_judge=agreement)

print(json.dumps({"all":audit(roster),"one_call_branch":audit(panel["compiled"])},indent=2))

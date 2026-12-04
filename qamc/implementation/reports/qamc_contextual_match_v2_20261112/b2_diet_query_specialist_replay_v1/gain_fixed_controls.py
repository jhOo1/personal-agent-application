"""Test pre-existing fixed-answer witnesses on the corrected fresh intervention gains."""
from collections import Counter,defaultdict
from pathlib import Path
import json, os, sys, subprocess
here=Path(__file__).resolve().parent
support_pairs = sys.argv[1:] == ["--support-pairs"]
all_pairs = support_pairs or sys.argv[1:] in (["--all-pairs"], ["--all-reverse"])
if not os.environ.get("QAMC_FIXED_GAIN_REPLAY"):
    launcher=here.parent/"b2_fixed_answer_siblings_v1/run.sh"
    marker='script="$1/compare.py"'
    shell=launcher.read_text()
    assert shell.count(marker)==1
    if sys.argv[1:] in (["--reverse"], ["--all-reverse"]):
        if all_pairs:
            os.environ["QAMC_ALL_REVERSE"]="1"
        os.environ["QAMC_IGNORE_IDENTITIES"]=subprocess.check_output(["bash",str(here/"gain_ignore_identity.sh")],text=True)
    elif sys.argv[1:] and not all_pairs:
        raise SystemExit("Unknown audit option")
    os.environ["QAMC_FIXED_GAIN_REPLAY"]=str(Path(__file__).resolve())
    os.execvp("bash",["bash","-c",shell.replace(marker,'script="$QAMC_FIXED_GAIN_REPLAY"'),str(launcher), *sys.argv[1:]])
sys.path[:] = [p for p in sys.path if Path(p).resolve() != here]
import completion as c
inventory,(pairs,cards,answers,wires,marks,grade_jobs)=c.old.main(completion=c.capture)
pin=c.READ(c.PIN)
assert c.READ(c.REG)==c.registration(pin)
assert all(pin[k]==inventory[k] for k in ("service","cohort","writers","policy"))
for u,t,donor,h in pin['aliases']:
    assert c.sha(grade_jobs[u,c.ARM,t])==h
    path=c.old.stage_file(c.RUN,t,donor,c.ARM,h)
    marks[u,c.ARM,t]=c.old.grade(path,cards[u],answers[u,c.ARM],t,pin['service'],cards)
rows=c.READ(here/"QWEN_WRITER_CORRECTION.json")["rows"]
families,inputs={},{}
bound={}
anon=defaultdict(list)
for r in rows:
    anon[r["task"],r["task_history"]].append(r)
for u,card in sorted(cards.items()):
    f=families.setdefault(c.sha(card["task"]),len(families)+1)
    i=inputs.setdefault(c.sha([card["task"],card["sources"]]),len(inputs)+1)
    r=anon[f,i].pop(0)
    assert (r["positions"],r["stratum"])==(card["positions"],card["stratum"])
    bound[u]=r
def verdict(values, sizes):
    if any(v is not None and v!=n for v,n in zip(values,sizes,strict=True)):
        return "fail"
    return "unknown" if None in values else "pass"
output=[]
for a,b in pairs:
    if cards[b]["stratum"] != ("B_only" if support_pairs else "contains_C"):continue
    sizes=[cards[u]["positions"] for u in (a,b) for _ in c.TRACKS]
    def result(arm):
        return verdict([v for u in (a,b) for v in bound[u]["scores"][arm]],sizes)
    if not all_pairs and (result("KEEP")!="pass" or result("EMPTY")!="fail"):continue
    record=dict(task=bound[a]["task"],ignore=bound[a]["task_history"],applicable=bound[b]["task_history"],group=bound[b]["group"])
    if all_pairs:
        record.update(keep=result("KEEP"), empty=result("EMPTY"))
    for name in ("CLOSED_E",c.ARM):
        identical=(a,name) in answers and (b,name) in answers and answers[a,name]==answers[b,name] and wires[a,name]==wires[b,name]
        values=[z[0] if (z:=marks.get((u,name,t))) else None for u in (a,b) for t in c.TRACKS]
        record[name]=verdict(values,sizes) if identical else "unknown"
        if support_pairs:
            for side, offset in (("ignore", 0), ("support", len(c.TRACKS))):
                end = offset + len(c.TRACKS)
                record[f"{name}_{side}"] = verdict(values[offset:end], sizes[offset:end]) if identical else "unknown"
        if name==c.ARM:assert record[name]==result("empty")
    if "QAMC_IGNORE_IDENTITIES" in os.environ:
        link=json.loads(os.environ["QAMC_IGNORE_IDENTITIES"])[a]
        fixed=answers.get((a,c.ARM))
        same=fixed is not None and link is not None and (link.get("fixed_by_construction") or link.get("verified_answer_sha")==c.sha(fixed))
        applicable_scores=[z[0] if (z:=marks.get((b,c.ARM,t))) else None for t in c.TRACKS]
        if all_pairs:
            own = verdict(bound[a]["scores"]["KEEP"],[cards[a]["positions"]]*2)
            usable = same and answers.get((b,c.ARM)) == fixed and wires.get((a,c.ARM)) == wires.get((b,c.ARM))
            record["ignore_own"] = own
            record["identity_verified"] = usable
            record["crossed"] = applicable_scores if usable else None
            record["reverse_shared"] = verdict([*bound[a]["scores"]["KEEP"],*(applicable_scores if usable else [None,None])],sizes)
        record["ignore_side_reused_on_applicable"]=verdict(applicable_scores,[cards[b]["positions"]]*2) if same else "unknown"
    output.append(record)
assert len(output)==(28 if support_pairs else 86 if all_pairs else 15)
counts=Counter((r["CLOSED_E"],r[c.ARM]) for r in output)
print(json.dumps(dict(pairs=sorted(output,key=lambda r:(r["task"],r["ignore"],r["applicable"])),
                      counts={f"{a}/{b}":v for (a,b),v in sorted(counts.items())}),indent=2))

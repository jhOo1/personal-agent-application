"""Diagnostic final-answer format and exact native fallback behavior on saved completions."""
import json
import re
from collections import Counter
from pathlib import Path
import ast

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OLD=ROOT.parent/"qamc"
RUN=ROOT/"runs"/HERE.parent.name
P=RUN/"personamem_option_contrast_v1_top24_run"/"private"
RELEASE=OLD/"data/decision_binding_20261028"


def read(p):
    return json.loads(p.read_bytes())


def summarize():
    # Execute only the named parser from the pinned authors' file.
    tree=ast.parse((RELEASE/"personamem/official_inference.py").read_text())
    fn,=[x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=="extract_answer"]
    env={"re":re}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),"native-extractor","exec"),env)
    parse=env["extract_answer"]
    refs=read(RELEASE/"pilot_references_PRIVATE.json")
    sets=read(P/"FREEZE.json")["assignments"]
    bank=read(P/"RESPONSES.json")
    outcome=read(HERE/"RESULTS.json")["rows"]
    stats={}
    for row in outcome:
        u=row["uid"]
        for arm,data in row["options"].items():
            c=stats.setdefault(arm,Counter())
            answer=bank[sets[u][arm]].get("answer")
            if not answer:
                c["unknown"]+=1
                continue
            target=refs[u]["correct_answer"]
            ok, span=parse(None,answer,target)
            assert ok==data["correct"]
            expected=target.strip("() ").lower()
            # First pass of the published parser, before its full-response fallback.
            tail=answer.strip().split("<final_answer>")[-1].strip()
            if tail.endswith("</final_answer>"):
                tail=tail[:-len("</final_answer>")].strip()
            letters=set(re.findall(r"\(([a-d])\)",tail.lower())) or set(re.findall(r"\b([a-d])\b",tail.lower()))
            c["valid_response"]+=1
            c["fallback_only_correct"]+=bool(ok and letters!={expected})
            match=re.fullmatch(r"\(?([a-d])\)?[.\s]*",tail,re.I)
            c["only_id_in_final_segment"]+=bool(match)
            c["only_id_and_correct"]+=bool(match and match.group(1).lower()==expected)
    return stats


if __name__=="__main__":
    d=summarize()
    (HERE/"ANSWER_CONTRACT.json").write_text(json.dumps(d,sort_keys=True,indent=2)+"\n")
    print(d)

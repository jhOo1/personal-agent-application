"""Verify the retained preferences in the first-round word-matched experiment."""
import json
from pathlib import Path
from runpy import run_path


def summarize(root):
    interval=run_path(str(root/"letter_follow_replay.py"))["interval"]
    historical=json.loads((root/"letter_follow_scores.json").read_bytes())[0]
    control=json.loads((root/"letter_position.json").read_bytes())
    assert len(historical)==len(control)==39
    rows=[]
    for pair,additional in zip(historical,control,strict=True):
        assert len(pair)==len(additional)==6
        block=[]
        for previous,extra in zip(pair,additional,strict=True):
            assert len(previous)==4 and len(extra)==2
            values=previous+extra
            assert all(type(v) is int and v in (0,1) for v in values)
            block.append(values)
        rows.append(block)
    result={}
    for j,judge in enumerate(("Qwen","DeepSeek")):
        full,selected,substituted=2*j,2*j+1,4+j
        def change(a,b):
            diffs=[[x[b]-x[a] for x in block] for block in rows]
            return dict(wins=sum(d.count(1) for d in diffs),losses=sum(d.count(-1) for d in diffs),
                        effect=interval([sum(d) for d in diffs],6))
        def totals(start=0,stop=6):
            return [sum(x[k] for block in rows for x in block[start:stop])
                    for k in (full,substituted,selected)]
        result[judge]=dict(totals=totals(),profiles=[totals(a,b) for a,b in ((0,1),(1,3),(3,5),(5,6))],
            substitute_minus_full=change(full,substituted),
            select_minus_substitute=change(substituted,selected))
    assert result["Qwen"]["totals"]==[195,211,204]
    assert result["DeepSeek"]["totals"]==[173,187,184]
    assert result["Qwen"]["substitute_minus_full"]["effect"]==[6.84,2.14,11.97]
    assert result["DeepSeek"]["substitute_minus_full"]["effect"]==[5.98,1.28,11.11]
    return result


if __name__=="__main__":
    print(json.dumps(summarize(Path(__file__).parent)))

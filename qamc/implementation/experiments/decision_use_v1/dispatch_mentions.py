"""Exploratory sensitivity analysis. Do not substitute this for exact logistics."""
import json
from pathlib import Path
from runpy import run_path


def mentions(root):
    study=run_path(str(root/"dispatch_crossed.py"))
    inputs=study["panel"](root)
    answers=json.loads((root/"dispatch_outputs.json").read_bytes())["results"]
    result={}
    for model in study["MODELS"]:
        model_rows={}
        for arm in study["ARMS"]:
            exact=present=incidental=0
            for k,(_,key) in inputs.items():
                if not k.endswith("-"+arm):
                    continue
                text=answers[model][k]
                target,foil,title=key
                placeholder="never-in-a-letter-77bf8c327243"
                assert placeholder not in text.casefold()
                all_targets=study["score"](text,(target,[placeholder]*3,title))[-1]
                original=study["score"](text,key)
                assert original[-1]<=all_targets
                present+=all_targets
                exact+=original[-1]
                incidental+=int(all_targets and not original[1] and original[0] and original[2])
            model_rows[arm]=dict(exact=exact,all_targets_present=present,
                                 excluded_for_second_weekday_only=incidental)
        result[model]=model_rows
    return result


if __name__=="__main__":
    print(json.dumps(mentions(Path(__file__).parent)))

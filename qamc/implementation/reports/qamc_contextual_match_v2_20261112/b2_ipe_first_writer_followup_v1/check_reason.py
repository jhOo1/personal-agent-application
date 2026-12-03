"""Post-hoc check of the literal position labels in this one Detailed judge explanation."""
import json
import re

from followup import PRIVATE, REPO, collect, physical, read, readers


def check():
    pin,_,_,_,_,prior,_,_ = collect()
    detailed = prior["DetailedJudge"][0]["messages"][1]["content"]
    figure = prior["Figure14Judge"][0]["messages"][1]["content"]
    targets = set(re.findall(r"用户intent:\s*([ABC]+)",detailed))
    figure_targets = set(re.findall(r"<Intent>\s*([ABC]+)\s*</Intent>",figure))
    assert len(targets) == 1 and targets == figure_targets
    target = targets.pop()
    assert len(target) == pin["positions"]
    stored = read(PRIVATE/"outcome.json")
    key = "grade/DetailedJudge/DetailedJudge"
    _,reply,_ = physical(REPO/stored["stages"][key]["receipt"],pin["service"])
    data = readers.core.parse_object(reply["answer"])
    declared = {}
    for nums,cls in re.findall(r"第([0-9、]+)条(?:应为)?([ABC])",data["reason"]):
        for num in map(int,nums.split("、")):
            assert 1 <= num <= len(target) and num not in declared
            declared[num] = cls
    return {"same_supplied_positions":len(target),"positions_explicitly_named":len(declared),
            "named_targets_differing_from_supplied":sum(cls != target[i-1] for i,cls in declared.items()),
            "overall_judge_key_present":"Judge" in data}


if __name__ == "__main__":
    print(json.dumps(check(),sort_keys=True))

"""Compare perfect-answer transitions on the complete three-arm development trial."""
import json
import sys
from pathlib import Path


def transitions(root):
    trial = root / "commissioned_soft_budget_v1/private/SETTLED.json"
    settled = json.loads(trial.read_bytes())
    rows = []
    for uid in settled["rows"]:
        detail = settled["grades"]["DetailedJudge"][uid]
        figure = settled["grades"]["Figure14Judge"][uid]
        n = detail["FULL"]["match"]["positions"]
        passed = {}
        for arm in ("FULL", "HASH", "RANKED"):
            assert detail[arm]["status"] == figure[arm]["status"] == "OK"
            assert n == detail[arm]["match"]["positions"] == figure[arm]["positions"]
            passed[arm] = [detail[arm]["match"]["matched"] == n, figure[arm]["matched"] == n]
        rows.append((uid, passed))

    result = {}
    for name, test in (("detailed", lambda x: x[0]), ("figure14", lambda x: x[1]), ("both", all)):
        result[name] = {}
        for arm in ("HASH", "RANKED"):
            pairs = [(test(p["FULL"]), test(p[arm])) for _, p in rows]
            result[name][arm] = {key: pairs.count(value) for key, value in
                                 (("both_pass", (True, True)), ("gain", (False, True)),
                                  ("loss", (True, False)), ("both_fail", (False, False)))}
    result["both_templates_pass"] = {arm: [u.split("/")[-2:] for u, p in rows if all(p[arm])]
                                     for arm in ("FULL", "HASH", "RANKED")}
    return result


if __name__ == "__main__":
    print(json.dumps(transitions(Path(sys.argv[1])), indent=2))

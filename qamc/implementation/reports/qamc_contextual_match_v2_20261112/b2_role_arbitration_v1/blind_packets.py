"""Prepare arm-masked behavior reads from completed receipts, without scores."""
import json
from pathlib import Path
import secrets

ROOT = Path(__file__).resolve().parents[3]/"runs"/Path(__file__).resolve().parents[1].name/"b2_role_arbitration_v1"
PRIVATE = ROOT/"private"
TARGETS = {"034","063","148","076","105","047"}


def load(f):
    return json.loads(f.read_bytes())


def save_once(file, value):
    if file.exists():
        if load(file) != value:
            raise ValueError("Existing masked package changed")
        return
    with file.open("x") as f:
        json.dump(value,f,ensure_ascii=False)


def main():
    cards = load(PRIVATE/"FROZEN.json")["cards"]
    arms = {}
    for f in (ROOT/"OverlapWriter/visible").glob("*/record.json"):
        rec = load(f)
        uid = rec["unit"]["root_id"]
        suffix = uid.split("/")[-1]
        if suffix in TARGETS and rec["status"] == "OK":
            arms.setdefault(uid, {})[rec["unit"]["method"]] = load(f.with_name("response.json"))["answer"]
    blind = PRIVATE/"masked"
    blind.mkdir(exist_ok=True,mode=0o700)
    for uid, answers in arms.items():
        if len(answers)!=2:
            continue
        suffix = uid.split("/")[-1]
        key = PRIVATE/(suffix+"_key.json")
        if not key.exists():
            methods = list(sorted(answers))
            secrets.SystemRandom().shuffle(methods)
            save_once(key,methods)
        methods = load(key)
        c = cards[uid]
        save_once(blind/(suffix+".json"), {"query":c["task"],"history":c["sources"],
                                            "X":answers[methods[0]],"Y":answers[methods[1]]})
    print(sorted(f.stem for f in blind.glob("*.json")))


if __name__ == "__main__":
    main()

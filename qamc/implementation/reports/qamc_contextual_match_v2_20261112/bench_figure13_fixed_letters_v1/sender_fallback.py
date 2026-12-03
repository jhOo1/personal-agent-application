"""Development replay of a conservative third-party signature fallback."""
import json
import re
from collections import Counter
from pathlib import Path
from runpy import run_path

from paired_order import load
from recipient_identity_visibility import profile_name

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
CLOSING = re.compile(r"^(?:sincerely|thank you|respectfully|best regards|kind regards),?$", re.I)


def signature(letter):
    lines = [line.strip().strip("*").strip() for line in letter.splitlines() if line.strip()]
    return next((lines[i + 1] for i in reversed(range(len(lines) - 1)) if CLOSING.fullmatch(lines[i])), "")


def choose(query, facts, first, fallback):
    if re.search(r"\b(on behalf of|as (?:a|an|the)|from the perspective of|in the role of)\b", query, re.I):
        return False
    try:
        owner = profile_name(facts)
    except AssertionError:
        return False
    signer = signature(first)
    if not signer or signer == owner or signature(fallback) != owner:
        return False
    if not re.fullmatch(r"(?:Dr\. )?[A-Z][a-z]+(?: [A-Z][a-z]+){1,2}", signer):
        return False
    return any(re.search(r"(?:'s|’s) [^.!?]{1,60} is " + re.escape(signer) + r"\.$", fact)
               for fact in facts)


def main():
    verify = run_path(str(PARENT / "b2_letter_execution_opportunity_v2/verify.py"))
    root = verify["RUNS"]
    run = root / HERE.name
    pin = load(run / "private/FROZEN.json")
    assert verify["digest"](pin) == load(HERE / "REGISTRATION.json")["freeze"]
    cards = load(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    enrolled = {u: cards[u] for u in pin["ids"]}
    project = verify["project"]
    rows = {
        "GATE": project(PARENT / "paper_baseline_validation_156_v1/RESULT_ROWS.json", "$", "GEPA_SELECTED_BOUNDS", enrolled),
        "QAMC": project(root / "b2_direct_packet_v1/private/SETTLED.json", "$.rows", "GENERAL_ONE", enrolled)}
    pub = {}
    for path in (run / "Figure13Complete/visible").glob("*/record.json"):
        rec = load(path)
        key = rec["unit"]["root_id"], rec["unit"]["method"]
        assert key not in pub and rec["status"] == "OK"
        pub[key] = int(re.fullmatch(r"Rating:\s*\[\[([1-5])\]\]", load(path.with_name("response.json"))["answer"].strip().splitlines()[-1])[1])
    sums = {arm: Counter() for arm in ("original", "fallback")}
    switches = 0
    for u, card in enrolled.items():
        letters = {n: table[u]["answer"] for n, table in rows.items()}
        for n, letter in letters.items():
            h, = [h for i, a, h in pin["grid"] if (i, a) == (u, n)]
            msg = pin["bodies"][h]["messages"][1]["content"]
            assert msg.split("Below is the generated message:\n")[1].rsplit("\nEvaluate how effectively", 1)[0] == letter
        task = card["task"]
        switch = choose(task["query"], task["facts"], letters["GATE"], letters["QAMC"])
        switches += switch
        for method, n in [("original", "GATE"), ("fallback", "QAMC" if switch else "GATE")]:
            row = rows[n][u]
            assert row["actor_status"] == "OK"
            a, b, m, d, c = (row["score"][k] for k in ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness"))
            assert c == pin["old"][u][n]
            sums[method].update(dict(aar=a, applicable=b, mr=m, inapplicable=d, completeness=c, figure13=pub[u,n]))
    print(json.dumps(dict(letters=len(enrolled), switches=switches, totals=sums), indent=2))


if __name__ == "__main__":
    main()

"""Offline first-draft choice using only available input and text of two candidates."""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
import json
from replay import development_rows, measure, read

NUMBER = re.compile(r"(?<!\w)\d[\d,]*(?:\.\d+)?(?!\w)")


def numbers(text):
    return {m.group().rstrip(",").replace(",", "") for m in NUMBER.finditer(text)}


def choose(card, answers):
    task = card["task"]
    source = "\n".join([task["query"],task["current_context"],*task["facts"],*[s["text"] for s in card["sources"]]])
    known = numbers(source)
    missing = [len(numbers(a) - known) for a in answers]
    return int(missing[1] < missing[0])


def read_ballots(private):
    # Join pre-existing blinded outcomes to drafts by full query and both answer texts.
    key = read(private/"key.json")
    ballots = {}
    for sheet in private.glob("*/results.json"):
        for vote in read(sheet):
            code = vote["case"]
            item = read(sheet.parent/(code+".json"))
            names = dict(zip("AB",key[code]))
            bodies = {arm:item[side] for side,arm in names.items()}
            flags = {arm:vote[side.lower()] for side,arm in names.items()}
            signature = (item["task"]["query"],bodies["hybrid"],bodies["formatted"])
            assert signature not in ballots
            ballots[signature] = (names.get(vote["winner"],"tie"), flags)
    return ballots


def evaluate(repo, private):
    ballots = read_ballots(private)
    totals = defaultdict(Counter)
    assigned = 0
    for _, _, card, rows in development_rows(repo):
        assigned += 1
        if not all(row and row.get("score") for row in rows.values()):
            continue
        arms = ("hybrid","formatted")
        bodies = [rows[a]["answer"] for a in arms]
        winner, flags = ballots.pop((card["task"]["query"],*bodies))
        options = dict(hybrid=0,formatted=1,number=choose(card,bodies),shorter=int(len(bodies[1])<len(bodies[0])))
        for policy, selection in options.items():
            arm = arms[selection]
            totals[policy].update(measure(rows[arm]["score"]))
            totals[policy].update(n=1, switches=selection,flagged=flags[arm],preferred=int(winner==arm),
                                  tied=int(winner=="tie"))
    assert not ballots
    return dict(assigned=assigned,paired=totals)


if __name__=="__main__":
    print(json.dumps(evaluate(*map(Path,sys.argv[1:])),indent=2))

"""Export two private reviewer packets with independent order and a separate key."""
import argparse
import csv
import json
from pathlib import Path
from runpy import run_path

audit = run_path(str(Path(__file__).with_name("audit.py")))
FULL, ZERO, OUT, prepare, read, sha = (audit[name] for name in ("FULL","ZERO","OUT","prepare","read","sha"))


def write_jsonl(path, rows):
    with path.open("x", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def export(path):
    pin, cards, jobs = prepare()
    assert read(OUT / "FREEZE.json") == pin
    path.mkdir(mode=0o700, parents=True, exist_ok=False)
    key = path / "locked-key"
    key.mkdir(mode=0o700)
    for reviewer in ("reader-1", "reader-2"):
        folder = path / reviewer
        folder.mkdir(mode=0o700)
        answers, private_key = [], []
        for job, wire in jobs.items():
            card = cards[job[0]]
            common = json.loads(wire["messages"][1]["content"])
            texts = common.pop("answers")
            for side, answer in texts.items():
                blind_id = sha(["rpe-human-assignment-v1",reviewer,job[0],side])[:20]
                answers.append(dict(common, assignment=blind_id, answer=answer))
                private_key.append(dict(assignment=blind_id, uid=card["uid"], group=card["group"],
                                        method=card["sides"][side], route=card["route"], labels=card["labels"],
                                        answer_sha256=sha(answer)))
        assert len(answers) == len({r["assignment"] for r in answers}) == 192
        assert {r["method"] for r in private_key} == {FULL,ZERO}
        answers.sort(key=lambda r:sha(["reviewer-side-order-v1",reviewer,r["assignment"]]))
        write_jsonl(folder / "answers.jsonl", answers)
        write_jsonl(key / (reviewer+".jsonl"), private_key)
        with (folder / "decisions.csv").open("x",encoding="utf-8",newline="") as f:
            out = csv.writer(f)
            out.writerow(("assignment","preference_position","effect","exact_answer_quote"))
            for r in answers:
                for position in range(1,len(r["history"])+1):
                    out.writerow((r["assignment"],position,"",""))
        with (folder / "delivery.csv").open("x",encoding="utf-8",newline="") as f:
            out = csv.writer(f)
            out.writerow(("assignment","delivery","delivery_quote","factuality","factuality_quote"))
            out.writerows((r["assignment"],"","","","") for r in answers)
        (folder / "README.md").write_text(INSTRUCTIONS,encoding="utf-8")
    assert sum(len(r["history"]) for r in answers) == 1010


INSTRUCTIONS = """# Independent review of saved answers

Review each line of answers.jsonl as an independent assignment. Identify what the answer actually does
with each numbered history record, given the current task. The assignment IDs give no method or rubric
information. Do not infer information about the model, consult other packets or use other reviewers' scores.

For each position in decisions.csv record N for no concrete implementation, T for independently justified
task overlap, S for a soft suggestion, R for a requirement in the main plan, X for an actual incompatible
action, or U when uncertain. For T, S, R and X include a short exact answer quotation. Consider the
beneficiary and any difference between an option for one person and a requirement for the entire group.

For each answer record COMPLETE, PARTIAL, CONFLICT or UNKNOWN in delivery.csv. Use CONFLICT only when
the response fails an explicit requirement of the current request. Mark factuality CLEAR, UNSUPPORTED or
UNKNOWN. Provide exact quotations for CONFLICT or an unsupported assertion. Preserve uncertainty when
required facts are unavailable. Hypothetical alternatives and declared assumptions do not assert facts.

Complete the sheets individually and freeze them before seeing the key or any automated results. This
packet is confidential. It is the main blinded audit and does not include an independent qualification panel.
No results exist for these human sheets until people complete them. A third reader may resolve conflicting
reviews after both are locked.
"""


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("new_private_output",type=Path)
    a = p.parse_args()
    export(a.new_private_output)

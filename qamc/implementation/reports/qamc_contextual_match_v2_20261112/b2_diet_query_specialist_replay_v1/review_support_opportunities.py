"""Read the four archived texts and eight adapted judgments locally for the two screened cases.

Use the restored b2_fixed_answer_siblings_v1/run.sh Python environment with this
script as entry point. Output contains raw development material and stays private.
"""
import json
import completion as c

CASES = (
    "rpeval/formal_multi_v1/explicit/083",
    "rpeval/pa_transfer_20261109/170973f712068b817d5a",
)


def inspect(pairs, cards, answers, wires, marks, jobs, paths, service):
    completion_pin = c.READ(c.PIN)
    rp = c.old.AUTHOR["original_rows"](CASES)
    reference = c.ROOT / "admission_rp_reference_v1"
    rp_jobs = c.READ(reference / "private/FROZEN.json")["jobs"]
    for uid in CASES:
        card = cards[uid]
        assert card["stratum"] == "B_only"
        for arm, answer in (("RP", rp[uid]["answer"]), ("EMPTY", answers[uid, c.ARM])):
            reasons = {}
            for track in c.TRACKS:
                if arm == "RP":
                    wire = dict(c.old.AUTHOR["render"](card["score_frames"][track], answer),
                                model="qwen3.8-flash")
                    assert wire == rp_jobs[uid][track]
                    reasons[track] = c.old.AUTHOR["receipt"](reference / track, wire, service)
                else:
                    path = paths.get((uid, c.ARM, track))
                    if path is None:
                        donor, digest = next((d, h) for u, t, d, h in completion_pin["aliases"]
                                             if (u, t) == (uid, track))
                        path = c.old.stage_file(c.RUN, track, donor, c.ARM, digest)
                    assert c.READ(path.with_name("request.json")) == jobs[uid, c.ARM, track]
                    reasons[track] = c.READ(path.with_name("response.json"))["answer"]
            print(json.dumps(dict(uid=uid, arm=arm, answer=answer, reasons=reasons), ensure_ascii=False))
    return {}


if __name__ == "__main__":
    c.old.main(completion=inspect)

"""Replay a whole-batch schema placement error without generating new answers."""
import argparse
import json
from pathlib import Path

from delivery import compile_delivery
from proposals.qamc_protocol_alignment.sampling import sampling_key
from qamc.bace.runtime import runner_lock
from qamc.common import parse_object, sha
from qamc.transport_helpers import read_reference
import trial_v2 as pilot

ORIGINAL = pilot.PRIVATE
RECOVERY = pilot.RUN / "shape_recovery"
SUMMARY = {"recovered_root": "DEV2", "kind": "same-values field reparenting"}


def observed_packet():
    original_manifest = pilot.read(ORIGINAL / "Actor_MANIFEST.json")
    job, = [item for item in original_manifest["units"]
            if item["unit"]["root_id"] == "DEV2" and item["unit"]["method"] == "ASSEMBLED"]
    folder = pilot.TRANSPORT / "visible" / sampling_key(job["unit"])
    record = pilot.read(folder / "record.json")
    assert record["status"] == "OK" and record["request_sha256"] == sha(job["request"])
    return parse_object(pilot.read(folder / "response.json")["answer"])


def prepare(checkout):
    prompts, inputs, evaluator, _, _ = pilot.load_author(checkout)
    registration = pilot.read(ORIGINAL / "REGISTRATION.json")
    assert sha(prompts) == registration["prompts"] and sha(evaluator) == registration["grades"]
    original = observed_packet()
    changed = 0
    for answer in original["answers"]:
        fields = {"ready_payloads", "continuation"}
        if "answer" not in answer and fields <= answer.keys():
            answer["answer"] = {field: answer.pop(field) for field in sorted(fields)}
            changed += 1
    expected = pilot.case_questions(inputs["DEV2"])
    frontier = pilot.read(ORIGINAL / "FRONTIER.json")["DEV2"]["frontier"]
    normalized, failures = compile_delivery(json.dumps(original, ensure_ascii=False), expected, frontier)
    format_audit = dict(SUMMARY, assigned=len(expected), relocated=changed,
                        usable=len(normalized), changed_content=False, rejected_by_compiler=len(failures))
    pilot.freeze(RECOVERY / "FORMAT.json", format_audit)
    pilot.freeze(RECOVERY / "ANSWERS.json", normalized)
    if not normalized:
        return None, format_audit
    return pilot.public_wire("Grade", "Score the supplied answers using the author rubric.",
                            pilot.grade_prompt(prompts, evaluator["DEV2"], normalized)), format_audit


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run"))
    cli.add_argument("checkout", type=Path)
    args = cli.parse_args()
    with runner_lock(RECOVERY / "runner.lock"):
        wire, format_audit = prepare(args.checkout)
        print(json.dumps(format_audit, indent=2), flush=True)
        if args.action == "freeze" or wire is None:
            return
        original = pilot.read(ORIGINAL / "Grade_MANIFEST.json")
        assert not any(r["unit"]["root_id"] == "DEV2" and r["unit"]["method"] == "ASSEMBLED"
                       for r in original["units"])
        assert (ORIGINAL / "SETTLED.json").exists(), "wait for the original experiment to settle"
        assert pilot.ledger()["requests"] < pilot.REQUEST_CAP
        _, service = read_reference()
        assert service == pilot.read(ORIGINAL / "REGISTRATION.json")["service"]
        pilot.PRIVATE, pilot.TRANSPORT = RECOVERY, RECOVERY / "transport"
        assert not (RECOVERY / "SCORES.json").exists()
        response = pilot.submit("Grade", {("DEV2", "ASSEMBLED"): wire}, service)
        status, answer = response["DEV2", "ASSEMBLED"]
        if status in pilot.ACTIVE:
            return
        scores = {}
        if status == "OK":
            try:
                scores = pilot.parse_grade(answer, pilot.read(RECOVERY / "ANSWERS.json"))
            except ValueError:
                pass
        pilot.freeze(RECOVERY / "SCORES.json", {"status": status, "scores": scores})
        print(json.dumps(pilot.ledger(), indent=2))


if __name__ == "__main__":
    main()

"""Check dispatch on public input fields, then test separate post-route gates."""
from itertools import permutations
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_route as policy


def replay():
    quiet = dict(memory_id="m1", text="I prefer quiet cafes.")
    brief = dict(memory_id="m2", text="The author prefers concise responses.")
    menu = "推荐附近的咖啡馆。"
    letter = "Draft a message about the meeting."
    marked = letter + "\nOnly output the message that would be sent to Alex."
    dispatch = []

    def check(query, records, route, specialist, action, *, facts=(), context=""):
        task = dict(query=query, facts=list(facts), current_context=context)
        result = dict(task=task, records=records, route=policy.route(task),
                      specialist=policy.uses_specialist(task), branch=policy.branch(task, records),
                      action=policy.action(task, records))
        assert (result["route"], result["specialist"], result["action"]) == (route, specialist, action), result
        dispatch.append(result)
        return task

    check("Where should we meet?", [quiet], "advice", False, "compile")
    check(marked, [], "correspondence", False, "keep")
    check(marked, [quiet], "correspondence", False, "edit")
    check(marked, [quiet, brief], "correspondence", False, "edit")
    check("Template. " + marked, [brief], "reusable", False, "keep")
    check("Template. " + marked, [brief], "correspondence", False, "edit", context="Tomorrow")
    check("Draft a message template.", [brief], "reusable", False, "keep")
    check("如何写邮件？", [brief], "advice", True, "keep")
    check(menu, [quiet, brief], "advice", True, "keep")
    check(menu, [quiet], "advice", False, "compile", facts=["Six guests"])
    check(menu, [quiet], "advice", False, "compile", context="Lunch")
    delegation = check(letter, [brief], "advice", False, "check_authority")
    task = check(menu, [quiet], "advice", True, "reconsider")

    cues = [[key for key, _ in policy.author_cues(group)] for group in ([quiet], [quiet, brief])]
    assert cues == [[], ["m2"]]
    style = dict(source="m2", kind="style", evidence=brief["text"], use="shape presentation only")
    commissions = [dict(assignment=delegation, decisions=[
        dict(index=0, kind="style", anchor="message", evidence=links)]) for links in ([], [style])]
    task_only = [policy.veto(plan) for plan in commissions]
    assert task_only == [True, False]
    evidence = dict(source="m1", kind="preference", evidence=quiet["text"], use="rank feasible options")
    plans = [dict(assignment=task, decisions=[
        dict(index=0, kind="choice", anchor="咖啡馆", evidence=links)]) for links in ([], [evidence])]
    attempts = []

    def read():
        attempts.append("read")
        return plans[1]

    orders = {}
    for letters in permutations("ABC"):
        order = "".join(letters)
        packet = policy.replacement("NATIVE_EMPTY", order, [quiet], read)
        orders[order] = packet is not None
    assert [order for order, accepted in orders.items() if accepted] == ["BCA"]
    assert policy.replacement("KEEP", "BCA", [quiet], read) is None
    assert policy.replacement("NATIVE_EMPTY", "BCA", [quiet, brief], read) is None
    assert attempts == ["read"]
    assert policy.replacement("NATIVE_EMPTY", "BCA", [quiet], lambda: plans[0]) is None
    return dict(dispatch=dispatch, brevity_sources=cues, task_only_if_delegated=task_only,
                linked_replacement_by_order=orders)


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))

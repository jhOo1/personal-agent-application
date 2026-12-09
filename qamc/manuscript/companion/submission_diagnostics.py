"""Check the submission's masked advice audit and matched letter controls."""

import json


def verify_diagnostics(tex, reports, experiments):
    result = tex.split(r"\subsection{Main Results}", 1)[1].split(r"\subsection{", 1)[0]
    audit = json.loads((reports / "integrated_fresh_rpeval_v1/BEHAVIOR_REVIEW_AGGREGATE.json").read_bytes())
    consensus = audit["consensus"]
    applicable = consensus["applicable"]
    delivery = consensus["delivery"]
    joint = consensus["joint_delivery_and_preferences"]
    for endpoint in (applicable, delivery, joint):
        assert sum(endpoint["win_loss_tie_unknown"]) == endpoint["assigned"]
        for arm in ("QAMC", "RP"):
            assert endpoint["passes"][arm] + endpoint["unknown"][arm] <= endpoint["assigned"]
    advice_pass = applicable["passes"]["QAMC"]
    joint_pass = joint["passes"]["QAMC"]
    assert delivery["passes"]["QAMC"] == delivery["passes"]["RP"]
    assert applicable["unknown"]["RP"] == joint["unknown"]["RP"] == 0
    evidence = [row for row in audit["agreed_failures_by_writer_guidance"] if row["arm"] == "QAMC"]
    support = [row for row in evidence if row["role"] == "support"]
    drive = [row for row in evidence if row["role"] == "drive"]
    assert sum(row["count"] for row in support) == 3
    assert all(not row["verbatim_visible"] and row["writer_role"] == "none" for row in support)
    assert sum(row["count"] for row in drive) == 5
    assert all(row["verbatim_visible"] and row["writer_role"] == "C" for row in drive)
    same, assigned = audit["agreement"]["exact_preference"]

    letters = json.loads((experiments / "benchpres_core_reference_replay_v1/RESULT.json").read_bytes())
    rp = letters["models"]["RPR_PAPER_FULL"]["all"]
    selectivity = letters["models"]["PAPER_SELECTIVITY"]["all"]
    for comparison in (rp, selectivity):
        transitions = comparison["joint_differences"]
        assert sum(transitions.values()) == comparison["common"]
        assert (comparison["qamc"]["joint"] - comparison["other"]["joint"]
                == transitions.get("1", 0) - transitions.get("-1", 0))

    claims = [
        f"QAMC implements {advice_pass}--{advice_pass + applicable['unknown']['QAMC']} "
        f"of the {applicable['assigned']} applicable preferences and RP implements {applicable['passes']['RP']}.",
        f"Both complete {delivery['passes']['QAMC']}/{delivery['assigned']} tasks",
        f"on {joint_pass}--{joint_pass + joint['unknown']['QAMC']} versus "
        f"{joint['passes']['RP']} of {joint['assigned']} tasks",
        "All three agreed Support omissions occurred without the relevant record in the writer input.",
        "All five agreed Drive violations occurred with the record and its Drive instruction present",
        f"Against transferred RP-Reasoner, QAMC passes {rp['qamc']['joint']} versus {rp['other']['joint']} "
        f"of {rp['common']} matched first draws.",
        f"Against the BenchPreS authors' Selectivity prompt, it passes {selectivity['qamc']['joint']} "
        f"versus {selectivity['other']['joint']} of {selectivity['common']}",
    ]
    for claim in claims:
        if result.count(claim) != 1:
            raise ValueError("Submission diagnostic does not match the bundled evidence: " + claim)
    if tex.count(f"agreed on {same} of {assigned} position judgments") != 1:
        raise ValueError("Submission assessor agreement differs from the bundled audit")
    return len(claims) + 1

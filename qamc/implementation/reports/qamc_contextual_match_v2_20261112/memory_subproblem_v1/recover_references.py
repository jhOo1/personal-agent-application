"""Find exact archived Figure 14 comparison requests for missing endpoint grades."""
import argparse
import json
from pathlib import Path

from solve import BASE, HERE, FIGURE, PRIVATE, prepare, q, shared


def recover(asset):
    plan, judge = prepare(asset)
    assert plan == q.read(PRIVATE / "PLAN.json")
    cards = plan["cards"]
    endpoints = {r["uid"]:r for r in q.read(BASE/"ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"]
                 if r["uid"] in cards}
    full = {r["uid"]:r for r in q.read(BASE/"rpeval_formal_multi_coverage_v1/RESULT_ROWS.json")
            if r["uid"] in cards and r["method"] == "RPR_PAPER_FULL"}
    wires, queries = {}, {}
    for uid,c in cards.items():
        ep = endpoints[uid]
        for m,score in c["old"].items():
            if score.get("figure") is not None:
                continue
            answer = full[uid]["answer"] if m == "RPR_PAPER_FULL" else (
                c["inputs"]["base_answer"] if m == "IPE_C" else ep["no_history_state"]["answer"])
            assert q.sha(answer) == score["answer_sha256"]
            request = judge(uid, answer, FIGURE)
            digest = q.sha(request)
            wires[digest] = request
            queries[uid,m] = digest
    archive, scanned = shared["archive"]["historical"](wires, plan["service"])
    recovered = {}
    for (uid, method), digest in queries.items():
        for row in archive.get(digest, ()):
            if row["status"] != "OK" or not row.get("answer"):
                continue
            score = q.links["score"](row, cards[uid]["positions"], FIGURE)
            if score["status"] == "OK":
                recovered.setdefault(uid, {})[method] = score["matched"]
                break
    return dict(recovered=recovered, missing_logical_grades=len(queries), exact_wires=len(wires),
                exact_seen=len(archive), journal_files_scanned=scanned, new_calls=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("appendix", type=Path)
    opts = cli.parse_args()
    result = recover(opts.appendix.read_bytes())
    (HERE/"REFERENCE_AUDIT.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result))

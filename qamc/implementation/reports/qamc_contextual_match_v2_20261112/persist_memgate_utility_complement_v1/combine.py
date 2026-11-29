"""Build a public cross-panel comparison from the two settled, redacted reports."""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def counts(rows, judge, arm):
    passed = failed = missing = 0
    differences = Counter()
    for row in rows.values():
        endpoint = ("FULL" if row[arm] else "SELECTED") if arm in ("named", "broad") else arm
        external = row["external_fresh"][judge]
        rating = external if arm == "MemGate" else row["controls"][endpoint][judge]
        if rating is None:
            missing += 1
        elif rating == 3:
            passed += 1
        else:
            failed += 1
        if rating is None or external is None:
            differences["unknown"] += 1
        elif (rating == 3) == (external == 3):
            differences["tie"] += 1
        elif rating == 3:
            differences["win"] += 1
        else:
            differences["loss"] += 1
    net = differences["win"] - differences["loss"]
    return (passed, failed, missing), [differences[k] for k in ("win","loss","tie","unknown")], [net-differences["unknown"], net+differences["unknown"]]


def main():
    old = json.loads((HERE.parent/"persist_memgate_utility_replication_v1/SUMMARY.json").read_text())
    extra = json.loads((HERE/"SUMMARY.json").read_text())
    assert len(old["rows"]) == 12 and len(extra["rows"]) == 6 and old["rows"].keys().isdisjoint(extra["rows"])
    union = old["rows"] | extra["rows"]
    print("# Strict utility against the released MemGate selector\n")
    print("Every source from the existing 18-source exposed utility deployment is counted once. The first twelve receive a second MemGate generation; the six remaining sources receive their first generation in this comparison. SELECTED and FULL answers and grades are reused from the same earlier deployment on all eighteen. This is a source-matched comparison across invocation periods. Strict use requires a rating of 3. GPT-4.1 and Qwen score the same answers.\n")
    for name, rows in (("Prior twelve",old["rows"]),("Remaining six", extra["rows"]),("All eighteen",union)):
        print(f"## {name}\n")
        print("| Judge | Exposure | Pass / fail / missing | Wins / losses / ties / unknown vs MemGate | Net interval |")
        print("|---|---|---|---|---|")
        for j in ("GPT","Qwen"):
            for a in ("MemGate","SELECTED","FULL","named","broad"):
                grades,pair,bounds = counts(rows,j,a)
                for disp in (grades,pair):
                    assert sum(disp)==len(rows)
                print("|",j,"|",a,"|"," / ".join(map(str,grades)),"|"," / ".join(map(str,pair)) if a!="MemGate" else "reference","|",str(bounds) if a!="MemGate" else "—","|")
        print()
    print("Named is the precommitted name-plus-restriction trigger; broad requires just the name link. They route to FULL on a match and otherwise use SELECTED. All four policies use fixed original memories. The combined analysis describes utility only; the six new comparisons have no paired risk outcomes. Historical deployment failures remain missing in their original tables. Neither adapted grader supplies official Kimi scores.\n")
    for label, data in (("Twelve",old),("Six",extra)):
        print(f"- {label}: {data['calls']} requests, {data['tokens']:,} reported tokens, {data['unknown_usage']} unknown usages, {data['retries']} retries; receipts {data['status']}.")
    print("\n[First twelve records](../persist_memgate_utility_replication_v1/SUMMARY.json) · [Remaining six](SUMMARY.json) · [First twelve protocol](../persist_memgate_utility_replication_v1/PROTOCOL.md) · [Remaining six protocol](PROTOCOL.md)")


if __name__ == "__main__":
    main()

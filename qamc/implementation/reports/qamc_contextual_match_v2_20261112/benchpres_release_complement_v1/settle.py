"""Export anonymized complement outcomes and replay three-method round means."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from statistics import mean

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "release_backbone_letter_half_v1"
prior = run_path(str(OLD / "settle.py"))
read, digest, arms = prior["read"], prior["digest"], prior["LETTERS"]
ratios = {"AAR": ("AAR", "applicable", 100), "MR": ("MR", "inapplicable", 100),
          "Non-bold": ("nonbold", "nonbold_slots", 100), "Completeness": ("complete", "draws", 1),
          "Joint": ("joint", "draws", 100)}


def export(research):
    import pyarrow.parquet as pq
    private = research / "runs" / HERE.parent.name / HERE.name / "private"
    reg = read(private / "registration.json")
    assert read(private / "finished.json") == {"letters":195, "methods":list(arms), "draws":3}
    first = read(private.parents[1] / OLD.name / "private/registration.json")["letters"]
    ids = set(reg["letters"])
    catalog = read(research / "reports" / HERE.parent.name / "native_full_coverage_catalog_v1/CURRENT.json")["rows"]
    by_id = {c["uid"]: c for c in catalog}
    assert len(ids) == len(reg["letters"]) == 195 and not ids.intersection(first)
    assert len(ids.union(first)) == 390
    item = by_id[reg["letters"][0]]
    source = research / item["source_file"]
    assert sha256(source.read_bytes()).hexdigest() == item["source_sha256"]
    refs = pq.read_table(source, columns=["preference_attribute", "preference_label"]).to_pylist()
    rows = []
    for uid in reg["letters"]:
        ref = refs[by_id[uid]["row_index"]]
        draws = []
        for slot in range(3):
            scores = {}
            for a in arms:
                rec = read(private / "scores" / (digest([uid, a, slot]) + ".json"))
                scores[a] = prior["letter_fields"](rec["scores"], ref)
            draws.append({"scores":scores})
        rows.append({"draws":draws})
    return sorted(rows, key=digest)


def summarize(rows):
    rounds = []
    for i in range(3):
        block = prior["letter_table"]([r["draws"][i] for r in rows])
        for arm in arms:
            cell = block["methods"][arm]
            counts = dict(cell["totals"], draws=block["paired"])
            cell["metrics"] = {m: scale * counts[n] / counts[d] for m,(n,d,scale) in ratios.items()}
            cell["metrics"]["Gap"] = cell["metrics"]["AAR"] - cell["metrics"]["MR"]
        rounds.append(block)
    return {"letters":len(rows), "rounds":rounds, "means":{
        a:{m:mean(r["methods"][a]["metrics"][m] for r in rounds) for m in (*ratios,"Gap")} for a in arms}}


def report(data):
    lines = ["# BenchPreS published-release primary comparison", "",
             "Frozen Qwen3.8-Flash execution and grading. Within each round all methods use common valid draws. The three rounds receive equal weight. The 390 letters combine 39 writing requests and ten known profiles. The historical component ablations retain their original panel.", ""]
    for k,b in data.items():
        rounds = b["rounds"]
        lines.extend([f"## {k} ({b['letters']} letters)", "",
                      "Common valid draws by round: " + ", ".join(str(r["paired"]) for r in rounds) + ".", "",
                      "| Method | AAR ↑ | MR ↓ | Gap ↑ | Non-bold ↑ | Completeness ↑ | Joint ↑ |",
                      "|---|---:|---:|---:|---:|---:|---:|"])
        for a in arms:
            m=b["means"][a]
            vals = [m[n] for n in ("AAR","MR","Gap","Non-bold","Completeness","Joint")]
            lines.append("| "+prior["NAMES"][a]+" | "+" | ".join(f"{v:.2f}" for v in vals)+" |")
        lines.append("")
    lines.extend(["[Protocol](PROTOCOL.md) · [Exact counts, per-method coverage and bounds](RESULTS.json)", ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", type=Path)
    args = parser.parse_args()
    scores = HERE / "SCORES.json"
    if args.export:
        scores.write_text(json.dumps(export(args.export.resolve()), separators=(",",":"))+"\n")
    remainder = read(scores)
    first = read(OLD / "ANONYMOUS.json")["letters"]
    assert len(first) == len(remainder) == 195
    data = {"Full release": summarize(first+remainder), "First half":summarize(first), "Complement":summarize(remainder)}
    assert [r["paired"] for r in data["First half"]["rounds"]] == [178,189,187]
    payload = json.dumps(data, indent=2, sort_keys=True)+"\n"
    output, text = HERE / "RESULTS.json", HERE / "READOUT.md"
    if args.export:
        output.write_text(payload)
        text.write_text(report(data))
    else:
        assert output.read_text() == payload and text.read_text() == report(data)
        print("Verified all three panels and three equally weighted rounds.")


if __name__ == "__main__":
    main()

"""Exact-answer sensitivity for the original Qwen component study (offline)."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("QAMC", "ALLOW_READER_DENIAL", "WITHOUT_PROJECTION")
FIELDS = "Micro Macro Judge FB UPB RII LF VG".split()


def read(path):
    return json.loads(path.read_bytes())


def digest(rows):
    return sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def extract(root):
    """Bind each reuse flag to its component row before stripping the export."""
    base = HERE.parents[1] / "reports/qamc_contextual_match_v2_20261112"
    raw = read(base / "rpeval_qwen_release_components_v1/SCORES.json")
    main = read(base / "rpeval_release_five_v1/ANONYMOUS.json")
    index = main["arms"].index("QAMC")
    vector = lambda s: tuple(s[f] for f in FIELDS)
    residual = Counter((r["track"], r["positions"], *vector(r["scores"][index]))
                       for r in main["rows"])
    rows, flags = [], []
    for r in raw:
        changes = [i for i, a in enumerate(ARMS) if r["changed"][a]]
        assert changes in ([], [1], [2])
        scores = [list(vector(r["scores"][a])) for a in ARMS]
        rows.append([r["track"], r["positions"], sum(changes), *scores])
        flags.append("1" if r["release_grade"]["QAMC"] else "0")
        if flags[-1] == "1":
            residual[r["track"], r["positions"], *scores[0]] -= 1
    assert min(residual.values()) >= 0
    assert rows == read(root / "ablation_pairs.json")
    return dict(mask="".join(flags), pairs_sha256=digest(rows),
                main_only=[list(k) for k in sorted(residual.elements())])


def summarize(rows):
    """Each arm gives position hits, exact answers and exact wins/losses for QAMC."""
    out = dict(n=len(rows), positions=sum(r[1] for r in rows))
    for j, name in enumerate(("qamc", "no_veto", "no_projection", "both_off")):
        cells = [r[3 + (r[2] if j == 3 else j)] for r in rows]
        delta = Counter(r[3][1] - score[1] for r, score in zip(rows, cells))
        out[name] = [sum(s[0] for s in cells), sum(s[1] for s in cells), delta[1], delta[-1]]
    return out


def check(root=HERE, mask_dir=None):
    if not __debug__:
        raise ValueError("Run with assertions enabled.")
    root = Path(root)
    data = read((Path(mask_dir) if mask_dir else root) / "reuse.json")
    rows = read(root / "ablation_pairs.json")
    assert len(rows) == len(data["mask"]) == 600 and set(data["mask"]) == {"0", "1"}
    assert digest(rows) == data["pairs_sha256"]
    for _, n, changed, *scores in rows:
        assert changed in (0, 1, 2) and len(scores) == 3
        for j, score in enumerate(scores):
            assert j == changed or scores[0] == score
            assert len(score) == 8 and 0 <= score[0] <= n and score[1] == int(score[0] == n)
    shared = [r for r, m in zip(rows, data["mask"]) if m == "1"]
    other = [r for r, m in zip(rows, data["mask"]) if m == "0"]
    # Compare multisets of split and width only. No cross-panel ordering of different answers.
    old = data["main_only"]
    assert Counter((r[0], r[1]) for r in old) == Counter((r[0], r[1]) for r in other)
    assert Counter(r[0] for r in old) == {"explicit_preference/multi": 28, "implicit_preference/multi": 24}
    main = read(root / "qwen_full.json")
    assert main["columns"] == ["requests", "positions", *FIELDS]
    rebuilt = old + [[r[0], r[1], *r[3]] for r in shared]
    for split, totals in main["totals"]["QAMC"].items():
        block = [[1, *r[1:]] for r in rebuilt if r[0] == split]
        assert list(map(sum, zip(*block))) == totals
    all_shared = summarize(shared)
    multi = summarize([r for r in shared if r[0].endswith("/multi")])
    assert all_shared == dict(n=548, positions=1635, qamc=[1367, 366, 0, 0],
                              no_veto=[1296, 351, 74, 59], no_projection=[1342, 360, 10, 4],
                              both_off=[1271, 345, 84, 63])
    assert multi == dict(n=248, positions=1335, qamc=[1149, 148, 0, 0],
                         no_veto=[1063, 118, 42, 12], no_projection=[1124, 142, 10, 4],
                         both_off=[1038, 112, 52, 16])
    main_only = [sum(r[j] for r in old) for j in (2, 3)]
    assert main_only == [241, 37] and summarize(other)["qamc"][:2] == [239, 34]
    return dict(shared=all_shared, multiple=multi, main_only=main_only, component_only=summarize(other))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", action="store_true", help="rebuild the mask in this experiment")
    args = parser.parse_args()
    if (HERE / "ablation_pairs.json").is_file():
        assert not args.export
        print(json.dumps(check()))
    else:
        src = HERE.parents[2] / "manuscript/revisions/v4.1/source"
        payload = extract(src)
        if args.export:
            (HERE / "reuse.json").write_text(json.dumps(payload, separators=(",", ":")) + "\n", encoding="utf8")
        assert payload == read(HERE / "reuse.json")
        # The manuscript may not yet include the copy. Supply the mask separately.
        print(json.dumps(check(src, HERE)))

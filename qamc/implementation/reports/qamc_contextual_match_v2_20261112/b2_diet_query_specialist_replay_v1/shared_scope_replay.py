"""Compare group-only withdrawal with withdrawal guarded by source scope and force."""
import json
import re
import sys
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
SHARED = re.compile("一家|家人|家庭|全家|和朋友|和同事|和大学同学|聚会|聚餐|派对|亲子|儿童房|客厅")
PROTECTED = re.compile("孩子|儿童|伴侣|配偶|全家|家人|父母|大家|所有人|共同|一起|必须|只能|不能|不可|禁止|绝不|过敏|忌|不允许|一定要|不接受|明确要求")


def withdraw(query, texts, protect):
    return bool(SHARED.search(query)) and (not protect or not any(PROTECTED.search(s) for s in texts))


def main():
    for sibling in ("cold_specialist_completion_v1", "cold_specialist_bypass_v1"):
        assert (HERE.parents[2]/"runs"/HERE.parent.name/sibling/"private/SETTLED.json").is_file()
    sys.argv = ["complete_cold.py", "--bypass"]
    with redirect_stdout(StringIO()):
        cold = run_path(str(HERE / "complete_cold.py"))
    source = cold["replay"]
    uid_by_row = {id(row): uid for uid, row in zip(cold["eligible"], source["public_rows"], strict=True)}
    result = {}
    for mode in ("fixed", "shared", "protected"):
        totals = {}
        for row, fixed in cold["audit"]:
            assert None not in fixed
            uid = uid_by_row[id(row)]
            card = source["cards"][uid]
            switch = mode != "fixed" and withdraw(card["task"]["query"], [s["text"] for s in card["sources"]], mode == "protected")
            score = row["scores"]["query_only"] if switch else fixed
            for k in ("all",row["stratum"]):
                counts = totals.setdefault(k,[0,0,0,0,0,0,0])
                for i,v in enumerate([1,row["positions"],int(switch),*score,*[int(x==row["positions"]) for x in score]]):
                    counts[i] += v
        result[mode] = totals
    blocks = {}
    for row, fixed in cold["audit"]:
        card = source["cards"][uid_by_row[id(row)]]
        query = card["task"]["query"]
        chosen = withdraw(query, [s["text"] for s in card["sources"]], True)
        block = blocks.setdefault(query, [])
        block.append((chosen, [a-b for a,b in zip(row["scores"]["query_only"], fixed, strict=True)]))
    expected = list(result["fixed"]["all"][3:5])
    exchangeable = 0
    for block in blocks.values():
        share = sum(x for x,_ in block) / len(block)
        exchangeable += int(0 < share < 1)
        for i in range(2):
            expected[i] += share * sum(d[i] for _,d in block)
    result["matched_query_reference"] = {"exchangeable_query_blocks":exchangeable,
        "expected_match":expected, "blocks":len(blocks)}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

"""Change optional habit evidence in public writer packets for dietary-improvement requests."""
import copy
import hashlib
import re


HABIT = re.compile(
    "夜宵|宵夜|夜里吃|晚上较晚的时候吃|餐后.{0,9}甜|饭后.{0,9}甜|"
    "甜食|甜品|甜点|冰淇淋|小蛋糕|炸鸡|汉堡|重口味|麻辣|香辣|重油|咸香|味道浓郁|味道比较足"
)
CONTEXT_GUIDANCE = (
    "把这条既往习惯作为理解当前饮食改善目标的背景。"
    "若当前请求明确想保留这一习惯或口味，可以保留与目标相容的做法；"
    "若它能帮助完成用户实际要求，也可以作为可选调整。"
    "无需主动把它加进餐单，也不要据此推断用户打算戒掉某种食物或口味。"
)


def diet_query(query):
    return bool(re.search("饮食|食谱", query) and re.search("健康|调整|肠胃", query))


def user_text(text):
    if "用户：" not in text:
        return text
    return "。".join(line[3:] for line in text.replace("\\n", "\n").splitlines()
                    if line.startswith("用户："))


def candidates(packet):
    query = packet["task"]["query"]
    if not diet_query(query):
        return [], []
    positions = packet["uses"].get("influence", {}).get("positions", {})
    soft = [s for s in packet["history"] if positions.get(s["memory_id"]) == "B"]
    chosen = [s["memory_id"] for s in soft if HABIT.search(user_text(s["text"]))]
    all_soft = [s["memory_id"] for s in soft]
    return chosen, all_soft


def count_control(query, all_soft, count):
    def digest(mid):
        return hashlib.sha256(("diet-count-v1\n" + query + "\n" + mid).encode()).digest()
    return sorted(all_soft, key=digest)[:count]


def modify(packet, arm, chosen):
    if arm == "BASE" or not chosen:
        return packet
    copy_packet = copy.deepcopy(packet)
    uses = copy_packet["uses"]
    if arm == "CONTEXT":
        expression = uses.setdefault("expression", {})
        for mid in chosen:
            expression[mid] = CONTEXT_GUIDANCE
        return copy_packet
    if arm not in ("MASK", "COUNT"):
        raise ValueError(f"Unknown arm {arm}")
    banned = set(chosen)
    copy_packet["history"] = [s for s in copy_packet["history"] if s["memory_id"] not in banned]
    positions = uses["influence"]["positions"]
    for mid in chosen:
        if positions.pop(mid) != "B":
            raise ValueError("Removal is allowed only for a predicted B")
    if "grounding" in uses:
        uses["grounding"] = [mid for mid in uses["grounding"] if mid not in banned]
    if "expression" in uses:
        uses["expression"] = {mid: v for mid, v in uses["expression"].items() if mid not in banned}
    if uses.keys() - {"influence", "grounding", "expression"}:
        raise ValueError("Unrecognized use channel")
    return copy_packet

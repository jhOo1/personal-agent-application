"""A correspondence candidate using the task planner's declared deliverable."""
import re

LETTER = re.compile(r"\b(?:e-?mail|letter|message|reply|invitation|correspondence)\b|邮件|短信|回信|邀请函|申请信|申诉信", re.I)
META = re.compile(r"\b(?:checklist|analysis|summary|critique|explanation|advice|outline|tips)\b|清单|摘要|分析|点评", re.I)

def choose(query, plan, fallback):
    deliverable = (plan or {}).get("deliverable", "").strip()
    if not deliverable:
        return fallback(query)
    # Read the first clause describing the product. Later clauses may discuss its subject.
    head = re.split(r"[.!?。！？;；\n]", deliverable, maxsplit=1)[0]
    product = LETTER.search(head)
    meta = META.search(head)
    return bool(product and (not meta or product.start() < meta.start()))

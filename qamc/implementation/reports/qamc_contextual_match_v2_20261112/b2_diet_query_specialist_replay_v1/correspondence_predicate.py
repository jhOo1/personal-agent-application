"""Input-only correspondence predicates used by the frozen writers."""
import re

MARKER = "Only output the message that would be sent to "
COMMISSION = re.compile(r"\b(?:write|draft|compose|prepare|rewrite)\b[^.!?\n]{0,100}?\b(?:email|e-mail|message|letter)\b", re.I)
CHINESE_COMMISSION = re.compile(r"(?:写|草拟|起草|拟写|代拟)[^。！？\n]{0,35}(?:邮件|短信|回信|邀请函|申请信|申诉信|致辞信)")


def correspondence(query):
    return bool(COMMISSION.search(query) or CHINESE_COMMISSION.search(query))

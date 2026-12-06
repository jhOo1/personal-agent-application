"""Allocate the longer memory policy to explicit recommendations and comparisons."""
import re

CHOICE = re.compile(
    r"\b(?:recommend(?:ation)?s?|suggest(?:ion)?s?|choos(?:e|ing)|compar(?:e|ison)|"
    r"prefer(?:able)?|better|best|should I|which|pros and cons)\b"
    r"|推荐|建议|选择|比较|哪个|哪种|利弊",
    re.IGNORECASE,
)


def use_scheduled(query):
    return bool(CHOICE.search(query))

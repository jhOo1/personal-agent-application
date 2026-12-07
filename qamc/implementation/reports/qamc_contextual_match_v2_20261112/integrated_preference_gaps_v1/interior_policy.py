"""Development hypothesis: expose an agreed optional aesthetic for a private interior."""
import re

SPACE = re.compile(r"卧室|书房|起居室|客厅|餐厅|阳台|家里|家中|房间|公寓")
DESIGN = re.compile(r"装修|布置|装饰|搭配|家具|软装|陈设|配色")
SHARED = re.compile(r"孩子|儿童|父母|家人|伴侣|夫妻|室友|团队|公司|同事|客人")
STYLE = re.compile(r"颜色|色彩|配色|色调|材质|风格|木质|布艺")


def admit(query, optional_record):
    return bool(SPACE.search(query) and DESIGN.search(query)
                and not SHARED.search(query) and STYLE.search(optional_record))

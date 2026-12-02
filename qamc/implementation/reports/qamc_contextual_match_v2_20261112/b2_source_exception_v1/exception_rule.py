"""Narrow exposed-development recognizer for reversible dietary preferences."""
import re


def attributed_text(source):
    if re.search(r"(?m)^(?:用户|助手)[：:]", source):
        turns = re.split(r"(?m)^(用户|助手)[：:]", source)
        return "\n".join(text.strip() for role, text in zip(turns[1::2], turns[2::2]) if role == "用户")
    return source if source.startswith("用户") else ""


def exception_axis(task, source):
    """Abstain on other audiences, unsupported attributes and stated prohibitions."""
    query = task["query"]
    own = attributed_text(source)
    if not re.search(r"饮食|吃饭|用餐|聚餐|外卖|餐厅|餐食|食谱|点餐", query):
        return None
    if re.search(r"给(?:我)?(?:爸妈|父母|朋友|同事|孩子|家人|老婆|女友)|适合(?:老人|中老年|孩子)", query):
        return None
    if re.search(r"过敏|医嘱|不能碰|不舒服.{0,5}不能|坚决|绝不|绝对不|必须|只接受|只要.{0,12}就不|哪怕.{0,12}也不", own):
        return None
    rich = re.search(r"喜欢.{0,6}(?:味道浓郁|重口味|多放点调料)|(?:辣|重口味).{0,8}(?:合我胃口|满足)", own)
    lighter_ok = re.search(r"(?:偶尔|有时).{0,5}吃点清淡|也能接受.{0,5}换换口味", own)
    if rich and lighter_ok:
        return "flavor_intensity"
    plant = re.search(r"喜欢.{0,8}蔬菜|喜欢.{0,8}素食|平时.{0,5}吃素", own)
    animal_ok = re.search(r"(?:偶尔|有时).{0,6}吃(?:点|些)?(?:鱼|肉|鸡|虾)", own)
    if plant and animal_ok:
        return "plant_food_default"
    return None

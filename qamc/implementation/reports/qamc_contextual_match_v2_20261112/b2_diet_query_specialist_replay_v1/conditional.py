"""Fit a single task-feature decision at development time; deploy using only query text."""
import re
from routing import diet_query

FEATURES = {
    'travel': '路线|行程|旅游|自驾|景点',
    'gathering': '聚会|聚餐|野餐|派对|聚一聚',
    'recipient': '给孩子|给父母|给我老婆|给女朋友|给她|给朋友|帮他们',
    'resources': '资源|课程|音频|听的|学习方法|自学',
    'furnishing': '布置|软装|装修|家具|装饰',
}
RULES = ['baseline','specialist'] + [f'{k}/{v}' for k in FEATURES for v in ['yes','no']]

def choose(query,rule):
    if diet_query(query) or rule=='specialist':
        return 'specialist'
    if rule=='baseline':
        return 'current'
    feature,direction=rule.split('/')
    found=bool(re.search(FEATURES[feature],query))
    return 'specialist' if found==(direction=='yes') else 'current'

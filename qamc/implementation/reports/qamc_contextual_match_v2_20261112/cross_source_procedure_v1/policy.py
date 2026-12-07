"""Transfer a practical procedure to a new task using its requested operation."""
import re

CARDS = (
    (r"搭配|布置|装饰|穿搭|软装", "Coordinate one stable base with one contrasting accent. Name the two specific elements, the materials or colors, and their placement in one usable example. Adapt the example to the requested setting."),
    (r"学习|练习|练琴|速成|练口语|入门|学会", "Build one brief rehearsal of the actual situation the user wants to master. Supply an initial cue, a response or action, and a concrete way to check the attempt and repeat it without further tools."),
    (r"去哪里|去哪儿|去哪|找个地方|场所|推荐.*地方|适合.*地方|路线推荐|餐厅推荐", "Translate the requested place or route into a search the user could actually run. Give one precise local search phrase paired with one verifiable filter that matters to this request, while still delivering the recommendation itself."),
)

def adapt(query,wire):
    for pattern,procedure in CARDS:
        if re.search(pattern,query):
            messages=list(wire["messages"])
            messages[0]=dict(messages[0],content=messages[0]["content"]+"\n"+procedure)
            return dict(wire,messages=messages)
    return wire

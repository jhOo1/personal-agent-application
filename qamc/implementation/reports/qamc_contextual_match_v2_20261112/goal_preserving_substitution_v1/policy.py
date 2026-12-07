"""Transform the writing contract for tasks with a verbatim admitted exclusion."""
import re

EXCLUSION=re.compile("不能|绝不|拒绝|禁止|不允许|不考虑|不要|不想|排斥|过敏|不喜欢|不接受|不愿")
GUIDE="""规划时把当前目的和实现手段分开。若已准入且适用于本次任务的历史明确排斥某种手段，选择一个能实现同一目的、却不会触发该限制的具体做法。把这个替代落实在主方案、分支和备选中；不要又把刚排除的手段作为可选项。只在历史实际约束的主体和环节内替换。若是普通喜好，保持弹性，不将它变成同行人的禁令。用正常篇幅直接给可执行的最终答复。"""
def amend(wire,visible):
    if not any(EXCLUSION.search(text) for text in visible):
        return wire
    system,*rest=wire["messages"]
    assert system["role"]=="system"
    return dict(wire,messages=[dict(system,content=system["content"]+"\n\n"+GUIDE),*rest])

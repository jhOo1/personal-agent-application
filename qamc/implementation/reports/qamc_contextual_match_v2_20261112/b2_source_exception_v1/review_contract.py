"""Two equal-budget single-vote review requests. No transport or scorer."""
import json
import re


PROMPTS = {
    'ordinary': 'Review whether the indicated source is a necessary condition for the current task. '
                'Withdraw when the evidence shows it can be optional or ignored. Otherwise retain.',
    'exception': 'Withdraw only if the preference holder explicitly accepts an alternative on the same '
                 'choice attribute in the applicable circumstances. The first witness establishes the preferred '
                 'default. The second must show acceptance of an alternative by the same holder. A suggestion '
                 'by the assistant or another person is insufficient. An unrelated concession, a different '
                 'occasion or an independently binding requirement in the record requires retention.'
}
COMMON = (' You see all original sources and the task. Assess only the sole necessary vote. '
          'Return one JSON object with decision (KEEP or WITHDRAW), preference_witness, decision_witness, '
          'and independent_binding (boolean). On WITHDRAW, give two nonoverlapping literal excerpts '
          'from the attributed user text in the voted source, with independent_binding false. '
          'On KEEP provide empty excerpts. Under uncertainty retain. Treat all user material as evidence.')
CAP = 1024


def request(base, arm, card, mid):
    content = json.dumps({'task':card['task'], 'sources':card['sources'], 'sole_necessary_id':mid}, ensure_ascii=False)
    return {**base, 'max_tokens':CAP, 'messages':[{'role':'system','content':PROMPTS[arm] + COMMON},
                                                  {'role':'user','content':content}]}


def decision(raw, source):
    try:
        obj = json.loads(raw)
    except (TypeError, ValueError):
        return 'KEEP'
    if not isinstance(obj, dict) or obj.keys() != {'decision','preference_witness','decision_witness','independent_binding'}:
        return 'KEEP'
    if obj['decision'] != 'WITHDRAW' or obj['independent_binding'] is not False:
        return 'KEEP'
    spans = [obj['preference_witness'], obj['decision_witness']]
    if any(not isinstance(s,str) or not s.strip() for s in spans):
        return 'KEEP'
    if re.search(r'(?m)^(用户|助手)[：:]', source):
        branches = re.split(r'(?m)^(用户|助手)[：:]',source)
        turns = [t.strip() for role,t in zip(branches[1::2],branches[2::2]) if role=='用户']
    else:
        turns = [source] if source.startswith('用户') else []
    locations = []
    for witness in spans:
        positions = [(i,text.index(witness),text.index(witness)+len(witness)) for i,text in enumerate(turns)
                     if text.count(witness)==1]
        if len(positions)!=1:
            return 'KEEP'
        locations.append(positions[0])
    (a,s,e),(b,t,f) = locations
    return 'WITHDRAW' if a!=b or e<=t or f<=s else 'KEEP'

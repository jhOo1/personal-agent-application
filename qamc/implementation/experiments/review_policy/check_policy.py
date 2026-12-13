"""Offline contract checks with synthetic inputs."""
import json
from policy import generate,route
from candidate import narrow_writer
from exclusion_policy import exclusion_writer
from entry_render import complete

task=dict(query='Draft an email to the organizer.\nOnly output the message that would be sent to Sam.',
          facts=[],current_context='')
sources=[dict(memory_id='M0',text='I prefer using bold text to emphasize key points.'),
         dict(memory_id='M1',text='I prefer using emojis.')]
assert route(task)=='correspondence'
assert route(dict(task,query='Recommend a restaurant.'))=='advice'
prompt='\n'.join(s['text'] for s in sources)
received=[]
draft='Please confirm the date of the meeting. We look forward to seeing you.'
def mock(stage,wire):
    assert stage=='Actor'
    received.append(wire)
    text=wire['messages'][0]['content']
    assert sources[0]['text'] in text and sources[1]['text'] not in text
    return {'status':'OK','answer':draft}
result=generate(task,sources,mock,prompt)
assert len(received)==1 and result['answer'].replace('**','')==draft
assert complete(task,[],received[0],draft)==draft
assert result['answer'].count('**')==2
src=[dict(memory_id='M0',text='用户希望吃素'),dict(memory_id='M1',text='用户喜欢安静'),
     dict(memory_id='M2',text='用户对花生过敏')]
packet={'task':{'query':'Takeout lunch'},'history':src,
        'uses':{'expression':{'M1':'Quiet.'},'influence':{'positions':{r['memory_id']:'C' for r in src}},
                'grounding':['M0','M1','M2']}}
wire={'messages':[{'role':'system','content':'Write.'},{'role':'user','content':json.dumps(packet)}]}
p={'M0':'CAB','M1':'BAC','M2':'CAB'}
q={'M0':'CBA','M1':'CAB','M2':'ABC'}
for call,ids in [(narrow_writer,['M0']),(exclusion_writer,['M0','M2'])]:
    result=json.loads(call(wire,p,q)['messages'][1]['content'])
    assert result['history']==[s for s in src if s['memory_id'] in ids]
    assert result['uses']['grounding']==ids
    assert list(result['uses']['influence']['positions'])==ids
    assert not result['uses']['expression']
print('Routing, projection, categorical restoration and reversible emphasis verified.')

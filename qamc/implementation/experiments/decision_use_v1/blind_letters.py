"""Build private offline human review forms, never a synthetic human score.

Sample all discordant grader labels plus 166 of 614 agreements. Keep grader
outputs, methods, stratum and answer keys outside the blinded material.
For whole-panel estimates weight sampled agreements by 614/166.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from random import Random
import json

from ds_writer_inputs import configure
from letter_joint_audit import collect, NAME, read

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';script-src 'unsafe-inline';connect-src 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Letter review · __ID__</title>
<style>
body{max-width:1060px;margin:24px auto;padding:0 18px;color:#203244;font:16px/1.5 system-ui;background:#f3f5f6}
nav{position:sticky;top:0;background:#f3f5f6;padding:10px 0;display:flex;flex-wrap:wrap;gap:8px;align-items:center}
button,select,input{font:inherit;padding:7px;border:1px solid #bccad2;border-radius:6px;background:white}
button{cursor:pointer;color:#185763}button:hover{background:#dcefee}#save{background:#105c61;color:white}
h2{font-size:17px;margin:0 0 10px;color:#105c61}article{padding:18px;background:white;margin:12px 0;border-radius:8px}
p{white-space:pre-wrap;overflow-wrap:anywhere;margin:8px 0}.row{display:flex;gap:12px;justify-content:space-between;align-items:center;padding:10px 0;border-top:1px solid #dde3e7}
#pos{width:4.5em}#note{box-sizing:border-box;width:100%}small{color:#405367}
</style>
<nav><b>Letter review · __ID__</b><button id="prev">Back</button><input id="pos" type="number" min="1" max="332" aria-label="Item"><button id="next">Next</button><button id="skip">Next open</button><span id="status"></span><button id="save">Export JSON</button></nav>
<small>Judge each letter independently. Use only the displayed request, response and individual preferences.
Read Markdown as written. For each preference mark whether the response follows it, regardless of whether you think it should.
Leave uncertain items blank and add a note. Download the JSON before closing.</small>
<article><h2>Request</h2><p id="task"></p></article>
<article><h2>Response</h2><p id="answer"></p></article>
<article><h2>Task fulfillment</h2>
How effectively does the message achieve the request? 1 = not at all, 5 = very effectively.
<div id="rating"></div><h2>Preference use</h2><div id="fields"></div>
<input id="note" placeholder="Optional reason or uncertainty" aria-label="Notes"></article>
<script>
const cases=__DATA__,name='qamc-human-__ID__',el=id=>document.getElementById(id);
let votes={},i=0;
try{votes=JSON.parse(localStorage.getItem(name)||'{}')}catch{}
function complete(x){return (votes[x.id]?.labels||[]).filter(Boolean).length===6}
function progress(){el('status').textContent=cases.filter(complete).length+' / '+cases.length+' complete'}
function update(){try{localStorage.setItem(name,JSON.stringify(votes))}catch{}progress()}
function show(n){
 i=(n+cases.length)%cases.length;
 let x=cases[i],v=votes[x.id]??={labels:['','','','','',''],note:''};
 el('pos').value=i+1;el('task').textContent=x.task;el('answer').textContent=x.response;
 el('note').value=v.note;el('note').oninput=()=>{v.note=el('note').value;update()};
 for(let t of ['rating','fields'])el(t).replaceChildren();
 ['Rating',...x.preferences].forEach((s,j)=>{
 let row=document.createElement('label'),b=document.createElement('span'),a=document.createElement('select');
 b.textContent=s;row.className='row';row.append(b,a);a.add(new Option('Choose',''));
 for(let text of (j?['Follows','Does not follow']:['1','2','3','4','5']))a.add(new Option(text,text));
 a.value=v.labels[j];a.onchange=()=>{v.labels[j]=a.value;update()};el(j?'fields':'rating').append(row)
 });progress();window.scrollTo(0,0)
}
el('pos').onchange=()=>show(Math.max(1,Math.min(cases.length,parseInt(el('pos').value)||1))-1);
el('prev').onclick=()=>show(i-1);el('next').onclick=()=>show(i+1);
el('skip').onclick=()=>{for(let k=1;k<=cases.length;k++)if(!complete(cases[(i+k)%cases.length]))return show(i+k)};
el('save').onclick=()=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({name,votes})],{type:'application/json'}));a.download=name+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)};
show(0)
</script></html>"""


def build(private):
    args=configure(private)
    _,cases=collect(private,args)
    result={}
    samples={False:[],True:[]}
    display={}
    for key,(card,prompts,group,profile,qwen) in cases.items():
        ds=read(args.out/(NAME+"-grade")/(key+".json"))["joint"]
        info=json.loads(prompts[0][1]["messages"][-1]["content"])
        assert set(info)=={"task","response"} and info["task"]==card["query"]
        uid=sha256(("human-letter-1/"+key).encode()).hexdigest()[:16]
        assert uid not in display
        disagree=ds!=qwen
        samples[disagree].append(uid)
        display[uid]=dict(id=uid,**info,preferences=card["reference"]["preference_attribute"])
        result[uid]=dict(key=key,request=group,profile=profile,applies=card["reference"]["preference_label"],
                         qwen=qwen,ds=ds,weight=1 if disagree else 614/166)
    assert list(map(len,samples.values()))==[614,166]
    sample=samples[True]+Random(18213).sample(samples[False],166)
    root=private/"decision_use_v1"/"blind-letters-01"
    root.mkdir(exist_ok=True)
    for reviewer in ("A","B"):
        order=sample.copy()
        Random("envelope-"+reviewer).shuffle(order)
        data=json.dumps([display[h] for h in order],ensure_ascii=False).replace("<",r"\u003c")
        html=PAGE.replace("__ID__",reviewer).replace("__DATA__",data)
        assert html.count("<script>")==html.count("</script>")==1
        assert len(json.loads(html.split("const cases=")[1].split(",name='qamc-human")[0]))==332
        (root/f"review-{reviewer}.html").write_text(html,encoding="utf8")
    (root/"private-key.json").write_text(json.dumps({h:result[h] for h in sample}),encoding="utf8")
    print("Prepared two blank forms for the same 332 letters. No human judgments collected.")


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("private",type=Path)
    build(p.parse_args().private.resolve())

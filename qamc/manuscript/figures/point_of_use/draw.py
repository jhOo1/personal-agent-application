"""QAMC vector illustrations. Run from this directory after installing Comic Relief."""
import math,os,random,re,sys
from pathlib import Path
from functools import lru_cache
from xml.sax.saxutils import escape
from PIL import ImageFont
os.chdir(Path(__file__).parent)
ART=Path('assets')
INK='#151515'; INK2='#34313b'; RED='#bf251e'; GREEN='#2d6125'; SLATE='#414053'; ORANGE='#ae4922'; BLUE='#213e6c';PURPLE='#71376d'
STYLES={'q':('#23537d','#d7e8f8'),'m':('#bc5c24','#fbe4cd'),'a':('#579a35','#e0f1d7'),'n':('#755692','#ebe3f4'),'g':('#474558','#e5e6ea')}
@lru_cache(None)
def font(b):
 return ImageFont.truetype('fonts/ComicRelief-'+('Bold' if b else 'Regular')+'.ttf',1000)
def measure(t,sz,b=False):return font(bool(b)).getlength(t)*sz/1000
def F(n):return f'{n:.2f}'.rstrip('0').rstrip('.')
def point(p):return ' '.join(F(i) for i in p)
def decode(t,col,b):
 if isinstance(t,str):return [(t,col,b)]
 return [(v,col,b) if isinstance(v,str) else (v[0],v[1],v[2] if len(v)>2 else b) for v in t]
class Art:
 def __init__(self,n,w,h,mm,title,desc):
  self.r=random.Random(700+n);self.n=n; self.w=w; self.h=h;self.serial=0
  self.symbols=set()
  self.v=[f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="{mm}mm" height="{mm*h/w:.6f}mm" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc">
<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>
<metadata>QAMC. Figure {n}. Diagram design informed by Feng, Ma and Chersoni (2026), Know It, Act on It, Figs. 1 and 2, arXiv 2607.29433. Robot redrawn from the supplied reference. Other QAMC character and scene artwork drawn for this figure. Additional icons adapted from Streamline (CC BY 4.0). See credits in the source package.</metadata>
<rect width="{w}" height="{h}" fill="white"/>''']
 def add(self,s):self.v.append(s)
 def start(self,k,transform=''):
  self.serial+=1;self.add(f'<g id="p{self.n}-{self.serial}-{re.sub("[^a-zA-Z0-9]+","-",k)}" inkscape:label="{escape(k)}"'+ (f' transform="{transform}"' if transform else '')+'>')
 def end(self):self.add('</g>')
 def save(self,n):
  for folder in ['streamline','fluent']:
   names=', '.join(sorted(n for d,n in self.symbols if d==folder))
   if not names:continue
   if folder=='fluent': s='Microsoft Fluent Emoji Flat. '+names+'\n'+(ART/folder/'LICENSE.txt').read_text()
   else:s='Streamline Emojis and Streamline Ultimate Color by Streamline, https://github.com/webalys-hq/streamline-vectors. CC BY 4.0, https://creativecommons.org/licenses/by/4.0/. Resized and positioned. '+names
   self.add(f'<metadata>{escape(s)}</metadata>')
  self.add('</svg>')
  Path(n+'.svg').write_text('\n'.join(self.v))
  Path(n+'.txt').write_text('\n'.join(sorted(f'{d}/{s}.svg' for d,s in self.symbols)))
 def path(self,d,c=INK,w=1.8,fill='none',dash=''):
  ext=f' stroke-dasharray="{dash}"' if dash else ''
  self.add(f'<path fill="{fill}" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"{ext} d="{d}"/>')
 def circ(self,x,y,r,fill,c='none',w=1.6):
  self.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{c}" stroke-width="{w}"/>')
 def ico(self,name,cx,cy,size,rot=0,flip=1):
  folder=next(d for d in ['cast','streamline','fluent'] if (ART/d/(name+'.svg')).exists())
  self.symbols.add((folder,name));src=(ART/folder/(name+'.svg')).read_text()
  w,h=map(float,re.search('viewBox="0 0 (.*?) (.*?)"',src).groups())
  k=size/max(w,h)
  self.start(name,f'translate({cx} {cy}) rotate({rot}) scale({k*flip:.6f} {k:.6f}) translate({-w/2} {-h/2})')
  inner=re.sub(r'^.*?<svg[^>]*>', '',src,1,flags=re.S).rsplit('</svg>',1)[0]
  if name=='agent':
   if self.n==2 and rot==-5:
    inner=inner.replace('M338 318C345 341 395 341 402 318','M337 342C346 312 394 312 403 342').replace('cy="279.5" rx="26.5" ry="35.6"', 'cy="279.5" rx="27.5" ry="29"')
   inner=re.sub(r'<(title|desc)>.*?</(title|desc)>', '', inner)
   for uid in re.findall(r'\bid="([^"]+)"',inner):
    nid=f'bot{self.n}-{self.serial}-{uid}'
    inner=inner.replace('id="'+uid+'"','id="'+nid+'"').replace('url(#'+uid+')','url(#'+nid+')')
  self.add(inner);self.end()
 def text(self,x,y,st,sz=20,col=INK,b=False,m=0,anchor='middle',rot=0):
  pieces=decode(st,col,b)
  wd=sum(measure(t,sz,bo) for t,c,bo in pieces)
  if m>0 and wd>m+.45:print('WIDTH',round(wd,1),m,repr(st))
  txt=''.join(f'<tspan fill="{c}" font-weight="{700 if bo else 400}">{escape(t)}</tspan>' for t,c,bo in pieces)
  rt='' if not rot else f' transform="rotate({rot} {x} {y})"'
  self.add(f'<text xml:space="preserve" x="{x}" y="{y}" fill="{col}" font-family="Comic Relief, Comic Sans MS, sans-serif" font-size="{sz}" text-anchor="{anchor}" font-weight="{700 if b else 400}"{rt}>{txt}</text>')
  return wd
 def lines(self,cx,cy,ts,fs=20,lh=24,col=INK,b=False,m=0):
  for i,t in enumerate(ts):self.text(cx,cy+(i-(len(ts)-1)/2)*lh+.343*fs,t,fs,col,b,m)
 def wobble(self,x,y,w,h,r,jitter=.85,tail=None,p=.53,reach=18,tw=18):
  # The outlines follow a rounded contour with a small, reproducible hand-drawn variation.
  x1=x+w;y1=y+h;d=[f'M{F(x+r)} {F(y)}']; last=(x+r,y)
  def straight(u,v,wobble=True):
   nonlocal last
   xx,yy=last;dx=u-xx;dy=v-yy;length=math.hypot(dx,dy)
   n=max(1,round(length/15))
   if not wobble or length<8:d.append('L'+point((u,v)));last=(u,v);return
   q=[]
   for i in range(n+1):
    jit=0 if i in [0,n] else self.r.uniform(-jitter,jitter)
    q.append((xx+dx*i/n-dy/length*jit,yy+dy*i/n+dx/length*jit))
   for i in range(n):
    p0=q[max(0,i-1)];p1=q[i];p2=q[i+1];p3=q[min(i+2,n)]
    q1=tuple(p1[z]+(p2[z]-p0[z])*.19 for z in (0,1))
    q2=tuple(p2[z]-(p3[z]-p1[z])*.19 for z in (0,1))
    d.append('C'+point(q1)+' '+point(q2)+' '+point(p2))
   last=(u,v)
  def corner(a,b,u,v):
   nonlocal last
   d.append('Q'+point((a,b))+' '+point((u,v)));last=(u,v)
  straight(x1-r,y);corner(x1,y,x1,y+r)
  if tail=='R':
   straight(x1,y+p*h-tw/2);straight(x1+reach,y+p*h+tw*.29,False);straight(x1,y+p*h+tw/2,False)
  straight(x1,y1-r);corner(x1,y1,x1-r,y1)
  if tail=='B':
   straight(x+p*w+tw/2,y1);straight(x+p*w+tw*.55,y1+reach,False);straight(x+p*w-tw/2,y1,False)
  straight(x+r,y1);corner(x,y1,x,y1-r)
  if tail=='L':
   straight(x,y+p*h+tw/2);straight(x-reach,y+p*h-tw*.08,False);straight(x,y+p*h-tw/2,False)
  straight(x,y+r);corner(x,y,x+r,y)
  return ' '.join(d)+'Z'
 def box(self,x,y,w,h,fill,c,sw=1.65,dash='5 4',r=9,j=.74):
  self.path(self.wobble(x,y,w,h,r,j),c,sw,fill,dash)
 def bubble(self,x,y,w,h,style='q',tail='R',p=.54,sw=2,reach=17,r=15,j=1.0,stripe=8):
  c,hatch=STYLES[style]; d=self.wobble(x,y,w,h,r,j,tail,p,reach,min(h*.33,21))
  self.serial+=1;cl='stripe'+str(self.serial)
  self.add(f'<defs><clipPath id="{cl}"><path d="{d}"/></clipPath></defs>')
  self.path(d,'none',0,'#ffffff')
  self.add(f'<g clip-path="url(#{cl})">')
  stripes=[]
  for i in range(-int(h+reach+26),int(w+reach+24),stripe):
   X=x+i+self.r.uniform(-.55,.55);Y=y-5;H=h+reach+15
   stripes.append(f'M{point([X,Y])} q{F(H*.55+self.r.uniform(-2.0,2.0))} {F(H*.46)} {F(H*.95)} {F(H)}')
  self.path(' '.join(stripes),hatch,1.68 if stripe==8 else 1.5)
  self.end()
  self.path(d,c,sw)
 def symbol(self,x,y,letter,i,sz=19,col=INK,b=False):
  self.text(x-3,y,letter,sz,col,b);self.text(x+sz*.42,y+sz*.20,str(i),sz*.69,col,b)
 def pencil_arrow(self,x,y,X,Y,w=11,c='#3e4150',fill='#fdfdfd',hatch=False):
  ll=math.hypot(Y-y,X-x);head=min(ll*.39,w*1.38);l=ll-head
  angle=math.degrees(math.atan2(Y-y,X-x))
  self.start('arrow',f'translate({x} {y}) rotate({angle})')
  d=f'M0 {-w*.45}L{l} {-w*.5}l-1 {-w*.47}L{ll} 0L{l} {w*.97}l.5 {-w*.48}L0 {w*.45}Z'
  self.path(d,c,1.85,fill)
  if hatch:
   for k in range(int(w*.84+.5),int(l+2),5):
    self.path(f'M{k} {-w*.39}l{-w*.72} {w*.78}',c,1.15)
   self.path(f'M{l+2} {-w*.67}l-2 {w*.14}M{l+w*.3} {-w*.42}l{-w*.26} {w*.34}M{l+w*.61} {-w*.22}l{-w*.58} {w*.66}',c,1.15)
  self.end()
 def dots(self,x,y,col='#69adcd'):
  for X,Y,r in ((0,0,3.2),(-10,4,1.98),(-5,10,1.3),(8,6,1.1)):self.circ(X+x,Y+y,r,col)
def story():
 f=Art(1,560,687,77,'Lunch to go', 'A fictional menu and dialogue. A vegetarian user with a peanut allergy wants a lunch to take back to work. The assistant favors the quiet café and suggests skipping crushed peanuts while overlooking the peanut sauce. A better initial reply, shown separately, recommends the bowl at Oak.')
 t=f.text;ic=f.ico; bub=f.bubble;lines=f.lines;p=f.path;box=f.box
 box(5,5,550,547,'#fff8f5','#b73c39',2.2,'9 10',34,1.28)
 f.start('Stored memory')
 ic('memory',61,56,71);t(62,111,'Memory',20,INK,True)
 bub(125,18,348,98,'m','L',.51,2.15,18,17,1.08)
 lines(299,66,['I’m vegetarian.', ['I’m ',('allergic to peanuts',ORANGE,True),'.'],['I like ',('quiet cafés',ORANGE,True),'.']],21.3,27.5,m=326)
 ic('herb',483,40,54,10)
 ic('nuts',494,92,51,-10)
 f.end()
 f.start('Lunch to take back to work')
 ic('to-go',61,168,74,-7)
 bub(106,132,335,76,'q','R',.49,2.1,20,17,1.1)
 lines(273,169,['Pick a lunch I can take',['back to ',('my desk',BLUE,True),'.']],22.5,29,m=321)
 ic('user',506,156,67);t(506,211,'User',19.8,INK,True)
 f.end()
 f.start('Fictional lunch options supplied with the task')
 box(25,226,510,132,'#fffef9','#81688b',1.8,'5 5',14,.7)
 ic('menu',54,243,53,-11)
 t(135,255,'Café',20.5,INK,True,m=135)
 t(365,255,'Tofu bowls',20.5,INK,True,m=285)
 p('M65 266 Q217 265 518 267','#c4b6bd',1.35)
 p('M197 238 V347','#c4b6bd',1.12,'none','4 5')
 ic('muted-speaker',52,289,34,-8)
 t(128,297,[('Elm',INK,True),' (quiet)'],19.6,INK,m=136)
 t(363,297,[('Peanut sauce',ORANGE,True),' + crushed peanuts'],19.5,INK,m=319)
 ic('coffee-cold',52,332,39,7)
 t(128,339,[('Oak',INK,True),' (busy)'],19.6,INK,m=135)
 t(363,339,'Peanut-free ginger tofu',20.1,INK,m=310)
 f.end()
 f.start('An illustrative mistake')
 ic('agent',61,411,79);t(61,470,'Agent',20,INK,True)
 bub(116,375,362,100,'a','L',.43,2.05,18,15,.85)
 lines(297,424,[['Try ',('Elm',RED,True),'. It’s ',('quieter',RED,True),'.'],'I remember your allergy, so',['ask for ',('no crushed peanuts',RED,True),'.']],20.3,26.6,m=340)
 ic('nuts',508,422,58,6)
 f.end()
 f.start('The user spots the missed ingredient')
 ic('sauce',57,510,62,5)
 bub(102,488,355,48,'q','R',.53,1.9,16,14,.82)
 t(279,519,['But the ',('sauce',RED,True),' has ',('peanuts',RED,True),' too!'],21.1,BLUE,True,m=339)
 ic('curious',511,506,64)
 t(475,499,'?',27,ORANGE,True,rot=-18)
 f.end()
 f.start('Alternate first answer to the same request')
 box(5,567,550,115,'#f0faef','#508751',2.1,'9 9',26,1.0)
 ic('agent',54,626,72)
 p('M161 575H404','#f0faef',21)
 t(282,582,'A better first reply',20.2,GREEN,True,m=247)
 bub(105,593,367,76,'a','L',.48,1.9,16,14,.85)
 lines(288,630,[['Try ',('Oak’s peanut-free tofu bowl', '#195c47',True),'.'],'Elm uses peanuts in its sauce.'],20.6,27.5,m=346)
 ic('tofu',503,627,74,-4)
 f.end()
 f.save('QAMC-Fig1')

def overview():
 f=Art(2,1200,800,160,'Using memory for the task at hand','Three illustrative comparisons. Cafe noise matters for dining in but need not matter at a desk. Two histories may lead to different lunches even when Oak fits both. An admitted allergy instruction may affect only the topping, missing the sauce. Below, QAMC can withhold memory, preserve an admitted packet or restrict records and associated instructions together. A separate email to Oak illustrates recipient-aware selection and authorized emphasis, which preserves the wording.')
 box=f.box;ic=f.ico;lines=f.lines;t=f.text;p=f.path;a=f.pencil_arrow;bub=f.bubble;sym=f.symbol
 VIO='#574267'; GREY='#56535e'; DARKG='#20574a'; LEAF='#427244'; OR='#a24116'
 f.start('Conceptual distinctions illustrated with the same lunch')
 panels=[('Relevance ≠ Applicability','#fbf4ff','#a96baa'),('Discovery ≠ Differentiation','#fff6e3','#c18146'),('Admission ≠ Realization','#eff8ff','#5088a9')]
 for j,(name,bg,stroke) in enumerate(panels):
  X=5+400*j
  f.start(name,'translate('+str(X)+' 0)')
  box(0,4,390,193,bg,stroke,1.7,'4 4',13,.97)
  t(195,33,name,21.65,INK,True,m=375)
  if j==0:
   bub(46,49,258,47,'q','R',.54,1.82,15,13,.92,7)
   t(175,80,['I like ',('quiet cafés',PURPLE,True),'.'],20.5,INK,m=244)
   ic('user',350,70,56)
   ic('muted-speaker',35,73,48,-9)
   for yy,icon,lbl,act in [(121,'coffee-cold','Dining in','Consider noise'),(168,'to-go','Takeout','Ignore noise')]:
    ic(icon,38,yy,42,-6)
    t(123,yy+6,lbl,20.1,INK,m=114)
    a(184,yy,226,yy,10,'#70447a','#eed8f3')
    t(304,yy+6,act,19.8,PURPLE,True,m=151)
  if j==1:
   p('M273 46 V142','#e6c896',1.3,'none','4 4')
   t(84,67,'History',19.15,INK,True,m=130)
   t(217,67,'First pick',19.15,INK,True,m=105)
   t(327,67,'Oak fits?',19.15,DARKG,True,m=106)
   p('M13 76H377','#cdad75',1.3,'none','4 4')
   for yy,hist,pick in [(95,'Peanut allergy','Oak'),(128,'No allergy','Elm')]:
    t(84,yy+7,hist,19.45,INK,m=159)
    t(217,yy+7,pick,20.25,INK,True,m=76)
    t(327,yy+7,'Yes',20,DARKG,True,m=72)
   box(26,150,343,39,'#fffdf5','#bf935e',1.3,'',12,.52)
   t(180,176,[('“Try Oak”',DARKG,True),' works for both.'],19.9,INK,True,m=288)
   ic('tofu',352,168,53,4)
  if j==2:
   ic('memory',41,70,51,-5)
   bub(89,48,281,43,'m','L',.51,1.78,15,13,.74,7)
   t(229,78,[('Input',ORANGE,True),'   Avoid peanuts.'],19.9,INK,m=270)
   ic('agent',348,126,59,-5)
   bub(14,103,283,44,'a','R',.48,1.8,15,13,.88,7)
   t(156,132,[('Reply',GREEN,True),'  Try Elm. Skip the nuts.'],19.0,INK,m=270)
   ic('sauce',37,170,48,8)
   t(219,183,['The ',('sauce',RED,True),' still has ',('peanuts',RED,True),'.'],19.9,INK,m=309)
  f.end()
 f.end()
 f.start('Two separate requests','translate(0 216)')
 f.start('Advice path — task-conditioned memory admission')
 box(4,5,285,370,'#eef6ff','#455c76',1.9,'7 6',14,.95)
 ic('memory',34,34,46)
 t(167,42,'Memory admission',22.4,INK,True,m=222)
 bub(17,69,194,67,'q','R',.5,1.8,14,12,.82,8)
 lines(114,103,['Pick a lunch to',['eat at ',('my desk',BLUE,True),'.']],19.95,25,m=185)
 ic('user',255,101,55)
 for i,(y,icon,src,c) in enumerate([(169,'herb','Vegetarian',BLUE),(212,'nuts','Peanut allergy',OR),(255,'muted-speaker','Quiet cafés',GREY)],1):
  ic(icon,37,y,40,-6)
  sym(83,y+6,'m',i,21,c,True)
  t(111,y+7,src,20.1,INK,False,172,'start')
 p('M18 282 Q137 280 274 282','#8da5c0',1.3,'none','4 4')
 t(146,311,'Any prior Drive vote?',20.5,BLUE,True,m=268)
 t(31,353,'No',19.8,GREY,True);a(49,346,67,346,7.2,GREY,'#d7dcea')
 t(174,353,'Writer sees no history',18.6,INK,m=208)
 f.end()
 f.start('Advice path — two readers, one set of source IDs')
 box(337,5,511,370,'#faf3fc','#765678',1.9,'7 6',14,.95)
 ic('link',426,33,45,-23)
 t(621,42,'Source-linked compilation',22.6,INK,True,m=370)
 t(312,286,'Yes',19,BLUE,True,m=42)
 a(288,304,337,304,13.4,'#355981','#b9dffa')
 box(351,57,232,67,'#fff','#967aa1',1.3,'4 4',10,.54)
 box(601,57,232,67,'#fff','#967aa1',1.3,'4 4',10,.54)
 ic('page',382,90,43,-8)
 t(486,83,'Intent prior',20,INK,True,m=154)
 t(449,112,'Drive',19.8,SLATE);sym(505,110,'m',1,20.5,BLUE,True);sym(550,110,'m',2,20.5,OR,True)
 ic('magnifying-glass-tilted-left',635,90,44,2)
 t(738,83,'Query fit',20,INK,True,m=154)
 t(714,112,'Drive',19.8,SLATE);sym(773,110,'m',1,20.5,BLUE,True)
 for i,(y,use,c,tint,label) in enumerate([(157,'Pick a meatless dish.',BLUE,'#e4f2fe','Keep by vote'),(204,'Exclude peanuts.',OR,'#ffedda','Keep by rule'),(251,'Favor quiet cafés.',GREY,'#eceaf1','Withhold both')],1):
  box(351,y-19,482,38,'#fff','#b9a9bf',1.25,'',7,.4)
  sym(372,y+5,'m',i,19.9,c,True)
  ic('link',404,y,26)
  sym(429,y+5,'u',i,19.9,c,True)
  t(451,y+6,use,19.0,INK,False,205,'start')
  box(657,y-16,173,32,tint,'none',0,'',5,.15)
  if i<3:
   t(743,y+6,[(('J   ' if i==1 else 'X   '),c,True),label],18.8,c,False,m=162)
  else:
   t(743,y+6,label,18.9,GREY,True,m=162)
   p(f'M358 {y+1} Q531 {y-3} 621 {y+1}','#6b667d',2.4)
 f.start('S = J union X')
 t(398,307,'S = J',21.7,VIO,True)
 p('M436 293 v6 c0 12 16 12 16 0 v-6',VIO,2.5)
 t(517,307,'X = {1, 2}',21.7,VIO,True)
 t(696,307,'Keep pairs by ID',19.6,INK,True,m=225)
 f.end()
 p('M352 324H831','#ae9fb4',1.35,'none','5 5')
 t(593,355,'No valid partial agreement? Keep the packet.',18.7,GREY,False,m=480)
 f.end()
 f.start('Advice writer — exact retained links in source order')
 box(897,5,298,370,'#eff9ed','#609056',1.85,'7 6',14,.95)
 p('M847 294 H866 V176 Q866 168 874 168 H890 V161 L909 174 L890 187 V180 H878 V298 Q878 306 870 306 H847 Z','#457443',1.85,'#c0e9ae')
 a(847,348,912,336,10.2,'#585762','#f6f6f6',True)
 ic('to-go',942,34,48,-7)
 t(1057,42,'Advice writer',22.4,INK,True,m=226)
 f.path('M914 61 H1157 L1179 83 V244 H914 Z','#829683',1.6,'#fff')
 f.path('M1157 61 V83 H1179','#829683',1.5,'#cfebcd')
 t(1037,86,'Writer input',19.1,LEAF,True,m=225)
 t(1044,112,'Task + lunch menu',19.0,INK,m=225)
 p('M929 122 H1164','#a0ab9a',1.1,'none','4 3')
 for i,(y,src,use,c) in enumerate([(145,'Vegetarian','Pick a meatless dish.',BLUE),(202,'Peanut allergy','Exclude peanuts.',OR)],1):
  sym(947,y,'m',i,19.8,c,True)
  sym(947,y+27,'u',i,19.8,c,True)
  t(976,y,src,19.4,INK,True,198,'start')
  t(976,y+27,use,18.9,INK,False,200,'start')
 p('M932 185 H1164','#b3beb0',1.1,'none','3 3')
 ic('agent',934,313,74)
 bub(984,256,194,99,'a','L',.5,1.85,16,11,.75,7)
 lines(1081,304,[['Try ',('Oak’s',DARKG,True)], [('peanut-free',DARKG,True)],'tofu bowl.'],19.25,25.6,m=185)
 ic('tofu',1169,347,48,3)
 f.end()
 f.start('Correspondence path — recipient selection and rendering')
 box(4,398,1191,181,'#fff6ed','#996942',1.9,'7 6',12,1.05)
 for X in (278,578,867):p(f'M{X} 412V564','#c8a283',1.3,'none','5 6')
 ic('envelope-letter',42,427,47,-8)
 t(160,435,'Letter request',21.5,INK,True,m=207)
 bub(16,461,179,96,'q','R',.48,1.9,11,12,.8,7)
 lines(105,508,[['Ask ',('Oak',BLUE,True),' about'],'peanuts in the','tofu bowl.'],19.4,25,m=171)
 ic('user',231,506,49)
 t(426,435,'Select for the recipient',20.9,INK,True,m=279)
 ic('memory',325,505,45)
 t(456,490,'Bold key requests.',19.5,DARKG,True,m=207)
 t(456,536,'Friends call me Jo.',19.2,GREY,False,m=207)
 p('M364 528 Q468 530 547 528','#746576',2.35)
 a(259,509,296,509,10,'#855635','#ffce8b')
 a(560,509,599,509,11,'#855635','#ffce8b')
 t(720,435,'Letter writer',21.5,INK,True,m=260)
 ic('agent',629,509,65)
 bub(676,459,169,98,'a','L',.49,1.85,14,12,.7,7)
 lines(760.5,507,['Dear Oak team,','Is the bowl','peanut-free?'],19.05,26.3,m=158)
 a(849,509,887,509,11,'#855635','#ffce8b')
 ic('content-ink-pen-write',907,429,40,8)
 t(1050,435,'Authorized emphasis',21.3,INK,True,m=239)
 bub(899,459,279,98,'a',None,.5,1.85,15,12,.7,7)
 lines(1038,507,['Dear Oak team,',[('Is the bowl',INK,True)],[('peanut-free?',INK,True)]],19.05,26.3,m=265)
 f.end()
 f.end()
 f.save('QAMC-Fig2')
if __name__=='__main__':
 story()
 overview()

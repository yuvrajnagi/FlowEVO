import math;import sys;_n='none';_td=None
try:import ti_draw as _td;_n='ti_draw'
except ImportError:_td=None
try:import ti_system as _ts
except ImportError:_ts=None
SCREEN_W=320;SCREEN_H=240;HEADER_H=16;SOFTKEY_Y=222;SOFTKEY_H=18
class _s:
 def __init__(a,tp):a.tp=tp;a._col=None;a._init_window()
 def _init_window(a):
  b=a.tp
  try:b.window(0,SCREEN_W-1,0,SCREEN_H-1)
  except Exception:pass
  try:b.axes('off')
  except Exception:pass
  try:b.pen('thin','solid')
  except Exception:pass
 def use_buffer(a):a._init_window()
 def set_color(a,r,g,b):
  c=(int(r),int(g),int(b))
  if c!=a._col:a.tp.color(c[0],c[1],c[2]);a._col=c
 def clear_bg(a,rgb):
  a._col=None
  try:a.tp.cls()
  except Exception:pass
  a._init_window();c=(int(rgb[0]),int(rgb[1]),int(rgb[2]))
  if c!=(255,255,255):a.set_color(c[0],c[1],c[2]);a.fill_rect(0,0,SCREEN_W,SCREEN_H)
 def draw_line(a,x1,y1,x2,y2):a.tp.line(int(x1),239-int(y1),int(x2),239-int(y2),'')
 def fill_rect(c,x,y,w,h):
  a=int(x);b=int(y);w=int(w);h=int(h)
  if w<=0 or h<=0:return
  e=a+w-1;f=b+h-1;d=c.tp.line
  if h==1:d(a,239-b,e,239-b,'')
  elif w==1:d(a,239-b,a,239-f,'')
  elif h<=w:
   for j in range(b,b+h):g=239-j;d(a,g,e,g,'')
  else:
   k=239-b;l=239-f
   for i in range(a,a+w):d(i,k,i,l,'')
 def draw_rect(a,x,y,w,h):
  b=int(x);g=int(y);w=int(w);h=int(h)
  if w<=0 or h<=0:return
  c=b+w-1;i=g+h-1;d=239-g;e=239-i;f=a.tp.line;f(b,d,c,d,'')
  if h>1:f(b,e,c,e,'')
  if h>2:
   f(b,d-1,b,e+1,'')
   if w>1:f(c,d-1,c,e+1,'')
 def fill_circle(a,cx,cy,r):
  cx=int(cx);cy=int(cy);r=int(r)
  if r<=0:a.draw_line(cx,cy,cx,cy);return
  e=r*r;f=a.tp.line
  for b in range(-r,r+1):c=int(math.sqrt(max(0,e-b*b)));d=239-(cy+b);f(cx-c,d,cx+c,d,'')
 def draw_circle(a,cx,cy,r):
  cx=int(cx);cy=int(cy);r=int(r)
  if r<=0:a.draw_line(cx,cy,cx,cy);return
  b=12 if r<=5 else 24;c=(2.0*math.pi)/b;e=cx+r;f=cy;j=a.tp.line
  for i in range(1,b+1):d=i*c;g=int(cx+r*math.cos(d)+0.5);h=int(cy+r*math.sin(d)+0.5);j(e,239-f,g,239-h,'');e,f=g,h
 def draw_text(b,x,y,text):
  a=int(y)//17+1
  if a<1:a=1
  elif a>14:a=14
  c='left' if x<106 else('center' if x<214 else 'right')
  try:b.tp.text_at(a,str(text),c)
  except Exception:pass
 def paint_buffer(a):
  try:a.tp.show_plot()
  except Exception:pass
if _td is None:
 try:import ti_plotlib as _tp;_td=_s(_tp);_n='ti_plotlib'
 except ImportError:_td=None;_n='none'
THEME_NAMES=['Paper','Night','Sand','Mint','Arctic','Ember','Rose','Grape','Forest']
def _O(s):
 o=bytearray();n=len(s);i=0
 while i<n:
  a=ord(s[i])-40
  if a>51:a-=1
  b=ord(s[i+1])-40
  if b>51:b-=1
  o.append((a<<2)|(b>>4))
  if i+2<n:
   c=ord(s[i+2])-40
   if c>51:c-=1
   o.append(((b&15)<<4)|(c>>2))
   if i+3<n:
    d=ord(s[i+3])-40
    if d>51:d-=1
    o.append(((c&3)<<6)|d)
  i+=4
 return bytes(o)
_U=_O('fhKc,98AC/>)_g+O1-[4aVSchhhhhhhhhhhh;MAJ1aY2]5CFY]9(D,JaaO@@1-[4fhKc1-[4C/>)_g+Od7+_/J8V1(X7-6SVeaB9OJ@V6N:MhYHP8(D3,9@D1)(=/1BHS=C0HH8.*GfXASB:hhgR<N:MhXX7-.:MhaB9OJ@V6J,Q58(((+3_aBa(1[-ACOCIZbC79X;P]SShhhheeECeeEA:B.g-N8??Wa?M-9fSCeZ^J8@5JfK_aBd79X9ACOCIZbCT^Qe(2[@LYW;G))05>.UJQfh/(a)XZF3Chhhhc7`]c7`]8MI7.@a^OE>f[+9*EL`+_?01/.3;YW;G(a)X>.UJQfh/VVd?-*@H1*=3BWdhheS<bKUMJOG+_,MNF:8Q4[5BG:U;E4S<bQd)GY4a<Tb;@dV1TUbh@?JJZZ=3BOG+_4K:b+UMJKfQL((((*^/4ZGhfg2gSbMZ=<7fH)^J9*PP2*I:6Z^55ZNeSAFaVXL[0);f9K/@HQSfW)>(QQI/4ZGfH)_dS1AZ=<5I9[D((((Zhf?A6;1ABNB+fTG0V=fbb5+:hhhhhg[Shg[SA_5h._R/d3Vc`?bcL?JUe1P+;Q>Jhf?AV=fbB_F,fTG0h4[62*0]1,4W;7hhhBFZ`_-5DCc9h=),EZHR5Lab>LH]<c>X`9`gC+,E5Gf==GfbYWgaC0KQhL4W;3c9hB>W`>-5D>-5D8(((+0=3YhehhcKW2aY=;f;^0eS<+a6-I0F7*LA5J:EURN>]<a3097g@`*eMhdfO_E_PGe=3Yf;^0gBTc<Y=;eS;;H((((Z')
def _K(a):o=a*67;b=_U;c=[(b[o+i],b[o+i+1],b[o+i+2])for i in range(0,66,3)];return{'bg':c[0],'fg':c[1],'muted':c[2],'accent':c[4],'accent_bg':c[5],'bar_bg':c[8],'bar_fg':c[9],'card_bg':c[7],'border':c[3],'sel_bg':c[4],'sel_fg':c[6],'error':c[12],'ok':c[10],'grid':c[3],'curve1':c[4],'curve2':c[12],'curve3':c[10],'curve4':c[14],'curve5':c[13],'shadow':c[11],'blue':c[15],'head_bg':c[16],'head_fg':c[17],'head_muted':c[18],'bar_line':c[19],'tile_bg':c[20],'dim_to':c[21],'dim_pct':b[o+66]}
class _N:
 def __init__(a):a._k=None;a._v=None
 def __contains__(a,k):return k in THEME_NAMES
 def __len__(a):return len(THEME_NAMES)
 def __iter__(a):return iter(THEME_NAMES)
 def keys(a):return THEME_NAMES
 def __getitem__(a,k):
  if k==a._k and a._v is not None:return a._v
  b=THEME_NAMES.index(k);v=_K(b);a._k=k;a._v=v;return v
 def get(a,k,default=None):
  if k in THEME_NAMES:return a[k]
  return default
THEMES=_N()
def get_theme(name_or_idx='Paper'):
 if isinstance(name_or_idx,dict):return name_or_idx
 if isinstance(name_or_idx,int):name_or_idx=THEME_NAMES[name_or_idx%len(THEME_NAMES)]
 return THEMES.get(name_or_idx,THEMES['Paper'])
def blend_rgb(c1,c2,t):
 if t<=0.0:return c1
 if t>=1.0:return c2
 return(int(c1[0]+(c2[0]-c1[0])*t),int(c1[1]+(c2[1]-c1[1])*t),int(c1[2]+(c2[2]-c1[2])*t),)
_y=False;_p=None;_g=0;_i=0;_f=SCREEN_W;_j=SCREEN_H
def get_backend():_q();return _n
def reset_backend():global _td,_n,_y,_p;_td=None;_n='none';_y=False;_p=None
def _q():
 global _td,_n,_y
 if _td is None:
  try:import ti_draw as td;_td=td;_n='ti_draw'
  except ImportError:
   try:import ti_plotlib as tp;_td=_s(tp);_n='ti_plotlib'
   except ImportError:_n='none';return None
 if not _y and _td is not None:
  try:_td.use_buffer()
  except Exception:pass
  _y=True
 return _td
def _M():
 global _ts
 if _ts is None:
  try:import ti_system as ts;_ts=ts
  except ImportError:return None
 return _ts
def set_clip(x,y,w,h):global _g,_i,_f,_j;a=int(x);b=int(y);c=a+int(w);d=b+int(h);_g=0 if a<0 else(SCREEN_W if a>SCREEN_W else a);_i=0 if b<0 else(SCREEN_H if b>SCREEN_H else b);_f=0 if c<0 else(SCREEN_W if c>SCREEN_W else c);_j=0 if d<0 else(SCREEN_H if d>SCREEN_H else d)
def clear_clip():global _g,_i,_f,_j;_g=0;_i=0;_f=SCREEN_W;_j=SCREEN_H
def _B(b,a):
 global _p
 if a!=_p:b.set_color(int(a[0]),int(a[1]),int(a[2]));_p=a
def clear(rgb):
 global _p;a=_q();clear_clip()
 if a is None:return
 _p=None
 if isinstance(a,_s):a.clear_bg(rgb);return
 _B(a,rgb);a.fill_rect(0,0,SCREEN_W,SCREEN_H)
def fill_rect(x,y,w,h,rgb):
 e=_q()
 if e is None:return
 a=int(x);b=int(y);c=a+int(w);d=b+int(h)
 if a<_g:a=_g
 if b<_i:b=_i
 if c>_f:c=_f
 if d>_j:d=_j
 if c<=a or d<=b:return
 _B(e,rgb);e.fill_rect(a,b,c-a,d-b)
def draw_rect(x,y,w,h,rgb):
 x=int(x);y=int(y);w=int(w);h=int(h)
 if w<=0 or h<=0:return
 fill_rect(x,y,w,1,rgb)
 if h>1:fill_rect(x,y+h-1,w,1,rgb)
 if h>2:
  fill_rect(x,y+1,1,h-2,rgb)
  if w>1:fill_rect(x+w-1,y+1,1,h-2,rgb)
def fill_rrect(x,y,w,h,r,rgb):
 x=int(x);y=int(y);w=int(w);h=int(h);r=int(r)
 if w<=0 or h<=0:return
 if r<=0:fill_rect(x,y,w,h,rgb);return
 if r*2>w:r=w//2
 if r*2>h:r=h//2
 if h>2*r:fill_rect(x,y+r,w,h-2*r,rgb)
 d=r*r
 for j in range(r):
  c=r-j-0.5;e=int(math.sqrt(max(0.0,d-c*c))+0.5);a=r-e
  if a<0:a=0
  b=w-2*a
  if b>0:fill_rect(x+a,y+j,b,1,rgb);fill_rect(x+a,y+h-1-j,b,1,rgb)
def draw_rrect(x,y,w,h,r,rgb):
 x=int(x);y=int(y);w=int(w);h=int(h);r=int(r)
 if w<=0 or h<=0:return
 if r<=0:draw_rect(x,y,w,h,rgb);return
 if r*2>w:r=w//2
 if r*2>h:r=h//2
 if w>2*r:fill_rect(x+r,y,w-2*r,1,rgb);fill_rect(x+r,y+h-1,w-2*r,1,rgb)
 if h>2*r:fill_rect(x,y+r,1,h-2*r,rgb);fill_rect(x+w-1,y+r,1,h-2*r,rgb)
 f=r*r;a=[]
 for j in range(r):
  e=r-j-0.5;g=int(math.sqrt(max(0.0,f-e*e))+0.5);c=r-g
  if c<0:c=0
  a.append(c)
 for j in range(r):
  c=a[j];d=a[j-1]if j>0 else r;b=d-c
  if b<1:b=1
  fill_rect(x+c,y+j,b,1,rgb);fill_rect(x+w-c-b,y+j,b,1,rgb);fill_rect(x+c,y+h-1-j,b,1,rgb);fill_rect(x+w-c-b,y+h-1-j,b,1,rgb)
def draw_line(x1,y1,x2,y2,rgb):
 b=_q()
 if b is None:return
 x1=int(x1);y1=int(y1);x2=int(x2);y2=int(y2)
 if x1==x2:f=y1 if y1<y2 else y2;h=y2 if y1<y2 else y1;fill_rect(x1,f,1,h-f+1,rgb);return
 if y1==y2:g=x1 if x1<x2 else x2;i=x2 if x1<x2 else x1;fill_rect(g,y1,i-g+1,1,rgb);return
 if(_g==0 and _i==0 and _f==SCREEN_W and _j==SCREEN_H):_B(b,rgb);b.draw_line(x1,y1,x2,y2);return
 def _code(x,y):
  c=0
  if x<_g:c|=1
  elif x>=_f:c|=2
  if y<_i:c|=4
  elif y>=_j:c|=8
  return c
 a=_code(x1,y1);d=_code(x2,y2)
 while True:
  if not(a|d):_B(b,rgb);b.draw_line(int(x1),int(y1),int(x2),int(y2));return
  if a&d:return
  e=a if a else d
  if e&8:x=x1+(x2-x1)*(_j-1-y1)/(y2-y1);y=_j-1
  elif e&4:x=x1+(x2-x1)*(_i-y1)/(y2-y1);y=_i
  elif e&2:y=y1+(y2-y1)*(_f-1-x1)/(x2-x1);x=_f-1
  else:y=y1+(y2-y1)*(_g-x1)/(x2-x1);x=_g
  if e==a:x1,y1=x,y;a=_code(x1,y1)
  else:x2,y2=x,y;d=_code(x2,y2)
def draw_circle(x,y,r,rgb,fill=False):
 f=_q()
 if f is None:return
 c=int(x);d=int(y);r=int(r)
 if r<=0:fill_rect(c,d,1,1,rgb);return
 if(c-r>=_g and c+r<_f and d-r>=_i and d+r<_j):
  _B(f,rgb)
  if fill:f.fill_circle(c,d,r)
  else:f.draw_circle(c,d,r)
  return
 if fill:
  i=r*r
  for g in range(-r,r+1):h=int(math.sqrt(max(0,i-g*g)));fill_rect(c-h,d+g,2*h+1,1,rgb)
 else:
  b=r;a=0;e=1-r
  while b>=a:
   for j,k in((b,a),(a,b),(-a,b),(-b,a),(-b,-a),(-a,-b),(a,-b),(b,-a)):fill_rect(c+j,d+k,1,1,rgb)
   a+=1
   if e<0:e+=2*a+1
   else:b-=1;e+=2*(a-b+1)
def flush():
 a=_q()
 if a is None:return
 try:a.paint_buffer()
 except Exception:pass
_R='πθ∞√∫∑≤≥≠→−×÷·′″²³▲▼◀▶≈±°…μσλΔ∂∪';_Q=_O('4((((((((((H(H0*(H0((L(2*H((((((<(PG*HPG*H)8)(e<+H<F)-(A.H8,*Y4(<(X:-(H=,H]H(H0((((((+,*)(8,)(8*488*(H0*(H98((P,/X82(-(()(8G)(8(0H(((((*(H-(((((+X(((*((((((((4+8(,)(H0,*(I8+I,;-9L9+L(,+(8,)(86<(a9(8@0,)f8+I,))H,9+M(*)HP:/X0*<)e8/H,),8b8+I(F,9,9+M(G(80,*(H0<(a9,8a9,8b8+I,9+X,9+J(((X4((X4(08(*(((*(H-(((0,*(8*(-((()e(/X((8((0)(0,*()8+I,))H8()-(6,9D=-I(6<(a9,9e9,9-8/I,9/I,9/M(6,9(8,),6<)a9,9,9,9b8/Y(8/I(8/^(G,)(F,)(8<(a9,)D9,8b8,9,9/Y,9,;(/(H0*(H0/8(D*(H0**H98,90<.)8:,<(0*(H0*(H7<),C-9<9,9-8,9L=,Y,9,=(6,9,9,9,6<)a9,9a8,))8+I,9,9<:+=(F,9,F-)09<(a9,(a),8b8/X8,)(8,)-(9,9,9,9,6<),9,9,9*H98,9,9-9<C,=(9,8P,*I,9<),9*H8,)(98/X,*)(H8/[,/)(8,)(8/8(H0)(8*(8,Y)X,)(8,))^(,*I,(((((<(((((((()eX)(0((((((,((((a)+XL78(H0+HL1*8b((((/*(H0)]()(8D1*8L/8((()HL7*(E((X86)(8,),0/*8L1)X,.8(H0+HL1*8LH(H(*(H0*([0*((0*(H0,8(H0*8P4*HLH(H0*(H0*(=((()P=-9<=8(((+HL1*8M((((.*8L1)L06*8L1+HH08HD1*8L/(8-((((3+(H0*,((((D0)H,68(8,+H8,)(5((((1*8L1)^(((),9,8P,<(((,9,=-8Q((((1)H@1*<01*8L1)X,.8(((+X0,*(eY(X0*)(0*(Z,*(H0*(H0*48@*(H,*(HA8(((2-8(((-((()e2*HP;<(a9,9e9,8bX(((_:<L_(.(+)(8P.(H(884,)(8,)(Y8/Y(0)(H8/^(*)(H,(H(G<(H,(H80()f8(Ie,*)e8(.(()(0h(H8(<(((()e((()8(),2)(P9(-(()((G((8(4(((((@.(((H(80*(((((,(-*HP(((((8(@1(H87(()(+H,.(8a((-(()(aG/X((<((G/Xa,(()((84/+XD+(<(0+(a7+HX0<((2-8(2-8)8)(8G)(8(/[(*)80(((((@(((((((2H):,9,9,9a8,-((((e:,I04<)(0*(X2,9-8)(82*I,9/^(6(8e9,9,6<),9,9,9,8a');_T=_O('4((((((((((((*(*(H0*(H0((H1(*HP2((((((((@((:,Ke:7Y0:(-(,+I<<+H<=+H9H(+0])(H8,Z4(@(X:,HXB1:0E(*(*(H0((((((((Y(H8,)(8,)(8*488*(H0*(H0*)-((((P,/X82(()8(((,))e,)(((0H((((((((4*)-((((((/X(((((H((((((((((4+<(,)(H0,*(H8,.(F0:4M2;,I09b()(X,)(8,)(86@)aI(80,*)(H7_(F08,)+H,)09bH(H@2,J0h(H0*@+eH0+a)(8,I/N(F0*(g0:,I09bH7X,*)(80*)(8@)aI0:,F0:,I/N(F0:,I/X,)09aH(((+(X(((X4(08(((X4(((4*)-(((H80,(H,(H)8((((/X(G((((<((8*(8*)(H8(.(F08,*)(8()(9H/J,O2:LN0*,F@(X:0:,h0:,I0>(g0:,I7J,I0;bH/J,H0*(H0*,F@+XJ0:,I0:,J7-(G,)(8/I(8,)f8/Y(8,)a8,)(8@)aI0*(O0:,I/N(I0:,I7Z,I0:,X)X0*(H0*(H0/<(e*(H0*(I0:+.(I0J8P4*HL0J-8,)(8,)(8,)(G@*,[3:]I0:,I0>(I4:LM0Z,I0:-H/J,I0:,I0:,F@+aI0:,g0*(H0.(F0:,I0:,M0I^H7J,I0;aL0J,I@)aI0*(F(8,I/M(G)(8,)(8,)(9H0:,I0:,I0:,F@*,I0:,I,I04+.(I0:,I0:]U4Z-H0:,:,HX:,J,I@*,I,I04+(X4+.(h(80,*)(H0+eY)X8,)(8,)(8/<)(8*(H,(H0)(;,/(8,)(8,)(8E8)(P9((((((((<(((((((((((/[(,(H(((((((()8((((+H,7,9,7<)(8,)a9,9,9/M(((((6,9(8,8b8(8,)+Y,9,9,7<(((((a9/Y(9+L(+)(86)(8,)(9:((e9,9,9+X,6<)(8,)a9,9,9,:(*(((*(H0*(H4Z(H(*(H0*(H0,<)(8,),:/)09,:(*(H0*(H0*(H-H((((6J<M1:<M<(((()a9,9,9,=(((((6,9,9,8b:()a9,9,9/I(8<H(7,9,9,8e)(<(((((3+(H0*(I8((((+Y(6(9,68(8,)(a,)(8,(^(((((9,9,9,8f8((((,9,9*HP,@((((*,I0:]U,M(((((9*H82,9-:(),9,9,9+X,6<(((()e*)(H8/],+)(8,*(8,)(4I(H0*(H0*(H0*88X*(H0)(H0*+.(((((A1H(((()H((((7Y0:,I0K@)aI0:,h0:,I/P(((()NNAMN(()X(X8,),HP.(H(<84,)(8,)(80..(h0)(0)(H80+f8((0,*)(0)((G<((8*(8*)(H(/^(((H8G))e0,()X(((,(Oe*)(((@((((((h(((((-(((),2)(P9(()8(((,()e()(((4((((((.)H(((*()(H0((((((()()8P2((((((((8(@1(H87(((((,(6(8@)+H(((()H(((4/Keh((((@(((7[eF+((((-(((84/+XD+(8)8()(@/)aD.)((@(((.:@(.:@((-(()(8G)(8(/X)()HL1)H((((((D((((((((()<=-0(,9,9,9,F,))H((((/Z8L1*8@@)(0*(X4,I0I0>(4+)0:,J,I0;f8+H,)+Y,9,9,6@*,I0:,I0:,:+(');_I={'xs':(_Q,8,1,1,7,2,10),'sm':(_Q,8,1,1,7,2,11),'md':(_T,10,1,1,9,3,14),'lg':(_Q,8,2,2,14,4,19),'xl':(_T,10,2,2,18,5,24)}
def _x(a):return _I.get(a,_I['md'])
def _D(a,c):
 o=ord(c)
 if 32<=o<=126:return(o-32)*a
 b=_R.find(c);return(95+b)*a if b>=0 else 31*a
def line_height(size='md'):return _x(size)[6]
def font_ascent(size='md'):return _x(size)[4]
def font_descent(size='md'):return _x(size)[5]
def text_width(s,size='md',bold=False):
 if not s:return 0
 c,a,f,e,_,_,_=_x(size);b=1 if bold else 0;w=0;n=len(s)
 for d in range(n):
  w+=(c[_D(a,s[d])]>>4)*f+b
  if d+1<n:w+=e
 return w
def _L(fbuf,stride,sc,ch,x,y,rgb,bold=False,italic=False):
 i=_D(stride,ch);l=fbuf[i];j=l>>4;n=l&15;d=stride-1;a=0;b=d-1
 if italic:
  while a<d and not fbuf[i+1+a]:a+=1
  while b>a and not fbuf[i+1+b]:b-=1
 e=b-a+1;o=y+n*sc;g=1 if bold else 0
 for r in range(d):
  f=fbuf[i+1+r]
  if not f:continue
  h=0
  if italic and e>=4:h=1 if(r-a)<e//2 else 0
  p=o+r*sc;c=0
  while c<j:
   if f&(1<<(j-1-c)):
    m=c
    while c<j and(f&(1<<(j-1-c))):c+=1
    k=g
    if k and sc==1 and c+1<j and(f&(1<<(j-1-(c+1)))):k=0
    fill_rect(x+m*sc+h,p,(c-m)*sc+k,sc,rgb)
   else:c+=1
 return j*sc+g
def draw_text(x,y,s,rgb,size='md',bold=False,italic=False,align='left',max_w=None):
 if not s:return 0
 s=str(s);b,a,l,e,_,_,_=_x(size)
 if max_w is not None and text_width(s,size,bold)>max_w:
  f='\u2026';p=text_width(f,size,bold);c=[];g=0;d=1 if bold else 0
  for m in s:
   o=(b[_D(a,m)]>>4)*l+d+(e if c else 0)
   if g+o+p>max_w:break
   c.append(m);g+=o
  s=''.join(c)+f
 j=text_width(s,size,bold);i=int(x)
 if align=='center':i-=j//2
 elif align=='right':i-=j
 q=int(y);n=len(s)
 for h in range(n):k=_L(b,a,l,s[h],i,q,rgb,bold=bold,italic=italic);i+=k+(e if h+1<n else 0)
 return j
def draw_text_baseline(x,y_baseline,s,rgb,size='md',bold=False,italic=False,align='left'):a=font_ascent(size);return draw_text(x,y_baseline-a,s,rgb,size=size,bold=bold,italic=italic,align=align)
def layout_2d(spec2d,size='md'):import fe2d;return fe2d.layout_2d(spec2d,size)
def layout_2d_fit(spec2d,max_w,max_h,preferred='lg'):import fe2d;return fe2d.layout_2d_fit(spec2d,max_w,max_h,preferred)
def draw_2d(x,y_baseline,box,fg_rgb,theme=None):import fe2d;return fe2d.draw_2d(x,y_baseline,box,fg_rgb,theme)
def draw_2d_top(x,y_top,box,fg_rgb,theme=None):import fe2d;return fe2d.draw_2d_top(x,y_top,box,fg_rgb,theme)
def fit_layout_2d(spec,max_w,pref='md',max_h=80):import fe2d;return fe2d.fit_layout_2d(spec,max_w,pref,max_h)
def draw_spec2d_top(spec,x,y,max_w,fg,th,pref_size='md',align='left',max_h=80):import fe2d;return fe2d.draw_spec2d_top(spec,x,y,max_w,fg,th,pref_size,align,max_h)
def wrap_text(txt,max_w,sz='sm'):
 b,a=[],''
 for w in str(txt or '').split(' '):
  if not w:continue
  c=(a+' '+w)if a else w
  if text_width(c,sz)<=max_w or not a:a=c
  else:b.append(a);a=w
 if a:b.append(a)
 return b or['']
def _draw_integral_sign(x,y_top,sw,h,rgb):
 a=x+sw//2;draw_line(x+sw-1,y_top+1,x+sw-3,y_top,rgb);draw_line(x+sw-3,y_top,a+1,y_top+2,rgb);draw_line(a+1,y_top+2,a-1,y_top+h-3,rgb)
 if h>=18:draw_line(a+2,y_top+3,a,y_top+h-4,rgb)
 draw_line(a-1,y_top+h-3,x+2,y_top+h-1,rgb);draw_line(x+2,y_top+h-1,x,y_top+h-2,rgb)
def draw_icon(name,x,y,rgb):
 x=int(x);y=int(y)
 if name=='x2':draw_text(x,y+2,'x',rgb,'sm',italic=True);draw_text(x+5,y-1,'\u00b2',rgb,'sm')
 elif name=='int':_draw_integral_sign(x+1,y-1,7,12,rgb)
 elif name=='wave':
  a=((0,5),(1,3),(2,2),(3,2),(4,3),(5,5),(6,7),(7,8),(8,8),(9,7),(10,5))
  for i in range(len(a)-1):draw_line(x+a[i][0],y+a[i][1],x+a[i+1][0],y+a[i+1][1],rgb)
 elif name=='pi':draw_text(x+1,y+1,'\u03c0',rgb,'sm',bold=True)
 elif name=='forms':draw_line(x,y+3,x+8,y+3,rgb);draw_line(x+6,y+1,x+8,y+3,rgb);draw_line(x+6,y+5,x+8,y+3,rgb);draw_line(x+1,y+7,x+9,y+7,rgb);draw_line(x+1,y+7,x+3,y+5,rgb);draw_line(x+1,y+7,x+3,y+9,rgb)
 elif name=='more':fill_rect(x,y+4,2,2,rgb);fill_rect(x+4,y+4,2,2,rgb);fill_rect(x+8,y+4,2,2,rgb)
 elif name=='search':draw_circle(x+4,y+4,3,rgb,fill=False);draw_line(x+6,y+6,x+9,y+9,rgb)
def draw_chip(x,y,label,key_hint,theme,active=False):
 theme=get_theme(theme);e=text_width(label,'sm',bold=True);g=text_width(key_hint,'sm',bold=True)if key_hint else 0;a=6;b=5 if key_hint else 0;f=a+e+b+g+a;h=theme['accent']if active else theme['accent_bg'];c=theme['sel_fg']if active else theme['accent'];d=theme['accent_bg']if active else theme['muted']
 if x>=0:
  fill_rrect(x,y,f,13,6,h);draw_text(x+a,y+3,label,c,'sm',bold=True)
  if key_hint:draw_text(x+a+e+b,y+3,key_hint,d,'sm',bold=True)
 return f
def draw_badge(x,y,text,bg_rgb,fg_rgb,size='sm',bold=True):w=text_width(text,size,bold=bold)+10;h=line_height(size)+2;fill_rrect(x,y,w,h,h//2,bg_rgb);draw_text(x+5,y+2,text,fg_rgb,size,bold=bold);return w
def draw_chrome_header(title,right_text,theme):
 theme=get_theme(theme);h=theme.get('head_bg',theme['bg']);i=theme.get('head_fg',theme['accent']);a=theme.get('head_muted',theme['muted']);fill_rect(0,0,SCREEN_W,HEADER_H,h);d=SCREEN_W-22;draw_rrect(d,4,15,8,2,a);fill_rect(d+15,6,2,4,a);fill_rect(d+2,6,11,4,a)
 if title:draw_text(8,4,str(title),a,'sm',bold=True,max_w=175)
 if right_text:
  e=str(right_text)
  if e in('2nd','ALPHA','alpha','A-LOCK'):c=theme.get('blue',theme['accent'])if e=='2nd' else theme['ok'];j=text_width(e,'sm',bold=True)+8;fill_rrect(d-6-j,2,j,12,4,c);draw_text(d-6-j+4,4,e,theme['sel_fg'],'sm',bold=True)
  elif e.startswith('FlowEvo'):
   b=e[7:];f=text_width('Flow','sm',bold=True);g=text_width('Evo','sm',bold=True);k=(text_width(b,'sm')+2)if b else 0;l=d-6-(f+1+g+k);draw_text(l,4,'Flow',a,'sm',bold=True);draw_text(l+f+1,4,'Evo',i,'sm',bold=True)
   if b:draw_text(l+f+1+g+2,4,b,a,'sm')
  else:draw_text(d-6,4,e,a,'sm',bold=True,align='right',max_w=115)
def _J(b):
 a=b.strip().lower()
 if a in('alg','algebra'):return 'x2'
 if a in('calc','calculus'):return 'int'
 if a in('trig',):return 'wave'
 if a in('sym','symbols'):return 'pi'
 if a in('forms','form'):return 'forms'
 if a in('more',):return 'more'
 return None
def draw_softkeys(labels,active_idx,theme):
 theme=get_theme(theme);f=SOFTKEY_Y;h=SOFTKEY_H;fill_rect(0,f,SCREEN_W,h,theme['bar_bg']);fill_rect(0,f,SCREEN_W,1,theme.get('bar_line',theme['border']));a=SCREEN_W//5
 for i in range(5):
  d=str(labels[i])if i<len(labels)and labels[i]is not None else '';j=i*a;b=(active_idx==i)
  if b:fill_rrect(j+2,f+1,a-4,h-2,4,theme['accent_bg']);fill_rect(j+6,f,a-12,2,theme['accent'])
  if not d:continue
  l=_J(d);c=theme['accent']if b else theme['bar_fg'];m=text_width(d,'sm',bold=b)
  if l is not None and m+13<=a-4:e=10;g=2;k=e+g+m;n=j+(a-k)//2;draw_icon(l,n,f+4,theme['accent']);draw_text(n+e+g,f+6,d,c,'sm',bold=b)
  else:draw_text(j+a//2,f+6,d,c,'sm',bold=b,align='center',max_w=a-6)
def draw_scrollbar(x,y,h,pos,visible,total,theme):
 if total<=visible or total<=0:return
 theme=get_theme(theme);fill_rect(x,y,2,h,theme['border']);b=max(12,(h*visible)//total);a=max(1,total-visible);c=y+((h-b)*min(pos,a))//a;fill_rect(x,c,2,b,theme['accent'])
def draw_popup_menu(x,y,items,sel_idx,theme,title=None):
 theme=get_theme(theme)
 if not items:return(x,y,0,0)
 a=[]
 for o in items:
  if isinstance(o,dict):a.append((str(o.get('label','')),str(o.get('hint','')),o.get('spec2d')))
  elif isinstance(o,(tuple,list)):q=str(o[0])if len(o)>0 else '';k=str(o[1])if len(o)>1 and o[1]is not None else '';G=o[2]if len(o)>2 else None;a.append((q,k,G))
  else:a.append((str(o),'',None))
 f=19;l=18 if title else 0;g=8;m=5;c=text_width(str(title),'sm',bold=True)+20 if title else 100
 for q,k,_ in a:
  F=text_width(q,'md')+(text_width(k,'sm')+14 if k else 0)+24
  if F>c:c=F
 p=min(SCREEN_W-16,max(124,c));w=SOFTKEY_Y-HEADER_H-8;r=max(1,(w-l-2*m)//f);h=min(len(a),r);B=l+h*f+2*m;n=int(x);t=int(y)
 if n+p>SCREEN_W-4:n=SCREEN_W-4-p
 if n<4:n=4
 if t+B>SOFTKEY_Y-2:t=SOFTKEY_Y-2-B
 if t<HEADER_H+2:t=HEADER_H+2
 z=max(0,min(sel_idx,len(a)-1));b=0
 if z>=h:b=z-h+1
 if b+h>len(a):b=max(0,len(a)-h)
 fill_rrect(n+2,t+2,p,B,6,theme.get('shadow',theme['border']));fill_rrect(n,t,p,B,6,theme['card_bg']);draw_rrect(n,t,p,B,6,theme['border']);C=t+m
 if title:draw_text(n+g,C+2,str(title),theme['muted'],'sm',bold=True,max_w=p-2*g);C+=l-3;fill_rect(n+6,C,p-12,1,theme['border']);C+=3
 j=6 if len(a)>h else 0
 for i in range(h):
  u=b+i;q,k,_=a[u];D=C+i*f;d=(u==z)
  if d:fill_rrect(n+4,D,p-8-j,f-1,4,theme['sel_bg'])
  v=theme['sel_fg']if d else theme['fg'];A=theme['accent_bg']if d else theme['muted'];s=str((u+1)%10)if u<10 else '';E=n+g+2
  if s:draw_text(E,D+5,s,v if d else theme['accent'],'sm',bold=True);E+=11
  e=p-(E-n)-g-j
  if k:H=text_width(k,'sm');draw_text(n+p-g-j,D+5,k,A,'sm',align='right',max_w=e//2);e-=min(H+8,e//2+4)
  draw_text(E,D+3,q,v,'md',bold=d,max_w=max(20,e))
 if len(a)>h:draw_scrollbar(n+p-5,C,h*f-2,b,h,len(a),theme)
 return(n,t,p,B)
_G={'return':'enter','exe':'enter','\r':'enter','\n':'enter','esc':'clear','escape':'clear','ac':'clear','delete':'del','backspace':'del','bs':'del','\x08':'del','\x7f':'del','y=':'f1','window':'f2','zoom':'f3','trace':'f4','graph':'f5','second':'2nd','shift':'2nd','sto->':'sto','store':'sto','x_var':'var_x','xt0n':'var_x','x,t,theta,n':'var_x','x2':'sq','x^2':'sq','square':'sq','(-)':'neg','chs':'neg','(':'lparen',')':'rparen',',':'comma','plus':'+','minus':'-','times':'*','mul':'*','div':'/','pow':'^','equal':'=','equals':'=','period':'.','dot':'.'};_H={1:'right',2:'left',3:'up',4:'down',5:'enter',8:'del',9:'clear',10:'del',13:'enter',27:'clear',64:'quit',127:'del',137:'f1',138:'f2',139:'f3',140:'f4',141:'f5',142:'mode',143:'math',144:'sto',145:'var_x',146:'2nd',147:'alpha',148:'sin',149:'cos',150:'tan',151:'ln',152:'log',153:'sq',154:'sqrt',155:'neg',156:'ans',157:'entry',158:'on'}
def normalize_key(raw):
 if raw is None or raw=='' or raw==0:return ''
 if isinstance(raw,int):
  if raw in _H:return _H[raw]
  if 32<=raw<=126:return normalize_key(chr(raw))
  return ''
 s=str(raw)
 if not s:return ''
 a=s.lower()
 if a in _G:return _G[a]
 if len(s)==1:
  if s in '0123456789.+-*/^=':return s
  if 'a'<=a<='z':return a
  if s in '[]{}<>:;!_ ':return s
  if s=='\u2212':return '-'
  if s=='\u00d7':return '*'
  if s=='\u00f7':return '/'
  if s=='\u03c0':return 'pi'
 return a
def read_key(blocking=True):
 c=_M()
 if c is None:return ''
 if blocking:
  a=getattr(c,'wait_key',None)or getattr(c,'get_key',None)
  if a is None:return ''
  while True:
   d=a();b=normalize_key(d)
   if b:return b
 else:
  a=getattr(c,'get_key',None)
  if a is None:return ''
  return normalize_key(a())

import math;import sys;_i='none';_A=None;_H=None;SCREEN_W=320;SCREEN_H=240;HEADER_H=16;SOFTKEY_Y=222;SOFTKEY_H=18;THEME_NAMES=['Paper','Night','Sand','Mint','Arctic','Ember','Rose','Grape','Forest']
def _E(s):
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
_I=_E('fhKc,98AC/>)_g+O1-[4aVSchhhhhhhhhhhh;MAJ1aY2]5CFY]9(D,JaaO@@1-[4fhKc1-[4C/>)_g+Od7+_/J8V1(X7-6SVeaB9OJ@V6N:MhYHP8(D3,9@D1)(=/1BHS=C0HH8.*GfXASB:hhgR<N:MhXX7-.:MhaB9OJ@V6J,Q58(((+3_aBa(1[-ACOCIZbC79X;P]SShhhheeECeeEA:B.g-N8??Wa?M-9fSCeZ^J8@5JfK_aBd79X9ACOCIZbCT^Qe(2[@LYW;G))05>.UJQfh/(a)XZF3Chhhhc7`]c7`]8MI7.@a^OE>f[+9*EL`+_?01/.3;YW;G(a)X>.UJQfh/VVd?-*@H1*=3BWdhheS<bKUMJOG+_,MNF:8Q4[5BG:U;E4S<bQd)GY4a<Tb;@dV1TUbh@?JJZZ=3BOG+_4K:b+UMJKfQL((((*^/4ZGhfg2gSbMZ=<7fH)^J9*PP2*I:6Z^55ZNeSAFaVXL[0);f9K/@HQSfW)>(QQI/4ZGfH)_dS1AZ=<5I9[D((((Zhf?A6;1ABNB+fTG0V=fbb5+:hhhhhg[Shg[SA_5h._R/d3Vc`?bcL?JUe1P+;Q>Jhf?AV=fbB_F,fTG0h4[62*0]1,4W;7hhhBFZ`_-5DCc9h=),EZHR5Lab>LH]<c>X`9`gC+,E5Gf==GfbYWgaC0KQhL4W;3c9hB>W`>-5D>-5D8(((+0=3YhehhcKW2aY=;f;^0eS<+a6-I0F7*LA5J:EURN>]<a3097g@`*eMhdfO_E_PGe=3Yf;^0gBTc<Y=;eS;;H((((Z')
def _w(a):o=a*67;b=_I;c=[(b[o+i],b[o+i+1],b[o+i+2])for i in range(0,66,3)];return{'bg':c[0],'fg':c[1],'muted':c[2],'accent':c[4],'accent_bg':c[5],'bar_bg':c[8],'bar_fg':c[9],'card_bg':c[7],'border':c[3],'sel_bg':c[4],'sel_fg':c[6],'error':c[12],'ok':c[10],'grid':c[3],'curve1':c[4],'curve2':c[12],'curve3':c[10],'curve4':c[14],'curve5':c[13],'shadow':c[11],'blue':c[15],'head_bg':c[16],'head_fg':c[17],'head_muted':c[18],'bar_line':c[19],'tile_bg':c[20],'dim_to':c[21],'dim_pct':b[o+66]}
class _z:
 def __init__(a):a._k=None;a._v=None
 def __contains__(a,k):return k in THEME_NAMES
 def __len__(a):return len(THEME_NAMES)
 def __iter__(a):return iter(THEME_NAMES)
 def keys(a):return THEME_NAMES
 def __getitem__(a,k):
  if k==a._k and a._v is not None:return a._v
  b=THEME_NAMES.index(k);v=_w(b);a._k=k;a._v=v;return v
 def get(a,k,default=None):
  if k in THEME_NAMES:return a[k]
  return default
THEMES=_z()
def get_theme(name_or_idx='Paper'):
 if isinstance(name_or_idx,dict):return name_or_idx
 if isinstance(name_or_idx,int):name_or_idx=THEME_NAMES[name_or_idx%len(THEME_NAMES)]
 return THEMES.get(name_or_idx,THEMES['Paper'])
def blend_rgb(c1,c2,t):
 if t<=0.0:return c1
 if t>=1.0:return c2
 return(int(c1[0]+(c2[0]-c1[0])*t),int(c1[1]+(c2[1]-c1[1])*t),int(c1[2]+(c2[2]-c1[2])*t),)
_m=False;_f=None;_d=0;_b=0;_a=SCREEN_W;_c=SCREEN_H
def get_backend():_g();return _i
def reset_backend():global _A,_i,_m,_f;_A=None;_i='none';_m=False;_f=None
def _g():
 global _A,_i,_m
 if _A is None:
  try:import ti_draw as td;_A=td;_i='ti_draw'
  except ImportError:
   try:import ti_plotlib as tp;import feplt;_A=feplt.PlotlibBackend(tp);_i='ti_plotlib'
   except ImportError:_i='none';return None
 if not _m and _A is not None:
  try:_A.use_buffer()
  except Exception:pass
  _m=True
 return _A
def _y():
 global _H
 if _H is None:
  try:import ti_system as ts;_H=ts
  except ImportError:return None
 return _H
def set_clip(x,y,w,h):global _d,_b,_a,_c;a=int(x);b=int(y);c=a+int(w);d=b+int(h);_d=0 if a<0 else(SCREEN_W if a>SCREEN_W else a);_b=0 if b<0 else(SCREEN_H if b>SCREEN_H else b);_a=0 if c<0 else(SCREEN_W if c>SCREEN_W else c);_c=0 if d<0 else(SCREEN_H if d>SCREEN_H else d)
def clear_clip():global _d,_b,_a,_c;_d=0;_b=0;_a=SCREEN_W;_c=SCREEN_H
def _n(b,a):
 global _f
 if a!=_f:b.set_color(int(a[0]),int(a[1]),int(a[2]));_f=a
def clear(rgb):
 global _f;a=_g();clear_clip()
 if a is None:return
 _f=None
 if hasattr(a,'clear_bg'):a.clear_bg(rgb);return
 _n(a,rgb);a.fill_rect(0,0,SCREEN_W,SCREEN_H)
def fill_rect(x,y,w,h,rgb):
 c=_g()
 if c is None:return
 a,b=int(x),int(y);d,e=min(_a,a+int(w)),min(_c,b+int(h));a,b=max(_d,a),max(_b,b)
 if d<=a or e<=b:return
 _n(c,rgb);c.fill_rect(a,b,d-a,e-b)
def draw_rect(x,y,w,h,rgb):
 x,y,w,h=int(x),int(y),int(w),int(h)
 if w<=0 or h<=0:return
 fill_rect(x,y,w,1,rgb)
 if h>1:fill_rect(x,y+h-1,w,1,rgb)
 if h>2:
  fill_rect(x,y+1,1,h-2,rgb)
  if w>1:fill_rect(x+w-1,y+1,1,h-2,rgb)
def fill_rrect(x,y,w,h,r,rgb):
 x,y,w,h,r=int(x),int(y),int(w),int(h),int(r)
 if w<=0 or h<=0:return
 if r<=0:fill_rect(x,y,w,h,rgb);return
 r=min(r,w//2,h//2)
 if h>2*r:fill_rect(x,y+r,w,h-2*r,rgb)
 d=r*r
 for j in range(r):
  c=r-j-0.5;a=max(0,r-int(math.sqrt(max(0.0,d-c*c))+0.5));b=w-2*a
  if b>0:fill_rect(x+a,y+j,b,1,rgb);fill_rect(x+a,y+h-1-j,b,1,rgb)
def draw_rrect(x,y,w,h,r,rgb):
 x,y,w,h,r=int(x),int(y),int(w),int(h),int(r)
 if w<=0 or h<=0:return
 if r<=0:draw_rect(x,y,w,h,rgb);return
 r=min(r,w//2,h//2)
 if w>2*r:fill_rect(x+r,y,w-2*r,1,rgb);fill_rect(x+r,y+h-1,w-2*r,1,rgb)
 if h>2*r:fill_rect(x,y+r,1,h-2*r,rgb);fill_rect(x+w-1,y+r,1,h-2*r,rgb)
 rr=r*r;a=[max(0,r-int(math.sqrt(max(0.0,rr-(r-j-0.5)**2))+0.5))for j in range(r)]
 for j in range(r):c=a[j];b=max(1,(a[j-1]if j>0 else r)-c);fill_rect(x+c,y+j,b,1,rgb);fill_rect(x+w-c-b,y+j,b,1,rgb);fill_rect(x+c,y+h-1-j,b,1,rgb);fill_rect(x+w-c-b,y+h-1-j,b,1,rgb)
def draw_line(x1,y1,x2,y2,rgb):
 b=_g()
 if b is None:return
 x1=int(x1);y1=int(y1);x2=int(x2);y2=int(y2)
 if x1==x2:f=y1 if y1<y2 else y2;h=y2 if y1<y2 else y1;fill_rect(x1,f,1,h-f+1,rgb);return
 if y1==y2:g=x1 if x1<x2 else x2;i=x2 if x1<x2 else x1;fill_rect(g,y1,i-g+1,1,rgb);return
 if(_d==0 and _b==0 and _a==SCREEN_W and _c==SCREEN_H):_n(b,rgb);b.draw_line(x1,y1,x2,y2);return
 def _code(x,y):
  c=0
  if x<_d:c|=1
  elif x>=_a:c|=2
  if y<_b:c|=4
  elif y>=_c:c|=8
  return c
 a=_code(x1,y1);d=_code(x2,y2)
 while True:
  if not(a|d):_n(b,rgb);b.draw_line(int(x1),int(y1),int(x2),int(y2));return
  if a&d:return
  e=a if a else d
  if e&8:x=x1+(x2-x1)*(_c-1-y1)/(y2-y1);y=_c-1
  elif e&4:x=x1+(x2-x1)*(_b-y1)/(y2-y1);y=_b
  elif e&2:y=y1+(y2-y1)*(_a-1-x1)/(x2-x1);x=_a-1
  else:y=y1+(y2-y1)*(_d-x1)/(x2-x1);x=_d
  if e==a:x1,y1=x,y;a=_code(x1,y1)
  else:x2,y2=x,y;d=_code(x2,y2)
def draw_circle(x,y,r,rgb,fill=False):
 f=_g()
 if f is None:return
 c=int(x);d=int(y);r=int(r)
 if r<=0:fill_rect(c,d,1,1,rgb);return
 if(c-r>=_d and c+r<_a and d-r>=_b and d+r<_c):
  _n(f,rgb)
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
 a=_g()
 if a is None:return
 try:a.paint_buffer()
 except Exception:pass
_D='πθ∞√∫∑≤≥≠→−×÷·′″²³▲▼◀▶≈±°…μσλΔ∂∪';_C=_E('4((((((((((H(H0*(H0((L(2*H((((((<(PG*HPG*H)8)(e<+H<F)-(A.H8,*Y4(<(X:-(H=,H]H(H0((((((+,*)(8,)(8*488*(H0*(H98((P,/X82(-(()(8G)(8(0H(((((*(H-(((((+X(((*((((((((4+8(,)(H0,*(I8+I,;-9L9+L(,+(8,)(86<(a9(8@0,)f8+I,))H,9+M(*)HP:/X0*<)e8/H,),8b8+I(F,9,9+M(G(80,*(H0<(a9,8a9,8b8+I,9+X,9+J(((X4((X4(08(*(((*(H-(((0,*(8*(-((()e(/X((8((0)(0,*()8+I,))H8()-(6,9D=-I(6<(a9,9e9,9-8/I,9/I,9/M(6,9(8,),6<)a9,9,9,9b8/Y(8/I(8/^(G,)(F,)(8<(a9,)D9,8b8,9,9/Y,9,;(/(H0*(H0/8(D*(H0**H98,90<.)8:,<(0*(H0*(H7<),C-9<9,9-8,9L=,Y,9,=(6,9,9,9,6<)a9,9a8,))8+I,9,9<:+=(F,9,F-)09<(a9,(a),8b8/X8,)(8,)-(9,9,9,9,6<),9,9,9*H98,9,9-9<C,=(9,8P,*I,9<),9*H8,)(98/X,*)(H8/[,/)(8,)(8/8(H0)(8*(8,Y)X,)(8,))^(,*I,(((((<(((((((()eX)(0((((((,((((a)+XL78(H0+HL1*8b((((/*(H0)]()(8D1*8L/8((()HL7*(E((X86)(8,),0/*8L1)X,.8(H0+HL1*8LH(H(*(H0*([0*((0*(H0,8(H0*8P4*HLH(H0*(H0*(=((()P=-9<=8(((+HL1*8M((((.*8L1)L06*8L1+HH08HD1*8L/(8-((((3+(H0*,((((D0)H,68(8,+H8,)(5((((1*8L1)^(((),9,8P,<(((,9,=-8Q((((1)H@1*<01*8L1)X,.8(((+X0,*(eY(X0*)(0*(Z,*(H0*(H0*48@*(H,*(HA8(((2-8(((-((()e2*HP;<(a9,9e9,8bX(((_:<L_(.(+)(8P.(H(884,)(8,)(Y8/Y(0)(H8/^(*)(H,(H(G<(H,(H80()f8(Ie,*)e8(.(()(0h(H8(<(((()e((()8(),2)(P9(-(()((G((8(4(((((@.(((H(80*(((((,(-*HP(((((8(@1(H87(()(+H,.(8a((-(()(aG/X((<((G/Xa,(()((84/+XD+(<(0+(a7+HX0<((2-8(2-8)8)(8G)(8(/[(*)80(((((@(((((((2H):,9,9,9a8,-((((e:,I04<)(0*(X2,9-8)(82*I,9/^(6(8e9,9,6<),9,9,9,8a');_G=_E('4((((((((((((*(*(H0*(H0((H1(*HP2((((((((@((:,Ke:7Y0:(-(,+I<<+H<=+H9H(+0])(H8,Z4(@(X:,HXB1:0E(*(*(H0((((((((Y(H8,)(8,)(8*488*(H0*(H0*)-((((P,/X82(()8(((,))e,)(((0H((((((((4*)-((((((/X(((((H((((((((((4+<(,)(H0,*(H8,.(F0:4M2;,I09b()(X,)(8,)(86@)aI(80,*)(H7_(F08,)+H,)09bH(H@2,J0h(H0*@+eH0+a)(8,I/N(F0*(g0:,I09bH7X,*)(80*)(8@)aI0:,F0:,I/N(F0:,I/X,)09aH(((+(X(((X4(08(((X4(((4*)-(((H80,(H,(H)8((((/X(G((((<((8*(8*)(H8(.(F08,*)(8()(9H/J,O2:LN0*,F@(X:0:,h0:,I0>(g0:,I7J,I0;bH/J,H0*(H0*,F@+XJ0:,I0:,J7-(G,)(8/I(8,)f8/Y(8,)a8,)(8@)aI0*(O0:,I/N(I0:,I7Z,I0:,X)X0*(H0*(H0/<(e*(H0*(I0:+.(I0J8P4*HL0J-8,)(8,)(8,)(G@*,[3:]I0:,I0>(I4:LM0Z,I0:-H/J,I0:,I0:,F@+aI0:,g0*(H0.(F0:,I0:,M0I^H7J,I0;aL0J,I@)aI0*(F(8,I/M(G)(8,)(8,)(9H0:,I0:,I0:,F@*,I0:,I,I04+.(I0:,I0:]U4Z-H0:,:,HX:,J,I@*,I,I04+(X4+.(h(80,*)(H0+eY)X8,)(8,)(8/<)(8*(H,(H0)(;,/(8,)(8,)(8E8)(P9((((((((<(((((((((((/[(,(H(((((((()8((((+H,7,9,7<)(8,)a9,9,9/M(((((6,9(8,8b8(8,)+Y,9,9,7<(((((a9/Y(9+L(+)(86)(8,)(9:((e9,9,9+X,6<)(8,)a9,9,9,:(*(((*(H0*(H4Z(H(*(H0*(H0,<)(8,),:/)09,:(*(H0*(H0*(H-H((((6J<M1:<M<(((()a9,9,9,=(((((6,9,9,8b:()a9,9,9/I(8<H(7,9,9,8e)(<(((((3+(H0*(I8((((+Y(6(9,68(8,)(a,)(8,(^(((((9,9,9,8f8((((,9,9*HP,@((((*,I0:]U,M(((((9*H82,9-:(),9,9,9+X,6<(((()e*)(H8/],+)(8,*(8,)(4I(H0*(H0*(H0*88X*(H0)(H0*+.(((((A1H(((()H((((7Y0:,I0K@)aI0:,h0:,I/P(((()NNAMN(()X(X8,),HP.(H(<84,)(8,)(80..(h0)(0)(H80+f8((0,*)(0)((G<((8*(8*)(H(/^(((H8G))e0,()X(((,(Oe*)(((@((((((h(((((-(((),2)(P9(()8(((,()e()(((4((((((.)H(((*()(H0((((((()()8P2((((((((8(@1(H87(((((,(6(8@)+H(((()H(((4/Keh((((@(((7[eF+((((-(((84/+XD+(8)8()(@/)aD.)((@(((.:@(.:@((-(()(8G)(8(/X)()HL1)H((((((D((((((((()<=-0(,9,9,9,F,))H((((/Z8L1*8@@)(0*(X4,I0I0>(4+)0:,J,I0;f8+H,)+Y,9,9,6@*,I0:,I0:,:+(');_s={'xs':(_C,8,1,1,7,2,10),'sm':(_C,8,1,1,7,2,11),'md':(_G,10,1,1,9,3,14),'lg':(_C,8,2,2,14,4,19),'xl':(_G,10,2,2,18,5,24)}
def _j(a):return _s.get(a,_s['md'])
def _o(a,c):
 o=ord(c)
 if 32<=o<=126:return(o-32)*a
 b=_D.find(c);return(95+b)*a if b>=0 else 31*a
def line_height(size='md'):return _j(size)[6]
def font_ascent(size='md'):return _j(size)[4]
def font_descent(size='md'):return _j(size)[5]
def text_width(s,size='md',bold=False):
 if not s:return 0
 c,a,f,e,_,_,_=_j(size);b=1 if bold else 0;w=0;n=len(s)
 for d in range(n):
  w+=(c[_o(a,s[d])]>>4)*f+b
  if d+1<n:w+=e
 return w
def _x(fbuf,stride,sc,ch,x,y,rgb,bold=False,italic=False):
 i=_o(stride,ch);l=fbuf[i];j=l>>4;n=l&15;d=stride-1;a=0;b=d-1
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
 s=str(s);b,a,l,e,_,_,_=_j(size)
 if max_w is not None and text_width(s,size,bold)>max_w:
  f='\u2026';p=text_width(f,size,bold);c=[];g=0;d=1 if bold else 0
  for m in s:
   o=(b[_o(a,m)]>>4)*l+d+(e if c else 0)
   if g+o+p>max_w:break
   c.append(m);g+=o
  s=''.join(c)+f
 j=text_width(s,size,bold);i=int(x)
 if align=='center':i-=j//2
 elif align=='right':i-=j
 q=int(y);n=len(s)
 for h in range(n):k=_x(b,a,l,s[h],i,q,rgb,bold=bold,italic=italic);i+=k+(e if h+1<n else 0)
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
 x,y=int(x),int(y)
 if name=='x2':draw_text(x,y+2,'x',rgb,'sm',italic=True);draw_text(x+5,y-1,'\u00b2',rgb,'sm')
 elif name=='int':_draw_integral_sign(x+1,y-1,7,12,rgb)
 elif name=='wave':
  e=(5,3,2,2,3,5,7,8,8,7,5)
  for i in range(10):draw_line(x+i,y+e[i],x+i+1,y+e[i+1],rgb)
 elif name=='pi':draw_text(x+1,y+1,'\u03c0',rgb,'sm',bold=True)
 elif name=='forms':
  for a,b,c,d in((0,3,8,3),(6,1,8,3),(6,5,8,3),(1,7,9,7),(1,7,3,5),(1,7,3,9)):draw_line(x+a,y+b,x+c,y+d,rgb)
 elif name=='more':
  for f in(0,4,8):fill_rect(x+f,y+4,2,2,rgb)
 elif name=='search':draw_circle(x+4,y+4,3,rgb,fill=False);draw_line(x+6,y+6,x+9,y+9,rgb)
def draw_chip(x,y,label,key_hint,theme,active=False):
 a=get_theme(theme);c=text_width(label,'sm',bold=True);e=text_width(key_hint,'sm',bold=True)if key_hint else 0;b=5 if key_hint else 0;d=12+c+b+e
 if x>=0:
  fill_rrect(x,y,d,13,6,a['accent']if active else a['accent_bg']);draw_text(x+6,y+3,label,a['sel_fg']if active else a['accent'],'sm',bold=True)
  if key_hint:draw_text(x+6+c+b,y+3,key_hint,a['accent_bg']if active else a['muted'],'sm',bold=True)
 return d
def draw_badge(x,y,text,bg_rgb,fg_rgb,size='sm',bold=True):w,h=text_width(text,size,bold=bold)+10,line_height(size)+2;fill_rrect(x,y,w,h,h//2,bg_rgb);draw_text(x+5,y+2,text,fg_rgb,size,bold=bold);return w
def draw_chrome_header(title,right_text,theme):
 c=get_theme(theme);a=c.get('head_muted',c['muted']);fill_rect(0,0,SCREEN_W,HEADER_H,c.get('head_bg',c['bg']));d=SCREEN_W-22;draw_rrect(d,4,15,8,2,a);fill_rect(d+15,6,2,4,a);fill_rect(d+2,6,11,4,a)
 if title:draw_text(8,4,str(title),a,'sm',bold=True,max_w=175)
 if right_text:
  e=str(right_text)
  if e in('2nd','ALPHA','alpha','A-LOCK'):f=text_width(e,'sm',bold=True)+8;fill_rrect(d-6-f,2,f,12,4,c.get('blue',c['accent'])if e=='2nd' else c['ok']);draw_text(d-2-f,4,e,c['sel_fg'],'sm',bold=True)
  elif e.startswith('FlowEvo'):
   b=e[7:];g,i=text_width('Flow','sm',bold=True),text_width('Evo','sm',bold=True);j=(text_width(b,'sm')+2)if b else 0;h=d-7-g-i-j;draw_text(h,4,'Flow',a,'sm',bold=True);draw_text(h+g+1,4,'Evo',c.get('head_fg',c['accent']),'sm',bold=True)
   if b:draw_text(h+g+3+i,4,b,a,'sm')
  else:draw_text(d-6,4,e,a,'sm',bold=True,align='right',max_w=115)
_B={'alg':'x2','algebra':'x2','calc':'int','calculus':'int','trig':'wave','sym':'pi','symbols':'pi','forms':'forms','form':'forms','more':'more'}
def draw_softkeys(labels,active_idx,theme):
 c=get_theme(theme);d,h,e=SOFTKEY_Y,SOFTKEY_H,SCREEN_W//5;fill_rect(0,d,SCREEN_W,h,c['bar_bg']);fill_rect(0,d,SCREEN_W,1,c.get('bar_line',c['border']))
 for i in range(5):
  a=str(labels[i])if i<len(labels)and labels[i]is not None else '';f,b=i*e,(active_idx==i)
  if b:fill_rrect(f+2,d+1,e-4,h-2,4,c['accent_bg']);fill_rect(f+6,d,e-12,2,c['accent'])
  if not a:continue
  g=_B.get(a.strip().lower());j,k=c['accent']if b else c['bar_fg'],text_width(a,'sm',bold=b)
  if g is not None and k+13<=e-4:l=f+(e-12-k)//2;draw_icon(g,l,d+4,c['accent']);draw_text(l+12,d+6,a,j,'sm',bold=b)
  else:draw_text(f+e//2,d+6,a,j,'sm',bold=b,align='center',max_w=e-6)
def draw_scrollbar(x,y,h,pos,visible,total,theme):
 if total<=visible or total<=0:return
 theme=get_theme(theme);fill_rect(x,y,2,h,theme['border']);b=max(12,(h*visible)//total);a=max(1,total-visible);c=y+((h-b)*min(pos,a))//a;fill_rect(x,c,2,b,theme['accent'])
def draw_popup_menu(x,y,items,sel_idx,theme,title=None):import fepop;return fepop._draw_popup_menu(x,y,items,sel_idx,theme,title)
def _fmt_short(v,sig=5):
 if v is None:return 'none'
 try:
  if math.isnan(v)or math.isinf(v):return 'undef'
 except Exception:return str(v)
 if abs(v)<1e-11:return '0'
 a=abs(v)
 if a>=1e6 or a<1e-4:return('{0:.'+str(max(1,sig-1))+'e}').format(v).replace('e+0','e').replace('e+','e').replace('e-0','e-')
 s=('{0:.'+str(max(0,min(5,sig-1-int(math.floor(math.log10(a))))))+'f}').format(v)
 if '.' in s:s=s.rstrip('0').rstrip('.')
 return '0' if s=='-0' else s
def _draw_pack_missing(hdr,feature,th):import fepop;fepop._draw_pack_missing(hdr,feature,th)
_p={'return':'enter','exe':'enter','\r':'enter','\n':'enter','esc':'clear','escape':'clear','ac':'clear','delete':'del','backspace':'del','bs':'del','\x08':'del','\x7f':'del','y=':'f1','window':'f2','zoom':'f3','trace':'f4','graph':'f5','second':'2nd','shift':'2nd','sto->':'sto','store':'sto','x_var':'var_x','xt0n':'var_x','x,t,theta,n':'var_x','x2':'sq','x^2':'sq','square':'sq','(-)':'neg','chs':'neg','(':'lparen',')':'rparen',',':'comma','plus':'+','minus':'-','times':'*','mul':'*','div':'/','pow':'^','equal':'=','equals':'=','period':'.','dot':'.'};_q={1:'right',2:'left',3:'up',4:'down',5:'enter',8:'del',9:'clear',10:'del',13:'enter',27:'clear',64:'quit',127:'del',137:'f1',138:'f2',139:'f3',140:'f4',141:'f5',142:'mode',143:'math',144:'sto',145:'var_x',146:'2nd',147:'alpha',148:'sin',149:'cos',150:'tan',151:'ln',152:'log',153:'sq',154:'sqrt',155:'neg',156:'ans',157:'entry',158:'on'}
def normalize_key(raw):
 if raw is None or raw=='' or raw==0:return ''
 if isinstance(raw,int):
  if raw in _q:return _q[raw]
  if 32<=raw<=126:return normalize_key(chr(raw))
  return ''
 s=str(raw)
 if not s:return ''
 a=s.lower()
 if a in _p:return _p[a]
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
 c=_y()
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

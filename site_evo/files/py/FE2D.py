import feui;_H={'xl':'md','lg':'sm','md':'sm','sm':'xs','xs':'xs'};_J={'xl':'lg','lg':'md','md':'sm','sm':'sm','xs':'xs'};_D=('d','O');_q={'pi':'\u03c0','oo':'\u221e','inf':'\u221e','infinity':'\u221e','theta':'\u03b8','mu':'\u03bc','sigma':'\u03c3','lambda':'\u03bb','Delta':'\u0394','<=':'\u2264','>=':'\u2265','!=':'\u2260','->':'\u2192','=>':'\u2192','+-':'\u00b1','...':'\u2026','approx':'\u2248'};_I=('+','-','\u2212','=','<','>','<=','>=','!=','\u2264','\u2265','\u2260','->','=>','\u2192',':=','\u00b1','\u00d7','\u00f7','\u2248',)
class MathBox:
 __slots__=('kind','size','w','h','ascent','descent','data','children')
 def __init__(a,kind,size,w,ascent,descent,data=None,children=None):a.kind=kind;a.size=size;a.w=int(w);a.ascent=int(ascent);a.descent=int(descent);a.h=a.ascent+a.descent;a.data=data;a.children=children if children is not None else[]
 def __getitem__(a,key):return getattr(a,key)
 def get(a,key,default=None):return getattr(a,key,default)
def _i(s):
 if s is None:return('row',[])
 if isinstance(s,MathBox):return s
 if isinstance(s,tuple):return s
 return('sym',str(s))
def _p(a):
 if a is None:return True
 if not isinstance(a,tuple)or len(a)==0:return False
 c=a[0]
 if c=='row':
  b=a[1]
  if not b:return True
  if len(b)==1 and isinstance(b[0],tuple)and b[0][0]=='caret':return True
  return False
 if c in('sym','num','op')and not a[1]:return True
 return False
def _y(a):
 if not isinstance(a,tuple)or not a:return False
 if a[0]=='caret':return True
 if a[0]=='row':
  for c in a[1]:
   if isinstance(c,tuple)and c and c[0]=='caret':return True
 return False
def _G(text):
 if text in _q:return _q[text]
 if len(text)==1 and text=="'":return '\u2032'
 if text=="''":return '\u2033'
 if text=='-':return '\u2212'
 if '-' in text and not any(c in text for c in(' ',)):text=text.replace('->','\u2192')
 return text
def _B(b,a):
 if b in _D:return False
 if a=='\u03b8':return True
 if len(a)==1:
  o=ord(a)
  if(65<=o<=90)or(97<=o<=122):return True
 return False
def _s(a):b=feui.font_ascent(a);return(b*42)//100
def layout_2d(spec2d,size='md'):
 if isinstance(spec2d,MathBox):return spec2d
 a=_i(spec2d)
 if not isinstance(a,tuple)or len(a)==0:return MathBox('empty',size,0,feui.font_ascent(size),feui.font_descent(size))
 t=a[0];l=feui.font_ascent(size);h=feui.font_descent(size);m=_H.get(size,'xs');al=_J.get(size,'sm')
 if t=='num':av=str(a[1]).replace('-','\u2212');w=feui.text_width(av,size);return MathBox('text',size,w,l,h,(av,False))
 if t=='sym':K=str(a[1]);q=_G(K);it=_B(K,q);w=feui.text_width(q,size)+(1 if it else 0);return MathBox('text',size,w,l,h,(q,it))
 if t=='op':
  K=str(a[1])
  if K=='-':q='\u2212'
  elif K=='*':q='\u00b7'
  elif K=="'":q='\u2032'
  elif K=="''":q='\u2033'
  else:q=_q.get(K,K)
  X=0;Y=0
  if K in _I or q in _I:p=3 if size in('lg','xl')else 2;X=p;Y=p
  elif K=='*' or q=='\u00b7':X=1;Y=1
  elif K in(',',';'):Y=3 if size in('lg','xl')else 2
  w=X+feui.text_width(q,size)+Y;return MathBox('op',size,w,l,h,(q,X))
 if t=='caret':cw=2;return MathBox('caret',size,cw,l+1,h,None)
 if t=='row':
  aw=a[1]
  if not aw:return MathBox('row',size,0,l,h,None,[])
  T=[];x=0;am=l;an=h;G=None;n=True
  for it in aw:
   if(n and isinstance(it,tuple)and len(it)>=2 and it[0]=='op' and str(it[1])in('-','\u2212','+')):q='\u2212' if str(it[1])=='-' else str(it[1]);b=MathBox('op',size,feui.text_width(q,size)+1,l,h,(q,0))
   else:b=layout_2d(it,size)
   if G is not None and b.kind not in('caret','op')and G not in('caret','op'):
    if x>0:x+=1
   T.append((x,0,b));x+=b.w
   if b.ascent>am:am=b.ascent
   if b.descent>an:an=b.descent
   G=b.kind
   if isinstance(it,tuple)and it and it[0]=='caret':pass
   elif isinstance(it,tuple)and len(it)>=2 and it[0]=='op':aO=str(it[1]).strip();n=aO not in(')',']','}','!',"'","''",'\u2032','\u2033')
   else:n=False
  return MathBox('row',size,x,am,an,None,T)
 if t in('paren','bracket','brace'):
  v=layout_2d(a[1],size);a9=a[2]if len(a)>2 else('(' if t=='paren' else('[' if t=='bracket' else '{'));bi=a[3]if len(a)>3 else(')' if t=='paren' else(']' if t=='bracket' else '}'));pa=max(l,v.ascent+1);pd=max(h,v.descent+1);ph=pa+pd;aP=l+h
  if ph<=aP+3:pw=feui.text_width(a9,size)+1
  else:pw=6 if size in('lg','xl')else(5 if ph>24 else 4)
  y=pw+v.w+pw;return MathBox('delim',size,y,pa,pd,(a9,bi,pw),[(pw,0,v)])
 if t=='abs':v=layout_2d(a[1],size);pa=max(l,v.ascent+1);pd=max(h,v.descent+1);bw=4 if size in('lg','xl')else 3;return MathBox('abs',size,bw+v.w+bw,pa,pd,bw,[(bw,0,v)])
 if t=='frac':az=layout_2d(a[1],al);aA=layout_2d(a[2],al);z=2 if size in('lg','xl')else 1;aB=2;a_=3 if size in('lg','xl')else 2;L=max(az.w,aA.w);Z=L+2*a_;y=Z+2;ax=_s(size);M=-ax-z//2;aC=M+z;aD=M-aB-az.descent;aE=aC+aB+aA.ascent;a0=1+(Z-az.w)//2;a1=1+(Z-aA.w)//2;fa=max(l,-(aD-az.ascent));fd=max(h,aE+aA.descent);return MathBox('frac',size,y,fa,fd,(1,M,Z,z),[(a0,aD,az),(a1,aE,aA)])
 if t=='pow':u=layout_2d(a[1],size);aQ=layout_2d(a[2],m);N=(l*55)//100;U=u.ascent-(l*35)//100;H=U if U>N else N;a2=-H;pa=max(u.ascent,H+aQ.ascent);pd=max(u.descent,aQ.descent-H);aF=1;return MathBox('pow',size,u.w+aF+aQ.w,pa,pd,None,[(0,0,u),(u.w+aF,a2,aQ)])
 if t=='sub':u=layout_2d(a[1],size);aR=layout_2d(a[2],m);O=max((l*35)//100,u.descent+1);sa=max(u.ascent,aR.ascent-O);sd=max(u.descent,O+aR.descent);return MathBox('sub',size,u.w+1+aR.w,sa,sd,None,[(0,0,u),(u.w+1,O,aR)])
 if t=='sqrt':
  ao=layout_2d(a[1],size);k=a[2]if len(a)>2 else None;z=2 if size in('lg','xl')else 1;P=2;rw=9 if size in('lg','xl')else 7;e=None;I=0
  if k is not None and not _p(k):
   e=layout_2d(k,m)
   if e.w>rw-3:I=e.w-(rw-3)
  elif k is not None and isinstance(k,tuple)and k[0]=='box':
   e=layout_2d(k,m)
   if e.w>rw-3:I=e.w-(rw-3)
  ra=max(l,ao.ascent)+P+z;rd=max(h,ao.descent);d=[(I+rw+1,0,ao)]
  if e is not None:
   ix=I+rw-3-e.w
   if ix<0:ix=0
   iy=-(ra//2)-e.descent+1
   if-(iy-e.ascent)>ra:ra=-(iy-e.ascent)
   d.append((ix,iy,e))
  y=I+rw+1+ao.w+2;return MathBox('sqrt',size,y,ra,rd,(I,rw,-(max(l,ao.ascent)+P+z),max(l,ao.ascent)+P+z+rd,z,ao.w+3),d)
 if t=='int':
  i=layout_2d(a[1],size);g=a[2]if len(a)>2 else('sym','x');s=a[3]if len(a)>3 else None;A=a[4]if len(a)>4 else None;ah=layout_2d(g,size);aG=layout_2d(('sym','d'),size);sw=10 if size in('lg','xl')else 8;ia=max(l+4,i.ascent+3);aH=max(h+4,i.descent+3);d=[];x=sw;J=0
  if A is not None:
   V=layout_2d(A,m);aI=-ia+V.ascent
   if-(aI-V.ascent)>ia:ia=-(aI-V.ascent)
   d.append((x+1,aI,V))
   if V.w+1>J:J=V.w+1
  if s is not None:
   W=layout_2d(s,m);aJ=aH-W.descent
   if aJ+W.descent>aH:aH=aJ+W.descent
   d.append((x,aJ,W))
   if W.w>J:J=W.w
  x+=(J+3)if J else 2;d.append((x,0,i));x+=i.w+(3 if size in('lg','xl')else 2);d.append((x,0,aG));x+=aG.w+1;d.append((x,0,ah));x+=ah.w+1;return MathBox('int',size,x,ia,aH,(sw,-ia,ia+aH),d)
 if t=='sum':
  i=layout_2d(a[1],size);g=a[2]if len(a)>2 else None;s=a[3]if len(a)>3 else None;A=a[4]if len(a)>4 else None;_=20 if size in('lg','xl')else(15 if size=='md' else 12);ap=(_*3)//4;ax=_s(size);B=-ax-_//2;ai=B+_;j=None
  if s is not None and g is not None:aS=('row',[_i(g),('op','='),_i(s)]);j=layout_2d(aS,m)
  elif s is not None:j=layout_2d(s,m)
  o=layout_2d(A,m)if A is not None else None;f=ap
  if j is not None and j.w>f:f=j.w
  if o is not None and o.w>f:f=o.w
  d=[];sa=max(l,-B,i.ascent);sd=max(h,ai,i.descent)
  if o is not None:
   hy=B-2-o.descent;d.append(((f-o.w)//2,hy,o))
   if-(hy-o.ascent)>sa:sa=-(hy-o.ascent)
  if j is not None:
   ly=ai+2+j.ascent;d.append(((f-j.w)//2,ly,j))
   if ly+j.descent>sd:sd=ly+j.descent
  bx=f+(4 if size in('lg','xl')else 3);d.append((bx,0,i));return MathBox('sum',size,bx+i.w,sa,sd,((f-ap)//2,B,ap,_),d)
 if t=='lim':
  i=layout_2d(a[1],size);g=a[2]if len(a)>2 else('sym','x');au=a[3]if len(a)>3 else('num','0');aj=a[4]if len(a)>4 else None;C=layout_2d(('sym','lim'),size);aq=_i(au)
  if aj in('+','-'):aq=('pow',aq,('sym','\u2212' if aj=='-' else '+'))
  Q=layout_2d(('row',[_i(g),('op','->'),aq]),m);f=max(C.w,Q.w);uy=h+1+Q.ascent;la=max(l,C.ascent,i.ascent);ld=max(h,uy+Q.descent,i.descent);bx=f+3;d=[((f-C.w)//2,0,C),((f-Q.w)//2,uy,Q),(bx,0,i)];return MathBox('row',size,bx+i.w,la,ld,None,d)
 if t=='deriv':
  i=layout_2d(a[1],size);g=a[2]if len(a)>2 else('sym','x');aa=a[3]if len(a)>3 else 1
  if aa and aa>1:aK=('pow',('sym','d'),('num',str(aa)));aL=('row',[('sym','d'),('pow',_i(g),('num',str(aa)))])
  else:aK=('sym','d');aL=('row',[('sym','d'),_i(g)])
  D=layout_2d(('frac',aK,aL),size);E=a[1]
  if isinstance(E,tuple)and E and E[0]not in('paren','bracket','box'):i=layout_2d(('bracket',E),size)
  aB=2;da=max(D.ascent,i.ascent);dd=max(D.descent,i.descent);return MathBox('row',size,D.w+aB+i.w,da,dd,None,[(0,0,D),(D.w+aB,0,i)])
 if t=='logb':ab=layout_2d(a[1],m);ac=layout_2d(('paren',a[2]),size);ad=layout_2d(('sym','log'),size);aV=max((l*35)//100,2);la=max(ad.ascent,ac.ascent);ld=max(ad.descent,aV+ab.descent,ac.descent);x1=ad.w+1;x2=x1+ab.w+1;return MathBox('row',size,x2+ac.w,la,ld,None,[(0,0,ad),(x1,aV,ab),(x2,0,ac)])
 if t=='mat':
  rows=a[1]
  if not rows:return MathBox('row',size,0,l,h)
  nrows=len(rows);ae=max(len(r)for r in rows);aW=[];f=[0]*ae;row_a=[l]*nrows;row_d=[h]*nrows;aM=al if nrows>=2 else size
  for r in range(nrows):
   aX=[]
   for c in range(ae):
    aT=rows[r][c]if c<len(rows[r])else('num','0');cb=layout_2d(aT,aM);aX.append(cb)
    if cb.w>f[c]:f[c]=cb.w
    if cb.ascent>row_a[r]:row_a[r]=cb.ascent
    if cb.descent>row_d[r]:row_d[r]=cb.descent
   aW.append(aX)
  aY=7 if size in('lg','xl')else 5;aZ=3;R=sum(row_a[r]+row_d[r]for r in range(nrows))+aZ*(nrows-1);ax=_s(size);af=-ax-R//2;bw=5 if size in('lg','xl')else 4;d=[];cy=af
  for r in range(nrows):
   bl=cy+row_a[r];cx=bw+1
   for c in range(ae):cb=aW[r][c];d.append((cx+(f[c]-cb.w)//2,bl,cb));cx+=f[c]+aY
   cy+=row_a[r]+row_d[r]+aZ
  L=sum(f)+aY*max(0,ae-1)+2;ma=max(l,-af+1);md=max(h,af+R+1);return MathBox('mat',size,bw+L+bw,ma,md,(bw,af,R),d)
 if t=='box':
  ar=str(a[1])if len(a)>1 and a[1]else '';S=a[2]if len(a)>2 else None;ak=bool(a[3])if len(a)>3 else False;a3=_p(S);a4=_y(S)
  if a3:at=m;lw=feui.text_width(ar,at)if ar else 0;a5=10 if size in('lg','xl')else 8;bw=max(a5,lw+4);ba=l+1;bd=h+1;return MathBox('empty_box',size,bw,ba,bd,(ar,at,ak,a4),[])
  F=layout_2d(S,size);return MathBox('filled_box',size,F.w,F.ascent,F.descent,ak,[(0,0,F)])
 av=str(a);return MathBox('text',size,feui.text_width(av,size),l,h,(av,False))
def layout_2d_fit(spec2d,max_w,max_h,preferred='lg'):
 a=('xl','lg','md','sm','xs');d=0
 for i in range(len(a)):
  if a[i]==preferred:d=i;break
 e=None;c=a[-1]
 for i in range(d,len(a)):
  f=a[i];b=layout_2d(spec2d,f);e=b;c=f
  if b.w<=max_w and b.h<=max_h:return b,f
 return e,c
def _n(x,a,j,h,b,f):
 if h<=14:k='(' if b else ')';feui.draw_text(x,a+(h-feui.line_height('sm'))//2,k,f,'sm');return
 e=x+1 if b else x+j-2;g=x+j-1 if b else x;c=min(6,h//4);feui.fill_rect(e,a+c,1,max(1,h-2*c),f)
 if h>=26:d=h//4;i=e+(1 if b else-1);feui.fill_rect(i,a+d,1,h-2*d,f)
 feui.draw_line(e,a+c,g,a,f);feui.draw_line(e,a+h-1-c,g,a+h-1,f)
def _f(x,b,d,h,a,c):e=x+1 if a else x+d-2;feui.fill_rect(e,b,1,h,c);f=e if a else x;feui.fill_rect(f,b,d-1,1,c);feui.fill_rect(f,b+h-1,d-1,1,c)
def _j(x,a,i,h,b,c):e=x+i//2;d=x+i-1 if b else x;f=x if b else x+i-1;g=a+h//2;feui.draw_line(d,a,e,a+2,c);feui.draw_line(e,a+2,e,g-2,c);feui.draw_line(e,g-2,f,g,c);feui.draw_line(f,g,e,g+2,c);feui.draw_line(e,g+2,e,a+h-3,c);feui.draw_line(e,a+h-3,d,a+h-1,c)
def _x(x,a,c,h,b):d=a+h-1;e=a+h//2;f=x+(c*58)//100;feui.fill_rect(x,a,c,1,b);feui.fill_rect(x+c-1,a,1,3,b);feui.draw_line(x,a,f,e,b);feui.draw_line(x+1,a,f+1,e,b);feui.draw_line(f,e,x,d,b);feui.fill_rect(x,d,c,1,b);feui.fill_rect(x+c-1,d-2,1,3,b)
def draw_2d(x,y_baseline,box,fg_rgb,theme=None):
 if isinstance(box,tuple):box=layout_2d(box)
 if box is None:return
 if theme is None:theme=feui.THEMES['Paper']
 q=theme['accent'];r=theme['accent_bg'];w=theme['muted'];s=theme['border'];x=int(x);d=int(y_baseline);k=box.kind
 if k=='text':J,O=box.data;feui.draw_text_baseline(x,d,J,fg_rgb,size=box.size,italic=O);return
 if k=='op':H,y=box.data;feui.draw_text_baseline(x+y,d,H,fg_rgb,size=box.size);return
 if k=='caret':feui.fill_rect(x,d-box.ascent,2,box.h,q);return
 if k=='empty_box':
  e,c,i,z=box.data;v=x;A=d-box.ascent;n=box.w;B=box.h
  if i:feui.fill_rrect(v,A,n,B,2,r);feui.draw_rrect(v,A,n,B,2,q)
  else:feui.draw_rrect(v,A,n,B,2,q if e else s)
  if e:P=feui.text_width(e,c);Q=feui.font_ascent(c)+feui.font_descent(c);feui.draw_text(v+(n-P)//2,A+(B-Q)//2,e,w,size=c,italic=True)
  if z or i:f=v+2 if e else v+n//2-1;feui.fill_rect(f,A+2,2,max(4,B-4),q)
  return
 if k=='filled_box':
  for f,j,l in box.children:draw_2d(x+f,d+j,l,fg_rgb,theme)
  return
 if k=='delim':
  C,K,p=box.data;b=d-box.ascent;D=box.h;t=feui.font_ascent(box.size)+feui.font_descent(box.size)
  if D<=t+3:feui.draw_text_baseline(x,d,C,fg_rgb,size=box.size);feui.draw_text_baseline(x+box.w-p+1,d,K,fg_rgb,size=box.size)
  elif C=='(':_n(x,b,p,D,True,fg_rgb);_n(x+box.w-p,b,p,D,False,fg_rgb)
  elif C=='[':_f(x,b,p,D,True,fg_rgb);_f(x+box.w-p,b,p,D,False,fg_rgb)
  else:_j(x,b,p,D,True,fg_rgb);_j(x+box.w-p,b,p,D,False,fg_rgb)
  for f,j,l in box.children:draw_2d(x+f,d+j,l,fg_rgb,theme)
  return
 if k=='abs':
  n=box.data;b=d-box.ascent;m=2 if box.size in('lg','xl')else 1;feui.fill_rect(x+n//2,b,m,box.h,fg_rgb);feui.fill_rect(x+box.w-n//2-m,b,m,box.h,fg_rgb)
  for f,j,l in box.children:draw_2d(x+f,d+j,l,fg_rgb,theme)
  return
 if k=='frac':
  v,A,n,B=box.data;feui.fill_rect(x+v,d+A,n,B,fg_rgb)
  for f,j,l in box.children:draw_2d(x+f,d+j,l,fg_rgb,theme)
  return
 if k=='sqrt':
  E,I,a,o,F,G=box.data;u=x+E;L=d+a;g=L+o-1;h=g-max(3,o//3);feui.draw_line(u,h+1,u+2,h,fg_rgb);feui.draw_line(u+2,h,u+I//2,g,fg_rgb);feui.draw_line(u+3,h,u+I//2+1,g,fg_rgb);feui.draw_line(u+I//2,g,u+I,L,fg_rgb);feui.fill_rect(u+I,L,G,F,fg_rgb)
  for f,j,l in box.children:draw_2d(x+f,d+j,l,fg_rgb,theme)
  return
 if k=='int':
  M,a,R=box.data;feui._draw_integral_sign(x,d+a,M,R,fg_rgb)
  for f,j,l in box.children:draw_2d(x+f,d+j,l,fg_rgb,theme)
  return
 if k=='sum':
  S,a,M,T=box.data;_x(x+S,d+a,M,T,fg_rgb)
  for f,j,l in box.children:draw_2d(x+f,d+j,l,fg_rgb,theme)
  return
 if k=='mat':
  n,a,N=box.data;_f(x,d+a,n,N,True,fg_rgb);_f(x+box.w-n,d+a,n,N,False,fg_rgb)
  for f,j,l in box.children:draw_2d(x+f,d+j,l,fg_rgb,theme)
  return
 for f,j,l in box.children:draw_2d(x+f,d+j,l,fg_rgb,theme)
def draw_2d_top(x,y_top,box,fg_rgb,theme=None):
 if isinstance(box,tuple):box=layout_2d(box)
 if box is None:return
 draw_2d(x,int(y_top)+box.ascent,box,fg_rgb,theme=theme)
def fit_layout_2d(spec,max_w,pref='md',max_h=80):
 try:b,a=layout_2d_fit(spec,max_w,max_h,preferred=pref);return b,a,b.w,b.h
 except Exception:pass
 try:b=layout_2d(spec,pref);return b,pref,b.w,b.h
 except Exception:return None,'sm',0,12
def draw_spec2d_top(spec,x,y,max_w,fg,th,pref_size='md',align='left',max_h=80):
 b,_,w,h=fit_layout_2d(spec,max_w,pref_size,max_h)
 if b is None:return 0,12
 a=x+(max_w-w)//2 if align=='center' else(x+max_w-w if align=='right' else x)
 if a<2:a=2
 try:draw_2d_top(a,y,b,fg,th)
 except Exception:pass
 return w,h

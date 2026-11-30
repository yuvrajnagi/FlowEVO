import math;import fecore as fc;from fecore import(Int,Rat,Flt,Sym,Add,Pow,Call,Rel,Vec,Mat,Lst,Str,ZERO,ONE,NEG_ONE,TWO,HALF,PI,E,I,OO,NEG_OO,UNDEF,igcd,ilcm,isqrt_floor,iroot_exact,is_num,is_exact_num,is_zero,is_one,is_neg_one,is_neg_num,is_inf,num_as_rat,num_val,mk_rat,mk_mul,mk_add,has_sym,free_vars,subst,expr_size,eval_call_basic,_split_coeff);from feparse import(eval_complex,eval_num_ast as eval_num,to_str,expr_to_poly_1var,poly1_mul,poly1_deg,poly1_divmod,poly1_gcd,poly1_to_expr,expr_to_mpoly,mpoly_to_expr,_r_add,_r_sub,_r_mul,_r_div,_monom_mul)
def _c(n,*a):return Call(n,a)
_P=Pow;_ec=eval_call_basic;_hv=has_sym;_fv=free_vars;_sb=subst;_p1=expr_to_poly_1var;_z=is_zero;_o=is_one;_in=is_inf;_nm=is_num;_em=is_exact_num;_ng=is_neg_num;_no=is_neg_one;_mr=mk_rat;_ma=mk_add;_mm=mk_mul;_en=eval_num
def _pick_var(e,default='x'):
 a=_fv(e)
 if not a or default in a:return default
 for c in('x','t','y','n','u','theta'):
  if c in a:return c
 return sorted(a)[0]
def _x(a,b):
 if a.tag=='add' and b.tag=='add':return _ma([t1*t2 for t1 in a.terms for t2 in b.terms])if len(a.terms)*len(b.terms)<=200 else a*b
 if a.tag=='add':return _ma([t*b for t in a.terms])
 if b.tag=='add':return _ma([a*t for t in b.terms])
 return a*b
def expand_expr(e):
 t=e.tag
 if t in('int','rat','flt','sym','str'):return e
 if t=='add':return _ma([expand_expr(x)for x in e.terms])
 if t=='pow':
  b,c=expand_expr(e.base),expand_expr(e.exp)
  if b.tag=='add' and c.tag=='int' and 2<=c.v<=16:
   acc=b
   for _ in range(c.v-1):acc=_x(acc,b)
   return acc
  return b**c
 if t=='mul':
  h,g=[],[]
  for f in e.factors:d=expand_expr(f);(g if(d.tag=='pow' and _em(d.exp)and _ng(d.exp))else h).append(d)
  acc=ONE
  for f in h:acc=_x(acc,f)
  if not g:return acc
  dp=_mm(g);return _ma([x*dp for x in acc.terms])if acc.tag=='add' else acc*dp
 if t=='call':return _ec(e.name,tuple(expand_expr(a)for a in e.args))
 if t=='rel':return Rel(e.op,expand_expr(e.lhs),expand_expr(e.rhs))
 return e
_ex=expand_expr
def _af(e):
 t=e.tag
 if t=='rat':return(Int(e.p),Int(e.q))
 if t in('int','flt','sym','str'):return(e,ONE)
 if t=='pow':
  if _em(e.exp)and _ng(e.exp):return(ONE,e.base**(-e.exp))
  if e.exp.tag=='int' and e.exp.v>0:
   h,d=_af(e.base)
   if not _o(d):return(h**e.exp,d**e.exp)
  return(e,ONE)
 if t=='mul':
  a,b=ONE,ONE
  for f in e.factors:i,j=_af(f);a,b=a*i,b*j
  return(a,b)
 if t=='add':
  a,b=ZERO,ONE
  for x in e.terms:
   g,c=_af(x)
   if c==b:a=a+g
   else:a,b=_x(a,c)+_x(g,b),b*c
  return(a,b)
 return(e,ONE)
def _cf(num,den):
 if _z(num):return(ZERO,ONE)
 if _o(den):return(num,ONE)
 if num==den:return(ONE,ONE)
 if num==-den:return(NEG_ONE,ONE)
 e=_fv(num)|_fv(den)
 if len(e)==1:
  v=next(iter(e));pn,pd=_p1(num,v),_p1(den,v)
  if pn is not None and pd:
   g=poly1_gcd(pn,pd)
   if poly1_deg(g)>=1:pn,_=poly1_divmod(pn,g);pd,_=poly1_divmod(pd,g)
   ld=1
   for c in list(pn.values())+list(pd.values()):ld=ilcm(ld,c[1])
   inp={d:c[0]*(ld//c[1])for d,c in pn.items()};idp={d:c[0]*(ld//c[1])for d,c in pd.items()};gc=0
   for c in list(inp.values())+list(idp.values()):gc=igcd(gc,c)
   if gc>1:inp={d:c//gc for d,c in inp.items()};idp={d:c//gc for d,c in idp.items()}
   if idp and idp[max(idp.keys())]<0:inp={d:-c for d,c in inp.items()};idp={d:-c for d,c in idp.items()}
   return(poly1_to_expr({d:(c,1)for d,c in inp.items()},v),poly1_to_expr({d:(c,1)for d,c in idp.items()},v))
 a=list(num.factors if num.tag=='mul' else(num,));b=list(den.factors if den.tag=='mul' else(den,));i=0
 while i<len(a):
  if a[i]in b:b.remove(a[i]);a.pop(i)
  else:i+=1
 return(_mm(a)if a else ONE,_mm(b)if b else ONE)
def combine_fraction(e):n,d=_cf(*_af(e));return n/d
def solve_linear_rat(A,b):
 m=len(A)
 if not m:return 'inf'
 n=len(A[0]);M=[list(A[i])+[b[i]]for i in range(m)];row,d=0,[]
 for col in range(n):
  a=next((r for r in range(row,m)if M[r][col][0]),-1)
  if a<0:continue
  M[row],M[a]=M[a],M[row];e=M[row][col]
  for j in range(col,n+1):M[row][j]=_r_div(M[row][j],e)
  for r in range(m):
   if r!=row and M[r][col][0]:
    c=M[r][col]
    for j in range(col,n+1):M[r][j]=_r_sub(M[r][j],_r_mul(c,M[row][j]))
  d.append(col);row+=1
  if row==m:break
 for r in range(row,m):
  if M[r][n][0]:return 'none'
 return 'inf' if len(d)<n else[M[i][n]for i in range(n)]
def _r(n,a=256):
 n=abs(n)
 if not n:return[1]
 b,c,d=[],[],1
 while d*d<=n and len(b)<a:
  if n%d==0:
   b.append(d)
   if d*d!=n:c.append(n//d)
  d+=1
 return b+c[::-1]
def _T(a):m=a[0];return(-sum(e for _,e in m),tuple((v,-e)for v,e in m))
def _l(mp):
 if not mp:return(1,0,1,(),{})
 dl=1
 for _,q in mp.values():dl=ilcm(dl,q)
 a={m:p*(dl//q)for m,(p,q)in mp.items()};d=0
 for c in a.values():d=igcd(d,c)
 if not d:return(1,0,1,(),{})
 g=list(a.keys());cm=dict(g[0])
 for m in g[1:]:
  b=dict(m)
  for v in list(cm.keys()):
   if v not in b:del cm[v]
   else:cm[v]=min(cm[v],b[v])
 h=tuple(sorted((v,e)for v,e in cm.items()if e>0));pr={}
 for m,c in a.items():
  b=dict(m)
  for v,e in h:
   i=b[v]-e
   if i:b[v]=i
   else:del b[v]
  pr[tuple(sorted(b.items()))]=c//d
 f=-1 if min(pr.items(),key=_T)[1]<0 else 1
 if f<0:pr={m:-c for m,c in pr.items()}
 return(f,d,dl,h,pr)
def _j(imp):return(-1,{m:-c for m,c in imp.items()})if min(imp.items(),key=_T)[1]<0 else(1,imp)
def _G(a,b,c):
 D=b*b-4*a*c
 if D<0:return None
 s=isqrt_floor(D)
 if s*s!=D:return None
 e=[]
 for f in(-b+s,-b-s):
  d=2*a;g=igcd(f,d);p,q=d//g,-(f//g)
  if p<0:p,q=-p,-q
  e.append((p,q))
 (h,i),(j,k)=e;return((h,i),(j,k))if(h*j==a and h*k+j*i==b and i*k==c)else None
def _i(pd):
 g=max(pd.keys())
 if g<=1:return[pd]
 if 0 not in pd:md=min(pd.keys());return[{1:1}]*md+_i({d-md:c for d,c in pd.items()})
 if g==2:fq=_G(pd.get(2,0),pd.get(1,0),pd.get(0,0));return[{k:v for k,v in((1,p),(0,q))if v}for p,q in fq]if fq else[pd]
 dg=0
 for d in pd:
  if d>0:dg=igcd(dg,d)
 if dg>1:
  B=_i({d//dg:c for d,c in pd.items()})
  if len(B)>1:
   s=[]
   for f in B:s.extend(_i({d*dg:c for d,c in f.items()}))
   return s
  if dg%3==0 and len(pd)==2:
   C,H=pd[0],pd[g];j,l=iroot_exact(H,3),iroot_exact(abs(C),3)
   if j>0 and l>0:m,D=g//3,(1 if C>0 else-1);return _i({m:j,0:D*l})+_i({2*m:j*j,m:-D*j*l,0:l*l})
  if dg%2==0 and len(pd)==2 and pd[0]<0:
   j,l=isqrt_floor(pd[g]),isqrt_floor(-pd[0])
   if j*j==pd[g]and l*l==-pd[0]:m=g//2;return _i({m:j,0:-l})+_i({m:j,0:l})
 for q in _r(pd[g],64):
  for p in _r(pd[0],64):
   if igcd(p,q)!=1:continue
   for z in(p,-p):
    n,E=0,1
    for d in range(g,-1,-1):n=n*z+pd.get(d,0)*E;E*=q
    if n==0:
     h,qt,F=dict(pd),{},True
     for d in range(g,0,-1):
      c=h.get(d,0)
      if not c:continue
      if c%q:F=False;break
      G=c//q;qt[d-1]=G;h[d]=0;h[d-1]=h.get(d-1,0)+G*z
     if F and not h.get(0,0):return[{1:q,0:-z}]+_i({d:c for d,c in qt.items()if c})
 if g==4:
  a,b,c,d,e=pd.get(4,0),pd.get(3,0),pd.get(2,0),pd.get(1,0),pd.get(0,0)
  for a1 in _r(a,16):
   a2=a//a1
   if a1>a2:continue
   for t in _r(e,32):
    for c1 in(t,-t):
     c2,i,bp=e//c1,a2*c1-a1*(e//c1),None
     if i:
      u,w=b*c1-d*a1,a2*d-c2*b
      if u%i==0 and w%i==0:
       o,r=u//i,w//i
       if o*r+a1*c2+a2*c1==c:bp=(o,r)
     elif b%a1==0:
      x,I=b//a1,c-a1*c2-a2*c1;A=x*x-4*I
      if A>=0:
       y=isqrt_floor(A)
       if y*y==A and(x+y)%2==0:
        o,r=(x+y)//2,(x-y)//2
        if a1*r+a2*o==b and c1*r+c2*o==d:bp=(o,r)
     if bp:J={k:v for k,v in((2,a1),(1,bp[0]),(0,c1))if v};K={k:v for k,v in((2,a2),(1,bp[1]),(0,c2))if v};return _i(J)+_i(K)
 return[pd]
def _D(m,k):
 a=[]
 for v,e in m:
  if e%k:return None
  a.append((v,e//k))
 return tuple(a)
def _K(h,i):(j,c),(k,d)=h,i;g,d1,d2=igcd(c,d),dict(j),dict(k);f=tuple(sorted((v,min(e,d2[v]))for v,e in d1.items()if v in d2));dgm=dict(f);l=tuple(sorted((v,e-dgm.get(v,0))for v,e in d1.items()if e>dgm.get(v,0)));m=tuple(sorted((v,e-dgm.get(v,0))for v,e in d2.items()if e>dgm.get(v,0)));a,b=_j({l:c//g,m:d//g});return(f,g*a,b)
def _n(imp):
 if len(imp)<=1:return[imp]
 r=sorted({v for m in imp for v,_ in m})
 if not r:return[imp]
 if len(r)==1:v=r[0];return[{(()if d==0 else((v,d),)):c for d,c in uf.items()}for uf in _i({(m[0][1]if m else 0):c for m,c in imp.items()})]
 a=list(imp.items())
 if len(imp)==2:
  (n,b),(o,e)=a
  if b<0<e:(n,b),(o,e)=(o,e),(n,b)
  if b>0 and e<0:
   r1,f,g,h=isqrt_floor(b),isqrt_floor(-e),_D(n,2),_D(o,2)
   if r1*r1==b and f*f==-e and g is not None and h is not None:return _n(_j({g:r1,h:-f})[1])+_n(_j({g:r1,h:f})[1])
  r1,f,g,h=iroot_exact(abs(b),3),iroot_exact(abs(e),3),_D(n,3),_D(o,3)
  if r1>0 and f>0 and g is not None and h is not None:p,q=(r1 if b>0 else-r1),(f if e>0 else-f);return _n(_j({g:p,h:q})[1])+_n(_j({_monom_mul(g,g):p*p,_monom_mul(g,h):-p*q,_monom_mul(h,h):q*q})[1])
  return[imp]
 if len(imp)==3:
  for y,z,A in((0,1,2),(0,2,1),(1,0,2)):
   (B,s),(n,b),(o,e)=a[y],a[z],a[A];u,v=_D(B,2),_D(o,2)
   if u is not None and v is not None and _monom_mul(u,v)==n:
    t=_G(*((-s,-b,-e)if s<0 else(s,b,e)))
    if t:(C,D),(E,F)=t;return _n(_j({u:C,v:D})[1])+_n(_j({u:E,v:F})[1])
  return[imp]
 if len(imp)==4:
  for(i,j),(k,l)in(((0,1),(2,3)),((0,2),(1,3)),((0,3),(1,2))):
   w,b,r1=_K(a[i],a[j]);x,e,f=_K(a[k],a[l])
   if r1==f and w!=x:return _n(_l({w:(b,1),x:(e,1)})[4])+_n(_l({m:(c,1)for m,c in r1.items()})[4])
 return[imp]
def factor_poly_list(e):
 g=expr_to_mpoly(e)
 if not g:return None
 b,j,k,mg,d=_l(g);h=_mr(b*j,k);i=([]if _o(h)else[h])+[Sym(v)if ex==1 else _P(Sym(v),Int(ex))for v,ex in mg];a=_mm(i)if i else ONE
 if len(d)==1 and()in d:return(a,[])
 cnt,ord_={},[]
 for f in _n(d):
  fe=mpoly_to_expr({m:(c,1)for m,c in f.items()})
  if fe in cnt:cnt[fe]+=1
  else:cnt[fe]=1;ord_.append(fe)
 ord_.sort(key=lambda x:(expr_size(x),to_str(x)));return(a,[(fe,cnt[fe])for fe in ord_])
def factor_expr(e):
 n,d=_af(e)
 if not _o(d):n,d=_cf(n,d);return factor_expr(n)/factor_expr(d)
 c=factor_poly_list(e)
 if c is None:
  if e.tag=='add' and len(e.terms)>=2:
   tfs=[list(t.factors)if t.tag=='mul' else[t]for t in e.terms];g=[]
   for f in list(tfs[0]):
    if not _nm(f)and all(f in tf for tf in tfs[1:]):
     g.append(f)
     for tf in tfs:tf.remove(f)
   if g:return _mm(g+[_ma([_mm(tf)if tf else ONE for tf in tfs])])
  return e
 a,fl=c
 if not fl:return a
 b=([]if _o(a)else[a])+[fe if m==1 else _P(fe,Int(m))for fe,m in fl];return b[0]if len(b)==1 else _mm(b)
def poly_quo_rem(pe,qe,var_name=None):
 v=var_name or _pick_var(pe+qe);a,b=_p1(pe,v),_p1(qe,v)
 if a is None or not b:return None
 c,d=poly1_divmod(a,b);return(poly1_to_expr(c,v),poly1_to_expr(d,v))
def complete_square(e,var_name=None):
 v=var_name or _pick_var(e);p=_p1(e,v)
 if p is None or poly1_deg(p)!=2:return None
 a,b,c=_mr(*p.get(2,(0,1))),_mr(*p.get(1,(0,1))),_mr(*p.get(0,(0,1)))
 if _z(b):return None
 d=_P(Sym(v)+b/(2*a),TWO);f=d if _o(a)else a*d;k=c-b**2/(4*a);return f if _z(k)else Add((f,k))
def partfrac_expr(e,var_name=None):
 v=var_name or _pick_var(e);o,p=_cf(*_af(e));B,u=_p1(o,v),_p1(p,v)
 if B is None or not u:return e
 if poly1_deg(u)<=0:return o/p
 F,rd=poly1_divmod(B,u);w=poly1_to_expr(F,v)
 if not rd:return w
 C=factor_poly_list(poly1_to_expr(u,v))
 if C is None:return e
 f,G=C;x,z,a=Sym(v),ONE,[]
 for n in(f.factors if f.tag=='mul' else(f,)):
  if _em(n):z=z*n
  elif n==x:a.append((x,1))
  elif n.tag=='pow' and n.base==x and n.exp.tag=='int' and n.exp.v>0:a.append((x,n.exp.v))
  else:return e
 a.extend(G)
 if not a or(len(a)==1 and a[0][1]==1 and _z(w)):return o/p
 cnr=num_as_rat(z);rs={d:_r_div(r,cnr)for d,r in rd.items()};y,q={0:(1,1)},[]
 for t,m in a:
  h=_p1(t,v)
  if h is None or not(1<=poly1_deg(h)<=2):return e
  q.append((t,h,m))
  for _ in range(m):y=poly1_mul(y,h)
 degd,cols=poly1_deg(y),[]
 for t,h,m in q:
  A,s=poly1_deg(h),{0:(1,1)}
  for k in range(1,m+1):
   s=poly1_mul(s,h);cof,_=poly1_divmod(y,s)
   if A==1:cols.append(cof)
   else:cols.extend([{d+1:c for d,c in cof.items()},cof])
 if len(cols)!=degd:return e
 l=solve_linear_rat([[cols[j].get(i,(0,1))for j in range(degd)]for i in range(degd)],[rs.get(i,(0,1))for i in range(degd)])
 if isinstance(l,str):return e
 b,g=([]if _z(w)else[w]),0
 for t,h,m in q:
  A=poly1_deg(h)
  for k in range(1,m+1):
   D=t if k==1 else _P(t,Int(k))
   if A==1:
    c=_mr(*l[g]);g+=1
    if not _z(c):b.append(c/D)
   else:
    E=_mr(*l[g])*x+_mr(*l[g+1]);g+=2
    if not _z(E):b.append(E/D)
 return ZERO if not b else(b[0]if len(b)==1 else _ma(b))
_O=(('sin','cos',1),('sec','tan',-1),('csc','cot',-1));_L=(('sin',-1,'cos',1),('cos',-1,'sin',1),('tan',1,'sec',1),('sec',-1,'tan',-1),('cot',1,'csc',1),('csc',-1,'cot',-1));_Q=(('tan','cos','sin'),('tan','cot',None),('cot','sin','cos'),('sec','cos',None),('csc','sin',None))
def _f(e):
 if e.tag!='add':return e
 d,a=list(e.terms),True
 while a:
  a,h,j=False,{},-1
  for i,t in enumerate(d):
   if _nm(t):j=i
   c,f=_split_coeff(t)
   if f is not None and f.tag=='pow' and f.exp==TWO and f.base.tag=='call' and len(f.base.args)==1 and f.base.name in('sin','cos','tan','sec','cot','csc'):h[(f.base.name,f.base.args[0])]=(i,c)
  for r,n,o in _O:
   for(k,b),(s,g)in list(h.items()):
    if k==r and(n,b)in h:
     u,p=h[(n,b)]
     if(o==1 and g==p)or(o==-1 and g==-p):d[s]=g;d.pop(u);a=True;break
   if a:break
  if a:
   e=_ma(d)
   if e.tag!='add':return e
   d=list(e.terms);continue
  if j>=0 and len(d)==2:
   l=d[j]
   for(k,b),(_,g)in h.items():
    for v,q,w,m in _L:
     if k==v and((q==1 and g==l)or(q==-1 and g==-l)):return(l if m==1 else g)*(_c(w,b)**2)
 return _ma(d)
def _q(e):
 if e.tag!='mul':return e
 b,a=list(e.factors),True
 while a:
  a=False
  for i,f in enumerate(b):
   c,g=(f.base,f.exp)if f.tag=='pow' else(f,ONE)
   if c.tag!='call' or len(c.args)!=1 or g.tag!='int' or g.v<=0:continue
   u=c.args[0]
   for n,o,d in _Q:
    if c.name!=n:continue
    for j,h in enumerate(b):
     if j==i:continue
     l,m=(h.base,h.exp)if h.tag=='pow' else(h,ONE)
     if l.tag=='call' and l.name==o and l.args==(u,)and m.tag=='int' and m.v>0:
      k=min(g.v,m.v);b[i],b[j]=c**Int(g.v-k),l**Int(m.v-k)
      if d:b.append(_c(d,u)**Int(k))
      a=True;break
    if a:break
   if a:
    e=_mm(b)
    if e.tag!='mul':return e
    b=list(e.factors);break
 return _mm(b)
def _J(e):
 n,d=_af(e)
 if d.tag=='add' and len(d.terms)==2 and not _fv(d):
  t0,t1=d.terms
  if any((t.tag=='pow' and t.exp==HALF)or(t.tag=='mul' and any(f.tag=='pow' and f.exp==HALF for f in t.factors))for t in(t0,t1)):
   b=t0-t1;a=_ex(d*b)
   if _em(a)and not _z(a):return _ex(n*b)/a
 return e
def _e(e,am='rad'):
 t=e.tag
 if t in('int','rat','flt','sym','str'):return e
 if t=='add':return _ma([_e(x,am)for x in e.terms])
 if t=='mul':return _mm([_e(x,am)for x in e.factors])
 if t=='pow':return _e(e.base,am)**_e(e.exp,am)
 if t=='call':return _ec(e.name,tuple(_e(a,am)for a in e.args),am)
 if t=='rel':return Rel(e.op,_e(e.lhs,am),_e(e.rhs,am))
 if t in('lst','vec'):return(Lst if t=='lst' else Vec)(tuple(_e(x,am)for x in e.items))
 if t=='mat':return Mat(tuple(tuple(_e(c,am)for c in r)for r in e.rows))
 return e
def _B(e):
 if e.tag!='mul':return False
 return(any(f.tag=='add' or(f.tag=='pow' and f.base.tag=='add')for f in e.factors)and all(_nm(f)or expr_to_mpoly(f)is not None for f in e.factors)and sum(1 for f in e.factors if not _nm(f))>=2)
def simplify_expr(e,angle_mode='rad',keep_factored=False):
 e=_e(e,angle_mode)
 if e.tag in('int','rat','flt','sym','str','rel','lst','vec','set','mat'):return e
 if keep_factored and _B(e):return e
 if e.tag=='add':e=_f(_ma([simplify_expr(x,angle_mode)for x in e.terms]))
 elif e.tag=='mul':e=_q(_mm([simplify_expr(x,angle_mode)for x in e.factors]))
 elif e.tag=='pow':e=simplify_expr(e.base,angle_mode)**simplify_expr(e.exp,angle_mode)
 elif e.tag=='call':e=_ec(e.name,tuple(simplify_expr(a,angle_mode)for a in e.args),angle_mode)
 e=_J(e)
 if e.tag in('add','mul','pow')and expr_size(e)<=80:
  b=combine_fraction(e)
  if b!=UNDEF and expr_size(b)<expr_size(e):e=_f(b)if b.tag=='add' else(_q(b)if b.tag=='mul' else b)
  n,d=_af(e)
  if not _o(d):
   c=_f(n)if n.tag=='add' else n;f=_f(d)if d.tag=='add' else d
   if c!=n or f!=d:e=_q(c/f)
 return e
_S=simplify_expr
def _p(b):
 a=[]
 for x in b:
  if x not in a:a.append(x)
 return a
def _I(a,v,b,c='rad'):
 try:
  s=_S(_sb(a,v,b),c)
  if _z(s):return True
  d=eval_complex(s,None,c);return d is not None and abs(d)<1e-6
 except Exception:return False
def _y(e,v):
 a,b,x=ZERO,ZERO,Sym(v);d=_ex(e)
 for t in(d.terms if d.tag=='add' else(d,)):
  if not _hv(t,v):b=b+t
  elif t==x:a=a+1
  elif t.tag=='mul' and x in t.factors:
   c=_mm([f for f in t.factors if f!=x])
   if _hv(c,v):return None
   a=a+c
  else:return None
 return None if _z(a)else _S(-b/a)
def _H(e,v,k=False):
 a,b,c,x=ZERO,ZERO,ZERO,Sym(v);x2,g=_P(x,TWO),_ex(e)
 for t in(g.terms if g.tag=='add' else(g,)):
  if not _hv(t,v):c=c+t
  elif t==x:b=b+1
  elif t==x2:a=a+1
  elif t.tag=='mul' and(x2 in t.factors or x in t.factors):
   is2=x2 in t.factors;r=_mm([f for f in t.factors if f!=(x2 if is2 else x)])
   if _hv(r,v):return None
   if is2:a=a+r
   else:b=b+r
  else:return None
 if _z(a):return None
 h=_S(b**2-4*a*c);j=_en(h,{})
 if j is not None and j<-1e-12:
  if not k:return[]
  d=I*((-h)**HALF)
 else:d=h**HALF
 i=2*a;return[_S(-b/i)]if _z(d)else _p([_S((-b+d)/i),_S((-b-d)/i)])
def _fnode(e,pred):
 if pred(e):return e
 t=e.tag;a=e.terms if t=='add' else(e.factors if t=='mul' else((e.base,e.exp)if t=='pow' else(e.args if t=='call' else())))
 for x in a:
  r=_fnode(x,pred)
  if r is not None:return r
 return None
def _rsub(e,tgt,rep):
 if e==tgt:return rep
 t=e.tag
 if t=='add':return _ma([_rsub(x,tgt,rep)for x in e.terms])
 if t=='mul':return _mm([_rsub(x,tgt,rep)for x in e.factors])
 if t=='pow':return _rsub(e.base,tgt,rep)**_rsub(e.exp,tgt,rep)
 if t=='call':return _ec(e.name,tuple(_rsub(a,tgt,rep)for a in e.args))
 return e
def _M(e):
 if e.tag!='add':return e
 for d in('ln','log','logb'):
  f,i,g=[],[],None
  for t in e.terms:
   c,b=_split_coeff(t)
   if b is not None and b.tag=='call' and b.name==d and _em(c):
    if d=='logb':
     if g is None:g=b.args[1]
     (f.append((c,b.args[0]))if b.args[1]==g else i.append(t))
    else:f.append((c,b.args[0]))
   else:i.append(t)
  if len(f)>=2:
   h=ONE
   for c,a in f:h=h*(a**c)
   return _ma([(_c('logb',h,g)if d=='logb' else _c(d,h))]+i)
 return e
def _N(f,h,d,v,am='rad'):
 g=_en(d,{},angle_mode=am)
 if g is None:return[]
 l=Int(360)if am=='deg' else 2*PI;e=Int(180)if am=='deg' else PI;c=[]
 if f in('csc','sec'):
  if abs(g)<1e-12:return[]
  f,d,g=('sin' if f=='csc' else 'cos'),ONE/d,1.0/g
 elif f=='cot':
  if abs(g)<1e-12:c=[e/2,Rat(3,2)*e]
  else:f,d,g='tan',ONE/d,1.0/g
 if not c:
  if f in('sin','cos')and abs(g)>1.0+1e-9:return[]
  o=_ec('a'+f,(d,),am);c=[o,_S((e-o)if f=='sin' else((l-o)if f=='cos' else(o+e)),am)]
 b,n=[],(360.0 if am=='deg' else 2.0*math.pi);i=_p1(h,v)
 if i is not None and poly1_deg(i)<=1:j=i.get(1);p=(j[0]/j[1])if j else 0.0
 else:import fecalc as _fcl;m=_fcl.diff_expr(h,v);p=_en(m,{})if not _hv(m,v)else None
 q,u=(e if f=='tan' else l),(int(abs(p))+1 if(p is not None and 1<=abs(p)<=8)else 1)
 for a in c:
  for k in range(-u,u+2):
   r=_y(h-_S(a+Int(k)*q,am),v)
   if r is None:continue
   t=_en(r,{},angle_mode=am)
   if t is not None and-1e-7<=t<n-1e-7:b.append(ZERO if abs(t)<1e-9 else r)
 b=_p(b);b.sort(key=lambda s:_en(s,{},angle_mode=am)or 0.0);return b
def solve_1var(eq,v,allow_complex=False,angle_mode='rad',depth=0):
 if depth>6:return[]
 f=(eq.lhs-eq.rhs)if(eq.tag=='rel' and eq.op=='=')else eq;of=f;f=_M(f);num,i=_cf(*_af(f));rec=lambda e2,vv=v,ac=allow_complex:solve_1var(e2,vv,ac,angle_mode,depth+1);poles=rec(i,v,False)if _hv(i,v)else[]
 def _flt(sols):
  a=[]
  for s in sols:
   sv=eval_complex(s,None,angle_mode)
   if any(s==p or(sv is not None and eval_complex(p,None,angle_mode)is not None and abs(sv-eval_complex(p,None,angle_mode))<1e-8)for p in poles):continue
   a.append(s)
  return _p(a)
 if num.tag=='mul':
  sols=[]
  for j in num.factors:
   if _hv(j,v):sols.extend(rec(j))
  return _flt(sols)
 if num.tag=='pow' and _em(num.exp)and not _ng(num.exp)and _hv(num.base,v):return _flt(rec(num.base))
 k=_y(num,v)
 if k is not None:return _flt([k])
 x=_H(num,v,allow_complex)
 if x is not None:return _flt(x)
 e=_p1(num,v)
 if e is not None and poly1_deg(e)>=2:
  b=poly1_deg(e)
  if len(e)==2 and 0 in e:
   g=-_mr(*e[0])/_mr(*e[b]);t=_en(g,{})
   if b&1:return _flt([g**Rat(1,b)])
   if t is not None and t>0:r=g**Rat(1,b);return _flt([r,-r])
   return _flt([ZERO])if t==0 else[]
  w=factor_poly_list(num)
  if w is not None:
   sols=[ZERO]if _hv(w[0],v)else[]
   for m,_ in w[1]:
    y=poly1_deg(_p1(m,v)or{})
    if y==1:
     r=_y(m,v)
     if r is not None:sols.append(r)
    elif y==2:sols.extend(_H(m,v,allow_complex)or[])
    else:sols.extend(_s(m,v,angle_mode))
   return _flt(sols)
 ac=_fnode(num,lambda n:n.tag=='call' and n.name=='abs' and _hv(n,v))
 if ac is not None:u=ac.args[0];return _flt([c for c in _p(rec(_rsub(num,ac,u),v,False)+rec(_rsub(num,ac,-u),v,False))if _I(of,v,c,angle_mode)])
 sq=_fnode(num,lambda n:n.tag=='pow' and n.exp==HALF and _hv(n.base,v))
 if sq is not None:
  tv=_y(_rsub(num,sq,Sym('_r')),'_r')
  if tv is not None:return _flt([c for c in rec(sq.base-tv**2,v,False)if _I(of,v,c,angle_mode)])
 h=_fnode(num,lambda n:n.tag=='call' and n.name in('ln','log','logb')and _hv(n,v))
 if h is not None:
  a=_rsub(num,h,Sym('_l'))
  if not _hv(a,v):
   A=E if h.name=='ln' else(Int(10)if h.name=='log' else h.args[1]);cs=[]
   for B in rec(a,'_l',False):cs.extend(rec(h.args[0]-A**B,v,False))
   return _flt([c for c in cs if _I(of,v,c,angle_mode)])
 d=_fnode(num,lambda n:n.tag=='pow' and not _hv(n.base,v)and _hv(n.exp,v))
 if d is not None:
  l=Sym('_e');a=_rsub(_rsub(num,d,l),d.base**(2*d.exp),l**2)
  if not _hv(a,v):
   cs=[]
   for o in rec(a,'_e',False):
    z=_en(o,{})
    if z is not None and z<=0:continue
    C=_ec('ln',(o,))if d.base==E else(_ec('log',(o,))if d.base==Int(10)else _ec('logb',(o,d.base)));cs.extend(rec(d.exp-C,v,False))
   return _flt(cs)
 q=_fnode(num,lambda n:n.tag=='call' and n.name in('sin','cos','tan','csc','sec','cot')and _hv(n,v))
 if q is not None:
  a=_rsub(num,q,Sym('_t'))
  if not _hv(a,v):
   cs=[]
   for tv in rec(a,'_t',False):cs.extend(_N(q.name,q.args[0],tv,v,angle_mode))
   return _flt(cs)
 return _flt(_s(num,v,angle_mode))if not(_fv(num)-{v})else[]
_s1=solve_1var
def _s(e,v,b='rad'):
 l,m,d=[],-20.0,_en(e,{v:-20.0},angle_mode=b)
 for k in range(1,161):
  f=-20.0+k*0.25;g=_en(e,{v:f},angle_mode=b)
  if d is not None and g is not None:
   if abs(g)<1e-11:l.append(f)
   elif d*g<0:
    h,i,n=m,f,d
    for _ in range(45):
     a=0.5*(h+i);j=_en(e,{v:a},angle_mode=b)
     if j is None:break
     if abs(j)<1e-12:h=i=a;break
     if n*j<=0:i=a
     else:h,n=a,j
    r=0.5*(h+i);o=_en(e,{v:r},angle_mode=b)
    if o is not None and abs(o)<1e-5:l.append(r)
  m,d=f,g
 out=[]
 for r in l:
  if any(abs(r-num_val(c))<1e-5 for c in out):continue
  p=round(r);out.append(Int(int(p))if abs(r-p)<1e-7 else Flt(r))
 return out
def solve_system(eqs,var_list,angle_mode='rad'):
 vns=[v.name if v.tag=='sym' else str(v)for v in var_list];n,A,b=len(vns),[],[]
 for g in eqs:
  f=_ex((g.lhs-g.rhs)if g.tag=='rel' else g);a,h=[(0,1)]*n,(0,1)
  for t in(f.terms if f.tag=='add' else(f,)):
   c,j=_split_coeff(t);d=num_as_rat(c)
   if d is None:return None
   if j is None:h=_r_add(h,d)
   elif j.tag=='sym' and j.name in vns:e=vns.index(j.name);a[e]=_r_add(a[e],d)
   else:return None
  A.append(a);b.append((-h[0],h[1]))
 sol=solve_linear_rat(A,b)
 if sol=='none':return Str('no solution')
 if sol=='inf':return Str('infinitely many solutions')
 return Lst(tuple(Rel('=',Sym(vns[i]),_mr(*sol[i]))for i in range(n)))
def solve_ineq(rel,var_name=None,angle_mode='rad'):
 v=var_name or _pick_var(rel);g,f=rel.op,rel.lhs-rel.rhs;o,h=_cf(*_af(f));b=[]
 for z in _s1(o,v,False,angle_mode):
  zv=_en(z,{},angle_mode=angle_mode)
  if zv is not None:b.append((zv,z,False))
 if _hv(h,v):
  for p in _s1(h,v,False,angle_mode):
   r=_en(p,{},angle_mode=angle_mode)
   if r is not None:b.append((r,p,True))
 b.sort(key=lambda x:x[0]);a=[]
 for q,s,n in b:
  if a and abs(q-a[-1][0])<1e-8:
   if n:a[-1]=(q,s,True)
  else:a.append((q,s,n))
 c,d,j=g in('<=','>='),[(-math.inf,NEG_OO,True)]+a+[(math.inf,OO,True)],[]
 for i in range(len(d)-1):
  k,t,u=d[i];l,w,y=d[i+1];A=0.0 if(k==-math.inf and l==math.inf)else(l-1.0 if k==-math.inf else(k+1.0 if l==math.inf else 0.5*(k+l)));m=_en(f,{v:A},angle_mode=angle_mode)
  if m is not None and((g=='<' and m<-1e-11)or(g=='<=' and m<=1e-11)or(g=='>' and m>1e-11)or(g=='>=' and m>=-1e-11)):j.append([t,w,1 if(c and not u and k!=-math.inf)else 0,1 if(c and not y and l!=math.inf)else 0])
 mg=[]
 for iv in j:
  if mg and mg[-1][1]==iv[0]and mg[-1][3]==1 and iv[2]==1:mg[-1][1],mg[-1][3]=iv[1],iv[3]
  else:mg.append(iv)
 if c:
  for zv,ze,n in a:
   if not n and not any((iv[0]==ze and iv[2]==1)or(iv[1]==ze and iv[3]==1)or((-math.inf if _in(iv[0])==-1 else(_en(iv[0],{})or 0.0))<zv<(math.inf if _in(iv[1])==1 else(_en(iv[1],{})or 0.0)))for iv in mg):mg.append([ze,ze,1,1])
 if not mg:return Str('no solution')
 e=[_c('interval',iv[0],iv[1],Int(iv[2]),Int(iv[3]))for iv in mg];return e[0]if len(e)==1 else _c('union',*e)

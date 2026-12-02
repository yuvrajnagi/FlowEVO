from fecore import(Int,Sym,Add,Pow,ZERO,ONE,TWO,igcd,ilcm,isqrt_floor,iroot_exact,is_num,is_exact_num,is_zero,is_one,num_as_rat,mk_rat,mk_mul,mk_add,free_vars,expr_size,_skey,);from fesimp import(expr_to_poly_1var,poly1_mul,poly1_deg,poly1_divmod,poly1_to_expr,expr_to_mpoly,mpoly_to_expr,_r_div,_monom_mul,_af,_cf,solve_linear_rat,);_P=Pow;_y=free_vars;_p=expr_to_poly_1var;_z=is_zero;_o=is_one;_x=is_num;_A=is_exact_num;_n=mk_rat;_s=mk_add;_q=mk_mul
def _a(e,a='x'):
 b=_y(e)
 if not b or a in b:return a
 for c in('x','t','y','n','u','theta'):
  if c in b:return c
 return sorted(b)[0]
def _g(n,a=256):
 n=abs(n)
 if not n:return[1]
 b,c,d=[],[],1
 while d*d<=n and len(b)<a:
  if n%d==0:
   b.append(d)
   if d*d!=n:c.append(n//d)
  d+=1
 return b+c[::-1]
def _w(a):m=a[0];return(-sum(e for _,e in m),tuple((v,-e)for v,e in m))
def _c(mp):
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
 f=-1 if min(pr.items(),key=_w)[1]<0 else 1
 if f<0:pr={m:-c for m,c in pr.items()}
 return(f,d,dl,h,pr)
def _d(imp):return(-1,{m:-c for m,c in imp.items()})if min(imp.items(),key=_w)[1]<0 else(1,imp)
def _j(a,b,c):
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
def _b(pd):
 g=max(pd.keys())
 if g<=1:return[pd]
 if 0 not in pd:md=min(pd.keys());return[{1:1}]*md+_b({d-md:c for d,c in pd.items()})
 if g==2:fq=_j(pd.get(2,0),pd.get(1,0),pd.get(0,0));return[{k:v for k,v in((1,p),(0,q))if v}for p,q in fq]if fq else[pd]
 dg=0
 for d in pd:
  if d>0:dg=igcd(dg,d)
 if dg>1:
  B=_b({d//dg:c for d,c in pd.items()})
  if len(B)>1:
   s=[]
   for f in B:s.extend(_b({d*dg:c for d,c in f.items()}))
   return s
  if dg%3==0 and len(pd)==2:
   C,H=pd[0],pd[g];j,l=iroot_exact(H,3),iroot_exact(abs(C),3)
   if j>0 and l>0:m,D=g//3,(1 if C>0 else-1);return _b({m:j,0:D*l})+_b({2*m:j*j,m:-D*j*l,0:l*l})
  if dg%2==0 and len(pd)==2 and pd[0]<0:
   j,l=isqrt_floor(pd[g]),isqrt_floor(-pd[0])
   if j*j==pd[g]and l*l==-pd[0]:m=g//2;return _b({m:j,0:-l})+_b({m:j,0:l})
 for q in _g(pd[g],64):
  for p in _g(pd[0],64):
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
     if F and not h.get(0,0):return[{1:q,0:-z}]+_b({d:c for d,c in qt.items()if c})
 if g==4:
  a,b,c,d,e=pd.get(4,0),pd.get(3,0),pd.get(2,0),pd.get(1,0),pd.get(0,0)
  for a1 in _g(a,16):
   a2=a//a1
   if a1>a2:continue
   for t in _g(e,32):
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
     if bp:J={k:v for k,v in((2,a1),(1,bp[0]),(0,c1))if v};K={k:v for k,v in((2,a2),(1,bp[1]),(0,c2))if v};return _b(J)+_b(K)
 return[pd]
def _i(m,k):
 a=[]
 for v,e in m:
  if e%k:return None
  a.append((v,e//k))
 return tuple(a)
def _m(h,i):(j,c),(k,d)=h,i;g,d1,d2=igcd(c,d),dict(j),dict(k);f=tuple(sorted((v,min(e,d2[v]))for v,e in d1.items()if v in d2));dgm=dict(f);l=tuple(sorted((v,e-dgm.get(v,0))for v,e in d1.items()if e>dgm.get(v,0)));m=tuple(sorted((v,e-dgm.get(v,0))for v,e in d2.items()if e>dgm.get(v,0)));a,b=_d({l:c//g,m:d//g});return(f,g*a,b)
def _f(imp):
 if len(imp)<=1:return[imp]
 r=sorted({v for m in imp for v,_ in m})
 if not r:return[imp]
 if len(r)==1:v=r[0];return[{(()if d==0 else((v,d),)):c for d,c in uf.items()}for uf in _b({(m[0][1]if m else 0):c for m,c in imp.items()})]
 a=list(imp.items())
 if len(imp)==2:
  (n,b),(o,e)=a
  if b<0<e:(n,b),(o,e)=(o,e),(n,b)
  if b>0 and e<0:
   r1,f,g,h=isqrt_floor(b),isqrt_floor(-e),_i(n,2),_i(o,2)
   if r1*r1==b and f*f==-e and g is not None and h is not None:return _f(_d({g:r1,h:-f})[1])+_f(_d({g:r1,h:f})[1])
  r1,f,g,h=iroot_exact(abs(b),3),iroot_exact(abs(e),3),_i(n,3),_i(o,3)
  if r1>0 and f>0 and g is not None and h is not None:p,q=(r1 if b>0 else-r1),(f if e>0 else-f);return _f(_d({g:p,h:q})[1])+_f(_d({_monom_mul(g,g):p*p,_monom_mul(g,h):-p*q,_monom_mul(h,h):q*q})[1])
  return[imp]
 if len(imp)==3:
  for y,z,A in((0,1,2),(0,2,1),(1,0,2)):
   (B,s),(n,b),(o,e)=a[y],a[z],a[A];u,v=_i(B,2),_i(o,2)
   if u is not None and v is not None and _monom_mul(u,v)==n:
    t=_j(*((-s,-b,-e)if s<0 else(s,b,e)))
    if t:(C,D),(E,F)=t;return _f(_d({u:C,v:D})[1])+_f(_d({u:E,v:F})[1])
  return[imp]
 if len(imp)==4:
  for(i,j),(k,l)in(((0,1),(2,3)),((0,2),(1,3)),((0,3),(1,2))):
   w,b,r1=_m(a[i],a[j]);x,e,f=_m(a[k],a[l])
   if r1==f and w!=x:return _f(_c({w:(b,1),x:(e,1)})[4])+_f(_c({m:(c,1)for m,c in r1.items()})[4])
 return[imp]
def factor_poly_list(e):
 g=expr_to_mpoly(e)
 if not g:return None
 b,j,k,mg,d=_c(g);h=_n(b*j,k);i=([]if _o(h)else[h])+[Sym(v)if ex==1 else _P(Sym(v),Int(ex))for v,ex in mg];a=_q(i)if i else ONE
 if len(d)==1 and()in d:return(a,[])
 cnt,ord_={},[]
 for f in _f(d):
  fe=mpoly_to_expr({m:(c,1)for m,c in f.items()})
  if fe in cnt:cnt[fe]+=1
  else:cnt[fe]=1;ord_.append(fe)
 ord_.sort(key=lambda x:(expr_size(x),_skey(x)));return(a,[(fe,cnt[fe])for fe in ord_])
def factor_expr(e):
 n,d=_af(e)
 if not _o(d):n,d=_cf(n,d);return factor_expr(n)/factor_expr(d)
 c=factor_poly_list(e)
 if c is None:
  if e.tag=='add' and len(e.terms)>=2:
   tfs=[list(t.factors)if t.tag=='mul' else[t]for t in e.terms];g=[]
   for f in list(tfs[0]):
    if not _x(f)and all(f in tf for tf in tfs[1:]):
     g.append(f)
     for tf in tfs:tf.remove(f)
   if g:return _q(g+[_s([_q(tf)if tf else ONE for tf in tfs])])
  return e
 a,fl=c
 if not fl:return a
 b=([]if _o(a)else[a])+[fe if m==1 else _P(fe,Int(m))for fe,m in fl];return b[0]if len(b)==1 else _q(b)
def poly_quo_rem(pe,qe,var_name=None):
 v=var_name or _a(pe+qe);a,b=_p(pe,v),_p(qe,v)
 if a is None or not b:return None
 c,d=poly1_divmod(a,b);return(poly1_to_expr(c,v),poly1_to_expr(d,v))
def complete_square(e,var_name=None):
 v=var_name or _a(e);p=_p(e,v)
 if p is None or poly1_deg(p)!=2:return None
 a,b,c=_n(*p.get(2,(0,1))),_n(*p.get(1,(0,1))),_n(*p.get(0,(0,1)))
 if _z(b):return None
 d=_P(Sym(v)+b/(2*a),TWO);f=d if _o(a)else a*d;k=c-b**2/(4*a);return f if _z(k)else Add((f,k))
def partfrac_expr(e,var_name=None):
 v=var_name or _a(e);o,p=_cf(*_af(e));B,u=_p(o,v),_p(p,v)
 if B is None or not u:return e
 if poly1_deg(u)<=0:return o/p
 F,rd=poly1_divmod(B,u);w=poly1_to_expr(F,v)
 if not rd:return w
 C=factor_poly_list(poly1_to_expr(u,v))
 if C is None:return e
 f,G=C;x,z,a=Sym(v),ONE,[]
 for n in(f.factors if f.tag=='mul' else(f,)):
  if _A(n):z=z*n
  elif n==x:a.append((x,1))
  elif n.tag=='pow' and n.base==x and n.exp.tag=='int' and n.exp.v>0:a.append((x,n.exp.v))
  else:return e
 a.extend(G)
 if not a or(len(a)==1 and a[0][1]==1 and _z(w)):return o/p
 cnr=num_as_rat(z);rs={d:_r_div(r,cnr)for d,r in rd.items()};y,q={0:(1,1)},[]
 for t,m in a:
  h=_p(t,v)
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
    c=_n(*l[g]);g+=1
    if not _z(c):b.append(c/D)
   else:
    E=_n(*l[g])*x+_n(*l[g+1]);g+=2
    if not _z(E):b.append(E/D)
 return ZERO if not b else(b[0]if len(b)==1 else _s(b))

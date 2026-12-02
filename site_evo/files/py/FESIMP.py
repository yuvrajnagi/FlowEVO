from fecore import(Int,Sym,Pow,Call,Rel,Vec,Mat,Lst,ZERO,ONE,NEG_ONE,TWO,HALF,UNDEF,CONST_NAMES,igcd,ilcm,is_num,is_exact_num,is_zero,is_one,is_neg_num,mk_rat,mk_mul,mk_add,free_vars,expr_size,eval_call_basic,_split_coeff,)
def _c(n,*a):return Call(n,a)
_s=eval_call_basic;_y=free_vars;_z=is_zero;_o=is_one;_x=is_num;_w=is_exact_num;_A=is_neg_num;_i=mk_add;_j=mk_mul
def _r_add(a,b):
 p,q=a[0]*b[1]+b[0]*a[1],a[1]*b[1]
 if p==0:return(0,1)
 g=igcd(p,q);return(p//g,q//g)
def _r_sub(a,b):return _r_add(a,(-b[0],b[1]))
def _r_mul(a,b):
 p=a[0]*b[0]
 if p==0:return(0,1)
 q=a[1]*b[1];g=igcd(p,q);return(p//g,q//g)
def _r_div(a,b):
 p,q=a[0]*b[1],a[1]*b[0]
 if q<0:p,q=-p,-q
 if p==0:return(0,1)
 g=igcd(p,q);return(p//g,q//g)
def poly1_add(a,b):
 e=dict(a)
 for d,c in b.items():
  f=_r_add(e[d],c)if d in e else c
  if f[0]==0:e.pop(d,None)
  else:e[d]=f
 return e
def poly1_sub(a,b):return poly1_add(a,{d:(-c[0],c[1])for d,c in b.items()})
def poly1_mul(a,b):
 if not a or not b:return{}
 c={}
 for f,g in a.items():
  for h,i in b.items():
   d=f+h;p=_r_mul(g,i);e=_r_add(c[d],p)if d in c else p
   if e[0]==0:c.pop(d,None)
   else:c[d]=e
 return c
def poly1_deg(p):return max(p.keys())if p else-1
def poly1_divmod(a,b):
 if not b:raise ZeroDivisionError('poly division by zero')
 d,e,f=dict(a),{},poly1_deg(b);l=b[f]
 while d and poly1_deg(d)>=f:
  h=poly1_deg(d);i=h-f;c=_r_div(d[h],l);e[i]=c
  for k,m in b.items():
   g=k+i;j=_r_sub(d.get(g,(0,1)),_r_mul(c,m))
   if j[0]==0:d.pop(g,None)
   else:d[g]=j
 return e,d
def poly1_gcd(a,b):
 while b:_,r=poly1_divmod(a,b);a,b=b,r
 if not a:return{}
 la=a[poly1_deg(a)];return{d:_r_div(c,la)for d,c in a.items()}
def expr_to_poly_1var(e,var_name):
 t=e.tag
 if t=='int':return{0:(e.v,1)}if e.v else{}
 if t=='rat':return{0:(e.p,e.q)}if e.p else{}
 if t=='sym':return{1:(1,1)}if e.name==var_name else None
 if t=='add':
  a={}
  for x in e.terms:
   c=expr_to_poly_1var(x,var_name)
   if c is None:return None
   a=poly1_add(a,c)
  return a
 if t=='mul':
  a={0:(1,1)}
  for f in e.factors:
   d=expr_to_poly_1var(f,var_name)
   if d is None:return None
   a=poly1_mul(a,d)
  return a
 if t=='pow' and e.exp.tag=='int' and 0<=e.exp.v<=40:
  g=expr_to_poly_1var(e.base,var_name)
  if g is None:return None
  a,b,k={0:(1,1)},g,e.exp.v
  while k:
   if k&1:a=poly1_mul(a,b)
   k>>=1
   if k:b=poly1_mul(b,b)
  return a
 return None
def poly1_to_expr(p,var_name):
 if not p:return ZERO
 x=Sym(var_name);a=[]
 for d in sorted(p.keys(),reverse=True):
  c=mk_rat(*p[d])
  if d==0:a.append(c)
  elif d==1:a.append(x if _o(c)else _j((c,x)))
  else:b=Pow(x,Int(d));a.append(b if _o(c)else _j((c,b)))
 return a[0]if len(a)==1 else _i(a)
def _monom_mul(m1,m2):
 d=dict(m1)
 for k,v in m2:d[k]=d.get(k,0)+v
 return tuple(sorted((k,v)for k,v in d.items()if v))
def mpoly_add(a,b):
 d=dict(a)
 for m,c in b.items():
  e=_r_add(d[m],c)if m in d else c
  if e[0]==0:d.pop(m,None)
  else:d[m]=e
 return d
def mpoly_mul(a,b):
 if not a or not b:return{}
 c={}
 for e,f in a.items():
  for g,h in b.items():
   m=_monom_mul(e,g);p=_r_mul(f,h);d=_r_add(c[m],p)if m in c else p
   if d[0]==0:c.pop(m,None)
   else:c[m]=d
 return c
def expr_to_mpoly(e):
 t=e.tag
 if t=='int':return{():(e.v,1)}if e.v else{}
 if t=='rat':return{():(e.p,e.q)}if e.p else{}
 if t=='sym':return None if e.name in CONST_NAMES else{((e.name,1),):(1,1)}
 if t=='add':
  a={}
  for x in e.terms:
   c=expr_to_mpoly(x)
   if c is None:return None
   a=mpoly_add(a,c)
  return a
 if t=='mul':
  a={():(1,1)}
  for f in e.factors:
   d=expr_to_mpoly(f)
   if d is None:return None
   a=mpoly_mul(a,d)
  return a
 if t=='pow' and e.exp.tag=='int' and 0<=e.exp.v<=20:
  g=expr_to_mpoly(e.base)
  if g is None:return None
  a,b,k={():(1,1)},g,e.exp.v
  while k:
   if k&1:a=mpoly_mul(a,b)
   k>>=1
   if k:b=mpoly_mul(b,b)
  return a
 return None
def mpoly_to_expr(mp):
 if not mp:return ZERO
 a=[]
 for m,d in sorted(mp.items(),key=lambda it:(-sum(e for _,e in it[0]),tuple((v,-e)for v,e in it[0]))):
  c=mk_rat(*d);b=[]if(_o(c)and m)else[c]
  for v,e in m:b.append(Sym(v)if e==1 else Pow(Sym(v),Int(e)))
  a.append(b[0]if len(b)==1 else _j(b))
 return a[0]if len(a)==1 else _i(a)
def _f(a,b):
 if a.tag=='add' and b.tag=='add':return _i([t1*t2 for t1 in a.terms for t2 in b.terms])if len(a.terms)*len(b.terms)<=200 else a*b
 if a.tag=='add':return _i([t*b for t in a.terms])
 if b.tag=='add':return _i([a*t for t in b.terms])
 return a*b
def expand_expr(e):
 t=e.tag
 if t in('int','rat','flt','sym','str'):return e
 if t=='add':return _i([expand_expr(x)for x in e.terms])
 if t=='pow':
  b,c=expand_expr(e.base),expand_expr(e.exp)
  if b.tag=='add' and c.tag=='int' and 2<=c.v<=16:
   acc=b
   for _ in range(c.v-1):acc=_f(acc,b)
   return acc
  return b**c
 if t=='mul':
  h,g=[],[]
  for f in e.factors:d=expand_expr(f);(g if(d.tag=='pow' and _w(d.exp)and _A(d.exp))else h).append(d)
  acc=ONE
  for f in h:acc=_f(acc,f)
  if not g:return acc
  dp=_j(g);return _i([x*dp for x in acc.terms])if acc.tag=='add' else acc*dp
 if t=='call':return _s(e.name,tuple(expand_expr(a)for a in e.args))
 if t=='rel':return Rel(e.op,expand_expr(e.lhs),expand_expr(e.rhs))
 return e
_ex=expand_expr
def _af(e):
 t=e.tag
 if t=='rat':return(Int(e.p),Int(e.q))
 if t in('int','flt','sym','str'):return(e,ONE)
 if t=='pow':
  if _w(e.exp)and _A(e.exp):return(ONE,e.base**(-e.exp))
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
   else:a,b=_f(a,c)+_f(g,b),b*c
  return(a,b)
 return(e,ONE)
def _cf(num,den):
 if _z(num):return(ZERO,ONE)
 if _o(den):return(num,ONE)
 if num==den:return(ONE,ONE)
 if num==-den:return(NEG_ONE,ONE)
 e=_y(num)|_y(den)
 if len(e)==1:
  v=next(iter(e));pn,pd=expr_to_poly_1var(num,v),expr_to_poly_1var(den,v)
  if pn is not None and pd:
   g=poly1_gcd(pn,pd)
   if poly1_deg(g)>=1:pn,_=poly1_divmod(pn,g);pd,_=poly1_divmod(pd,g)
   ld=1
   for c in list(pn.values())+list(pd.values()):ld=ilcm(ld,c[1])
   inp={d:c[0]*(ld//c[1])for d,c in pn.items()};idp={d:c[0]*(ld//c[1])for d,c in pd.items()};gc_v=0
   for c in list(inp.values())+list(idp.values()):gc_v=igcd(gc_v,c)
   if gc_v>1:inp={d:c//gc_v for d,c in inp.items()};idp={d:c//gc_v for d,c in idp.items()}
   if idp and idp[max(idp.keys())]<0:inp={d:-c for d,c in inp.items()};idp={d:-c for d,c in idp.items()}
   return(poly1_to_expr({d:(c,1)for d,c in inp.items()},v),poly1_to_expr({d:(c,1)for d,c in idp.items()},v))
 a=list(num.factors if num.tag=='mul' else(num,));b=list(den.factors if den.tag=='mul' else(den,));i=0
 while i<len(a):
  if a[i]in b:b.remove(a[i]);a.pop(i)
  else:i+=1
 return(_j(a)if a else ONE,_j(b)if b else ONE)
def combine_fraction(e):n,d=_cf(*_af(e));return n/d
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
 if t=='add':return _i([_rsub(x,tgt,rep)for x in e.terms])
 if t=='mul':return _j([_rsub(x,tgt,rep)for x in e.factors])
 if t=='pow':return _rsub(e.base,tgt,rep)**_rsub(e.exp,tgt,rep)
 if t=='call':return _s(e.name,tuple(_rsub(a,tgt,rep)for a in e.args))
 return e
_p=(('sin','cos',1),('sec','tan',-1),('csc','cot',-1));_n=(('sin',-1,'cos',1),('cos',-1,'sin',1),('tan',1,'sec',1),('sec',-1,'tan',-1),('cot',1,'csc',1),('csc',-1,'cot',-1));_q=(('tan','cos','sin'),('tan','cot',None),('cot','sin','cos'),('sec','cos',None),('csc','sin',None))
def _b(e):
 if e.tag!='add':return e
 d,a=list(e.terms),True
 while a:
  a,h,j=False,{},-1
  for i,t in enumerate(d):
   if _x(t):j=i
   c,f=_split_coeff(t)
   if f is not None and f.tag=='pow' and f.exp==TWO and f.base.tag=='call' and len(f.base.args)==1 and f.base.name in('sin','cos','tan','sec','cot','csc'):h[(f.base.name,f.base.args[0])]=(i,c)
  for r,n,o in _p:
   for(k,b),(s,g)in list(h.items()):
    if k==r and(n,b)in h:
     u,p=h[(n,b)]
     if(o==1 and g==p)or(o==-1 and g==-p):d[s]=g;d.pop(u);a=True;break
   if a:break
  if a:
   e=_i(d)
   if e.tag!='add':return e
   d=list(e.terms);continue
  if j>=0 and len(d)==2:
   l=d[j]
   for(k,b),(_,g)in h.items():
    for v,q,w,m in _n:
     if k==v and((q==1 and g==l)or(q==-1 and g==-l)):return(l if m==1 else g)*(_c(w,b)**2)
 return _i(d)
def _d(e):
 if e.tag!='mul':return e
 b,a=list(e.factors),True
 while a:
  a=False
  for i,f in enumerate(b):
   c,g=(f.base,f.exp)if f.tag=='pow' else(f,ONE)
   if c.tag!='call' or len(c.args)!=1 or g.tag!='int' or g.v<=0:continue
   u=c.args[0]
   for n,o,d in _q:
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
    e=_j(b)
    if e.tag!='mul':return e
    b=list(e.factors);break
 return _j(b)
def _m(e):
 n,d=_af(e)
 if d.tag=='add' and len(d.terms)==2 and not _y(d):
  t0,t1=d.terms
  if any((t.tag=='pow' and t.exp==HALF)or(t.tag=='mul' and any(f.tag=='pow' and f.exp==HALF for f in t.factors))for t in(t0,t1)):
   b=t0-t1;a=_ex(d*b)
   if _w(a)and not _z(a):return _ex(n*b)/a
 return e
def _a(e,am='rad'):
 t=e.tag
 if t in('int','rat','flt','sym','str'):return e
 if t=='add':return _i([_a(x,am)for x in e.terms])
 if t=='mul':return _j([_a(x,am)for x in e.factors])
 if t=='pow':return _a(e.base,am)**_a(e.exp,am)
 if t=='call':return _s(e.name,tuple(_a(a,am)for a in e.args),am)
 if t=='rel':return Rel(e.op,_a(e.lhs,am),_a(e.rhs,am))
 if t in('lst','vec'):return(Lst if t=='lst' else Vec)(tuple(_a(x,am)for x in e.items))
 if t=='mat':return Mat(tuple(tuple(_a(c,am)for c in r)for r in e.rows))
 return e
def _g(e):
 if e.tag!='mul':return False
 return(any(f.tag=='add' or(f.tag=='pow' and f.base.tag=='add')for f in e.factors)and all(_x(f)or expr_to_mpoly(f)is not None for f in e.factors)and sum(1 for f in e.factors if not _x(f))>=2)
def simplify_expr(e,angle_mode='rad',keep_factored=False):
 e=_a(e,angle_mode)
 if e.tag in('int','rat','flt','sym','str','rel','lst','vec','set','mat'):return e
 if keep_factored and _g(e):return e
 if e.tag=='add':e=_b(_i([simplify_expr(x,angle_mode)for x in e.terms]))
 elif e.tag=='mul':e=_d(_j([simplify_expr(x,angle_mode)for x in e.factors]))
 elif e.tag=='pow':e=simplify_expr(e.base,angle_mode)**simplify_expr(e.exp,angle_mode)
 elif e.tag=='call':e=_s(e.name,tuple(simplify_expr(a,angle_mode)for a in e.args),angle_mode)
 e=_m(e)
 if e.tag in('add','mul','pow')and expr_size(e)<=80:
  b=combine_fraction(e)
  if b!=UNDEF and expr_size(b)<expr_size(e):e=_b(b)if b.tag=='add' else(_d(b)if b.tag=='mul' else b)
  n,d=_af(e)
  if not _o(d):
   c=_b(n)if n.tag=='add' else n;f=_b(d)if d.tag=='add' else d
   if c!=n or f!=d:e=_d(c/f)
 return e
_S=simplify_expr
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

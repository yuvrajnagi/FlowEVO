import gc;import sys;from fecore import(Int,Flt,Sym,Add,Pow,Call,Str,ZERO,ONE,NEG_ONE,TWO,HALF,PI,E,OO,NEG_OO,UNDEF,is_exact_num,is_zero,is_one,is_neg_one,is_neg_num,is_inf,num_as_rat,num_val,mk_rat,mk_mul,mk_add,has_sym,free_vars,subst,eval_call_basic,eval_num_ast as eval_num,);from fesimp import(expr_to_poly_1var,poly1_deg,_r_sub,_S,_af,_cf,_ex,_fnode,_rsub,combine_fraction,)
def _c(n,*a):return Call(n,a)
_P=Pow;_I=eval_call_basic;_f=has_sym;_H=free_vars;_j=subst;_y=expr_to_poly_1var;_z=is_zero;_o=is_one;_d=is_inf;_D=is_exact_num;_K=is_neg_num;_L=is_neg_one;_A=mk_rat;_B=mk_add;_J=mk_mul;_q=eval_num
def _a(b):
 if getattr(gc,'mem_free',None)is not None:
  a=False
  for m in b:
   if m in sys.modules:del sys.modules[m];a=True
  if a:gc.collect()
def _n(e,x,a=1):_a(('febase',));import fediff;r=fediff.diff_expr(e,x,a);_a(('fediff',));return r
def _s(e,x):
 if not _f(e,x):return(e,ONE)
 if e.tag=='mul':a=[f for f in e.factors if not _f(f,x)];b=[f for f in e.factors if _f(f,x)];return(_J(a)if a else ONE,_J(b)if b else ONE)
 return(ONE,e)
def _C(u,x):
 if not _f(u,x):return None
 p=_y(u,x)
 if p is not None and poly1_deg(p)==1:return(_A(*p[1]),_A(*p.get(0,(0,1))))
 a=_n(u,x);return None if(_z(a)or _f(a,x))else(a,_S(_j(u,x,ZERO)))
def _b(f,x,a,b='rad'):
 try:
  v=_S(_j(f,x,a),b)
  if v!=UNDEF and not _f(v,'undef')and not _f(v,'oo'):return v
 except Exception:pass
 _a(('febase',));return None
def _i(f,x):
 b,c=_af(f)
 for a,d in((b,True),(c,False)):
  if a.tag=='add' and len(a.terms)==2:
   t0,t1=a.terms
   if any((t.tag=='pow' and t.exp==HALF)or(t.tag=='mul' and any(sf.tag=='pow' and sf.exp==HALF for sf in t.factors))for t in(t0,t1)):e=t0-t1;g,h=_cf(*((_ex(b*e),c*e)if d else(b*e,_ex(c*e))));return g/h
 return None
def _m(f,x,e,d,g='rad'):a=1e-5 if d=='+' else-1e-5;b,c=_q(f,{x:e+a},angle_mode=g),_q(f,{x:e+a*0.1},angle_mode=g);return 0 if(b is None or c is None)else(1 if(b>0 and c>0)else(-1 if(b<0 and c<0)else 0))
def _g(f,x,sinf,am='rad',depth=0):
 if depth>5:return UNDEF
 if not _f(f,x):return f
 if f==Sym(x):return OO if sinf>0 else NEG_OO
 rec=lambda e2:_g(e2,x,sinf,am,depth+1);c,g=_s(f,x)
 if not _o(c):L=rec(g);return L if(L==UNDEF or L.tag=='str')else c*L
 if f.tag=='call' and len(f.args)==1:
  a=rec(f.args[0])
  if f.name in('sin','cos','tan'):
   if _d(a):return Str('does not exist (oscillates)')
   if a!=UNDEF and a.tag!='str':return _I(f.name,(a,),am)
  elif f.name=='ln':
   if _d(a)==1:return OO
   if _z(a):return NEG_OO
   if a!=UNDEF and a.tag!='str':return _I('ln',(a,),am)
  elif f.name=='atan':
   if _d(a)==1:return PI/2
   if _d(a)==-1:return-PI/2
   if a!=UNDEF and a.tag!='str':return _I('atan',(a,),am)
 if f.tag=='pow' and f.base==E:
  e=rec(f.exp)
  if _d(e)==1:return OO
  if _d(e)==-1:return ZERO
  if e!=UNDEF and e.tag!='str':return E**e
 d,b=_af(f);o,p=_y(d,x),_y(b,x)
 if o is not None and p:
  j,k=poly1_deg(o),poly1_deg(p)
  if j<k:return ZERO
  u=_A(*o[j])/_A(*p[k])
  if j==k:return u
  q=-1 if _K(u)else 1
  if sinf<0 and((j-k)&1):q=-q
  return OO if q>0 else NEG_OO
 if f.tag=='pow' and _f(f.base,x)and _f(f.exp,x):
  if _o(rec(f.base))and _d(rec(f.exp)):
   r=rec(f.exp*_c('ln',f.base))
   if r!=UNDEF and r.tag!='str':return E**r
 if f.tag=='add':
  s=_i(f,x)
  if s is not None and s!=f:return rec(s)
  ls=[rec(t)for t in f.terms]
  if all(l!=UNDEF and l.tag!='str' for l in ls):
   h=_B(ls)
   if h!=UNDEF:return h
 if not _o(b):
  m,n=rec(d),rec(b)
  if _d(m)and _d(n):
   i=_n(b,x)
   if not _z(i):return rec(_S(_n(d,x)/i,am))
  if m!=UNDEF and n!=UNDEF and m.tag!='str' and n.tag!='str' and _d(n)and not _d(m):return ZERO
 return _G(_S(_j(f,x,ONE/Sym('_t')),am),'_t',ZERO,'+' if sinf>0 else '-',am,depth+1)
def limit_one_sided(f,x,target,direction,angle_mode='rad',depth=0):
 if depth>5:return UNDEF
 if not _f(f,x):return f
 w=_d(target)
 if w:return _g(f,x,w,angle_mode,depth)
 a=lambda e2:limit_one_sided(e2,x,target,direction,angle_mode,depth+1);t=_q(target,{},angle_mode=angle_mode);o=_fnode(f,lambda n:n.tag=='call' and n.name=='abs' and _f(n,x))
 if o is not None and t is not None and direction in('+','-'):
  p=_m(o.args[0],x,t,direction,angle_mode)
  if p:return a(_S(_rsub(f,o,o.args[0]if p>0 else-o.args[0]),angle_mode))
 q=_b(f,x,target,angle_mode)
 if q is not None:return q
 c,g=_s(f,x)
 if not _o(c):L=a(g);return L if(L==UNDEF or L.tag=='str')else c*L
 if f.tag=='pow' and f.base==E:
  j=a(f.exp)
  if _d(j)==1:return OO
  if _d(j)==-1:return ZERO
  if j!=UNDEF and j.tag!='str':return E**j
 if f.tag=='call' and f.name=='ln' and len(f.args)==1 and _z(a(f.args[0])):return NEG_OO
 if f.tag=='add':
  l=_i(f,x)
  if l is not None and l!=f:
   r=a(l)
   if r!=UNDEF:return r
  y=combine_fraction(f)
  if y!=f:return a(y)
 if f.tag=='pow' and _f(f.base,x)and _f(f.exp,x):
  u,j=a(f.base),a(f.exp)
  if(_o(u)and _d(j))or(_z(u)and _z(j))or(_d(u)and _z(j)):
   v=a(f.exp*_c('ln',f.base))
   if v!=UNDEF and v.tag!='str':return E**v
 k,b=_cf(*_af(f));e=k/b
 if e!=f:
  q=_b(e,x,target,angle_mode)
  if q is not None:return q
 l=_i(e,x)
 if l is not None and l!=e:return _b(l,x,target,angle_mode)or a(l)
 m,d=_b(k,x,target,angle_mode),_b(b,x,target,angle_mode)
 if m is not None and d is not None and _z(m)and _z(d):
  h=_n(b,x)
  if not _z(h):return a(_S(_n(k,x)/h,angle_mode))
 if d is not None and _z(d)and m is not None and not _z(m):
  if t is not None and direction in('+','-'):
   p=_m(e,x,t,direction,angle_mode)
   if p:return OO if p>0 else NEG_OO
  return UNDEF
 if f.tag=='mul' and _o(b):
  for i,s in enumerate(f.factors):
   z=_b(s,x,target,angle_mode)
   if z is not None and _z(z):
    A=_n(ONE/s,x)
    if not _z(A):
     r=a(_S(_n(_J(f.factors[:i]+f.factors[i+1:]),x)/A,angle_mode))
     if r!=UNDEF:return r
 if not _o(b)and(m is None or _d(m))and(d is None or _d(d)):
  h=_n(b,x)
  if not _z(h):return a(_S(_n(k,x)/h,angle_mode))
 return UNDEF
_G=limit_one_sided
def limit_expr(f,x,target,direction=None,angle_mode='rad'):
 f,target=_S(f,angle_mode),_S(target,angle_mode)
 if _d(target):return _g(f,x,_d(target),angle_mode)
 if direction in('+','-'):return _G(f,x,target,direction,angle_mode)
 if _fnode(f,lambda n:n.tag=='call' and n.name=='abs' and _f(n,x))is None:
  a=_b(f,x,target,angle_mode)
  if a is not None:return a
 L,R=_G(f,x,target,'-',angle_mode),_G(f,x,target,'+',angle_mode)
 if L==R and L!=UNDEF:return L
 if L!=UNDEF or R!=UNDEF:import fefmt;return Str('does not exist: '+(fefmt.to_str(L)if L!=UNDEF else 'undefined')+' from the left, '+(fefmt.to_str(R)if R!=UNDEF else 'undefined')+' from the right')
 return UNDEF
def _E(f,n):
 r,q=ONE,ONE
 def _w(nd,sg):
  nonlocal r,q
  if nd.tag=='mul':
   for b in nd.factors:_w(b,sg)
   return
  if nd.tag=='pow':
   if not _f(nd.base,n)and _f(nd.exp,n):
    a=_C(nd.exp,n)
    if a:r,q=r*(nd.base**(Int(sg)*a[0])),q*(nd.base**(Int(sg)*a[1]));return
   if _L(nd.exp):_w(nd.base,-sg);return
  q=(q*nd)if sg>0 else(q/nd)
 _w(f,1);return(_S(q),_S(r))
def _x(f,n,e):
 h,i=_af(f)
 if _y(h,n)is None or _y(i,n)is None:return None
 import fealg;p=fealg.partfrac_expr(f,n)
 if p.tag!='add':return None
 a=[]
 for t in p.terms:
  q,u=_af(t)
  if _f(q,n):return None
  b=_C(u,n)
  if not b or not _D(b[0])or not _D(b[1]):return None
  c=num_as_rat(b[1]/b[0])
  if c is None:return None
  a.append((q/b[0],c))
 j,d,k=a[0][1],[],ZERO
 for l,c in a:
  r=_r_sub(c,j)
  if r[1]!=1:return None
  d.append(r[0]);k=k+l
 if not _z(k):return None
 M,g=max(d),ZERO
 for(l,c),v in zip(a,d):
  o=_A(*c)
  for m in range(M-v):
   s=Int(e+m)+o
   if _z(s):return Str('diverges')
   g=g+l/s
 return _S(g)
def _p(c,f,n,b,d):
 a=c
 for k in range(b,d):a=a-_j(f,n,Int(k))
 for k in range(d,b):a=a+_j(f,n,Int(k))
 return _S(a)
def sum_expr(f,n,lo,hi,angle_mode='rad'):
 f,lo,hi=_S(f,angle_mode),_S(lo,angle_mode),_S(hi,angle_mode)
 if lo.tag=='int' and hi.tag=='int':
  a,b=lo.v,hi.v
  if b<a:return ZERO
  if b-a<=250:return _S(_B([_S(_j(f,n,Int(k)),angle_mode)for k in range(a,b+1)]),angle_mode)
  if b-a<=50000:
   s=0.0
   for k in range(a,b+1):
    v=_q(f,{n:float(k)},angle_mode=angle_mode)
    if v is None:return UNDEF
    s+=v
   return Flt(s)
 if lo.tag=='int' and not _d(hi)and hi.tag=='sym':
  p=_y(f,n)
  if p is not None and poly1_deg(p)<=3:N=hi;fs=(N,N*(N+1)/2,N*(N+1)*(2*N+1)/6,(N**2)*((N+1)**2)/4);s=_B([_A(*pq)*fs[d]for d,pq in p.items()]);return _S(_p(s,f,n,1,lo.v)if lo.v!=1 else s,angle_mode)
 if _d(hi)==1 and lo.tag=='int':
  a,g=lo.v,Sym(n);q,r=_E(f,n);c=_q(r,{})
  if not _f(q,n):
   if c is not None and abs(c)>=1.0-1e-12:return Str('diverges')
   if c is not None or _H(r):return _S((q*(r**Int(a)))/(1-r),angle_mode)
  m=_S(q*g)
  if not _f(m,n):
   if c is not None:
    if c>=1.0-1e-12 or c<-1.0-1e-12:return Str('diverges')
    return _p(-m*_c('ln',TWO if abs(c+1.0)<1e-12 else 1-r),f,n,1,a)
   if _H(r):return _p(-m*_c('ln',1-r),f,n,1,a)
  t=_S(q/g)
  if not _f(t,n):
   if c is not None and abs(c)>=1.0-1e-12:return Str('diverges')
   if c is not None or _H(r):return _p(t*r/((1-r)**2),f,n,1,a)
  u=_S(q*_c('fact',g))
  if not _f(u,n):return _p(u*(E**r),f,n,0,a)
  if not _f(r,n)and r in(ONE,NEG_ONE):
   o,h=_s(q,n);i=NEG_ONE if h==g else(-h.exp if(h.tag=='pow' and h.base==g and _D(h.exp))else None)
   if i is not None:
    w=num_val(i)
    if r==ONE:
     if w<=1.0:return Str('diverges')
     for k,x in((2,6),(4,90),(6,945)):
      if i==Int(k):return _p(o*(PI**k)/x,f,n,1,a)
    else:
     if w<=0.0:return Str('diverges')
     if i==ONE:return _p(-o*_c('ln',TWO),f,n,1,a)
     if i==TWO:return _p(-o*(PI**2)/12,f,n,1,a)
  if r==NEG_ONE:
   j=_S(q*(2*g+1))
   if not _f(j,n):return _p(j*PI/4,f,n,0,a)
  l=_x(f,n,a)
  if l is not None:return l
  if not(_H(f)-{n}):
   e=limit_expr(f,n,OO,None,angle_mode)
   if e.tag=='str' or _d(e)or(e!=UNDEF and not _z(e)):return Str('diverges')
 return _c('sum',f,Sym(n),lo,hi)
def taylor_expr(f,x,center=ZERO,order=5,angle_mode='rad'):
 n=max(0,min(15,order.v if order.tag=='int' else int(order)));c=Sym(x)if _z(center)else Sym(x)-center;d,a,g=[],_S(f,angle_mode),1
 for k in range(n+1):
  if k:a=_n(a,x,1);g*=k
  e=_b(a,x,center,angle_mode)or limit_expr(a,x,center,None,angle_mode)
  if e is None or e==UNDEF or e.tag=='str' or _d(e):return UNDEF
  b=_S(e/Int(g),angle_mode)
  if not _z(b):d.append(b if k==0 else((c if _o(b)else b*c)if k==1 else(_P(c,Int(k))if _o(b)else b*_P(c,Int(k)))))
 d.append(_c('O',_P(c,Int(n+1))));return d[0]if len(d)==1 else Add(tuple(d))
def riemann_expr(f,x,a,b,n,method='left',angle_mode='rad'):
 ni=n.v if n.tag=='int' else int(_q(n,{})or 0)
 if not(0<ni<=10000):return UNDEF
 m=(method.name if method.tag=='sym' else(method.text if method.tag=='str' else str(method))).lower();d=m in('trap','trapezoid');c=m in('simp','simpson')and(ni&1)==0
 if ni<=50 and _D(a)and _D(b):
  dx=(b-a)/Int(ni)
  if d:return _S(dx*(HALF*(_j(f,x,a)+_j(f,x,b))+_B([_j(f,x,a+Int(k)*dx)for k in range(1,ni)])),angle_mode)
  if c:return _S((dx/3)*(_j(f,x,a)+_j(f,x,b)+_B([Int(4 if(k&1)else 2)*_j(f,x,a+Int(k)*dx)for k in range(1,ni)])),angle_mode)
  off=ZERO if m=='left' else(ONE if m=='right' else HALF);return _S(dx*_B([_j(f,x,a+(Int(k)+off)*dx)for k in range(ni)]),angle_mode)
 g,i=_q(a,{},angle_mode=angle_mode),_q(b,{},angle_mode=angle_mode)
 if g is None or i is None:return UNDEF
 h=(i-g)/ni;e=lambda xp:_q(f,{x:xp},angle_mode=angle_mode)
 if d or c:
  j,l=e(g),e(i)
  if j is None or l is None:return UNDEF
  s=(j+l)if c else 0.5*(j+l)
  for k in range(1,ni):
   v=e(g+k*h)
   if v is None:return UNDEF
   s+=((4.0 if(k&1)else 2.0)if c else 1.0)*v
  return Flt(s*h/(3.0 if c else 1.0))
 off=0.0 if m=='left' else(1.0 if m=='right' else 0.5);s=0.0
 for k in range(ni):
  v=e(g+(k+off)*h)
  if v is None:return UNDEF
  s+=v
 return Flt(s*h)

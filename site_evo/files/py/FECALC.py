import gc;import math;import sys;from fecore import(Int,Rat,Flt,Sym,Pow,Call,Str,ZERO,ONE,NEG_ONE,TWO,HALF,E,UNDEF,is_zero,is_one,is_neg_one,is_inf,mk_rat,mk_mul,mk_add,has_sym,free_vars,subst,eval_call_basic,eval_num_ast as eval_num);from fesimp import(expr_to_poly_1var,poly1_deg,_S,_af,_cf,_ex,_fnode,_rsub)
def _c(n,*a):return Call(n,a)
_P=Pow;_L=eval_call_basic;_b=has_sym;_M=free_vars;_s=subst;_f=expr_to_poly_1var;_z=is_zero;_o=is_one;_n=is_inf;_K=is_neg_one;_q=mk_rat;_I=mk_add;_C=mk_mul;_p=eval_num
def diff_expr(e,var_name,order=1):
 import fediff;r=fediff.diff_expr(e,var_name,order)
 if getattr(gc,'mem_free',None)is not None and 'fediff' in sys.modules:del sys.modules['fediff'];gc.collect()
 return r
_E=diff_expr
def _a(u,x):
 if not _b(u,x):return None
 a=_E(u,x);return None if(_z(a)or _b(a,x))else(a,_S(_s(u,x,ZERO)))
def _B(e,x):
 if not _b(e,x):return(e,ONE)
 if e.tag=='mul':a=[f for f in e.factors if not _b(f,x)];b=[f for f in e.factors if _b(f,x)];return(_C(a)if a else ONE,_C(b)if b else ONE)
 return(ONE,e)
def _m(f,x):
 if not _b(f,x):return f*Sym(x)
 if f==Sym(x):return HALF*_P(Sym(x),TWO)
 if f.tag=='pow':
  b,g=f.base,f.exp
  if not _b(g,x):
   d=_a(b,x)
   if d:a=d[0];return _c('ln',_c('abs',b))/a if _K(g)else(b**(g+1))/(a*(g+1))
   if b.tag=='call' and len(b.args)==1 and g.tag=='int':
    u,k,c=b.args[0],g.v,b.name;e=_a(u,x)
    if e:
     a=e[0]
     if c=='cos' and k<0:c,k='sec',-k
     elif c=='sin' and k<0:c,k='csc',-k
     if c=='sec' and k==1:return _c('ln',_c('abs',_c('sec',u)+_c('tan',u)))/a
     if c=='csc' and k==1:return-_c('ln',_c('abs',_c('csc',u)+_c('cot',u)))/a
     if c=='sec' and k==2:return _c('tan',u)/a
     if c=='csc' and k==2:return-_c('cot',u)/a
     if c=='sec' and k==3:return(_c('sec',u)*_c('tan',u)+_c('ln',_c('abs',_c('sec',u)+_c('tan',u))))/(2*a)
     if c=='csc' and k==3:return(-_c('csc',u)*_c('cot',u)+_c('ln',_c('abs',_c('csc',u)-_c('cot',u))))/(2*a)
     if c=='tan' and k==2:return _c('tan',u)/a-Sym(x)
     if c=='cot' and k==2:return-_c('cot',u)/a-Sym(x)
     if c=='sin' and k==2:return HALF*Sym(x)-_c('sin',2*u)/(4*a)
     if c=='cos' and k==2:return HALF*Sym(x)+_c('sin',2*u)/(4*a)
  if not _b(b,x):
   d=_a(g,x)
   if d:return f/d[0]if b==E else f/(d[0]*_L('ln',(b,)))
 if f.tag=='call' and len(f.args)==1:
  u=f.args[0];d=_a(u,x)
  if d:
   a,c=d[0],f.name
   if c=='sin':return-_c('cos',u)/a
   if c=='cos':return _c('sin',u)/a
   if c=='tan':return-_c('ln',_c('abs',_c('cos',u)))/a
   if c=='cot':return _c('ln',_c('abs',_c('sin',u)))/a
   if c=='sec':return _c('ln',_c('abs',_c('sec',u)+_c('tan',u)))/a
   if c=='csc':return-_c('ln',_c('abs',_c('csc',u)+_c('cot',u)))/a
   if c=='ln':return(u*_c('ln',u)-u)/a
   if c=='log':return(u*_c('ln',u)-u)/(a*_c('ln',Int(10)))
   if c=='sinh':return _c('cosh',u)/a
   if c=='cosh':return _c('sinh',u)/a
   if c=='tanh':return _c('ln',_c('cosh',u))/a
   if c=='asin':return(u*_c('asin',u)+(1-u**2)**HALF)/a
   if c=='acos':return(u*_c('acos',u)-(1-u**2)**HALF)/a
   if c=='atan':return(u*_c('atan',u)-HALF*_c('ln',1+u**2))/a
   if c=='abs':return HALF*u*_c('abs',u)/a
 if f.tag=='mul' and len(f.factors)==2:
  h,i=f.factors
  if h.tag=='call' and i.tag=='call' and h.args==i.args and len(h.args)==1:
   d=_a(h.args[0],x)
   if d:
    s={h.name,i.name}
    if s=={'sec','tan'}:return _c('sec',h.args[0])/d[0]
    if s=={'csc','cot'}:return-_c('csc',h.args[0])/d[0]
 return None
def _g(f,x):
 c,u,m,n=ONE,None,0,0
 def _w(nd,em):
  nonlocal c,u,m,n
  if not _b(nd,x):c=c*(nd**Int(em));return True
  if nd.tag=='mul':return all(_w(sf,em)for sf in nd.factors)
  if nd.tag=='pow' and nd.exp.tag=='int':return _w(nd.base,em*nd.exp.v)
  if nd.tag=='call' and len(nd.args)==1 and nd.name in('sin','cos','tan','sec','csc','cot'):
   if u is None:u=nd.args[0]
   elif u!=nd.args[0]:return False
   a=nd.name
   if a=='sin':m+=em
   elif a=='cos':n+=em
   elif a=='tan':m+=em;n-=em
   elif a=='cot':m-=em;n+=em
   elif a=='sec':n-=em
   elif a=='csc':m-=em
   return True
  return False
 if not _w(f,1)or u is None:return None
 b=_a(u,x)
 if not b:return None
 a,k,t=b[0],-(m+n),Sym('_tp')
 for d,g,h,i,j,o in((k>=2 and(k&1)==0 and m>=0,m,k//2-1,1,1,'tan'),(k>=2 and(k&1)==0 and n>=0,n,k//2-1,1,-1,'cot'),((n&1)and n>=1 and(not((m&1)and m>=1)or n<=m),m,(n-1)//2,-1,1,'sin'),((m&1)and m>=1,n,(m-1)//2,-1,-1,'cos'),):
  if d:
   F=_x(_ex((t**Int(g))*((1+Int(i)*t**2)**Int(h))),'_tp',3)
   if F is not None:return((c if j>0 else-c)*_s(F,'_tp',_c(o,u)))/a
 if m>=0 and n>=0 and not(m&1)and not(n&1)and m+n<=8:e=_c('cos',2*u);return _x(_ex(c*((HALF*(1-e))**Int(m//2))*((HALF*(1+e))**Int(n//2))),x,3)
 if m>=3 and n==-m:
  l=_g(_c('tan',u)**Int(m-2),x)
  if l is not None:return c*((_c('tan',u)**Int(m-1))/(Int(m-1)*a)-l)
 return None
def _d(e,x):
 p=_f(e,x)
 if p is None:return None
 xs=Sym(x);return _I([_q(pn,qn*(d+1))*(xs**Int(d+1))for d,(pn,qn)in p.items()])if p else ZERO
def _j(t,x):
 if _f(t,x)is not None:return _d(t,x)
 c,g=_B(t,x)
 if not _o(c):k=_j(g,x);return None if k is None else c*k
 l=_m(t,x)
 if l is not None:return l
 e,d=_af(t);h,j=_f(d,x),_f(e,x)
 if h is not None and j is not None and poly1_deg(h)==2 and poly1_deg(j)<=1:
  a,b,q=_q(*h.get(2,(0,1))),_q(*h.get(1,(0,1))),_q(*h.get(0,(0,1)));B,C=_q(*j.get(1,(0,1))),_q(*j.get(0,(0,1)));m=4*a*q-b**2;n=_p(m,{})
  if n is not None and n>0:
   f=[]if _z(B)else[(B/(2*a))*_c('ln',d)];o=C-B*b/(2*a)
   if not _z(o):p=m**HALF;f.append((2*o/p)*_c('atan',(2*a*Sym(x)+b)/p))
   return _I(f)if f else ZERO
 if d.tag=='pow' and d.exp.tag=='int' and d.exp.v>=2 and not _b(e,x):
  i=_a(d.base,x)
  if i:return e/(i[0]*Int(1-d.exp.v)*(d.base**Int(d.exp.v-1)))
 return None
def _H(f,x):
 b,c=_cf(*_af(f));e,d=_f(b,x),_f(c,x)
 if e is None or not d:return None
 if poly1_deg(d)==0:return _d(b/c,x)
 import fefac;pf=fefac.partfrac_expr(b/c,x)
 if getattr(gc,'mem_free',None)is not None and 'fefac' in sys.modules:del sys.modules['fefac'];gc.collect()
 acc=[_j(t,x)for t in(pf.terms if pf.tag=='add' else(pf,))];return _I(acc)if all(a is not None for a in acc)else None
def _i(f,x):
 b=_fnode(f,lambda n:n.tag=='pow' and n.exp.tag=='rat' and n.exp.q==2 and _b(n.base,x)and _f(n.base,x)is not None and poly1_deg(_f(n.base,x))==2)
 if b is None:return None
 p=_f(b.base,x);A,B,C=_q(*p.get(2,(0,1))),_q(*p.get(1,(0,1))),_q(*p.get(0,(0,1)))
 if not _z(B):r=B/(2*A);h=Sym('_qs');t=_i(_S(_s(f,x,h-r)),'_qs');return None if t is None else _s(t,'_qs',Sym(x)+r)
 i,j=_p(A,{}),_p(C,{})
 if not i or not j:return None
 m,g=Sym(x),b.exp.p;v,e=_B(_S(f/b),x);k=0 if _o(e)else(1 if e==m else(e.exp.v if(e.tag=='pow' and e.base==m and e.exp.tag=='int')else None))
 if k is None:return None
 if(k&1)and k>=1:h=Sym('_qu');F=_x(_ex((v/(2*A))*(((h-C)/A)**Int((k-1)//2))*(h**Rat(g,2))),'_qu',4);return None if F is None else _s(F,'_qu',b.base)
 s=(-A if i<0 else A)**HALF;d=-C if j<0 else C;y=d**HALF;u,a,w=s*m,b.base**HALF,v/(s**Int(k+1))
 if i<0 and j>0:o=_c('asin',u/y);c={(0,-1):o,(0,1):HALF*(u*a+d*o),(0,-3):u/(d*a),(2,-1):HALF*(d*o-u*a),(-2,-1):-a/(d*u)};return w*c[(k,g)]if(k,g)in c else None
 if i>0:l=ONE if j>0 else NEG_ONE;q=_c('ln',_c('abs',u+a));c={(0,-1):q,(0,1):HALF*(u*a+l*d*q),(0,-3):l*u/(d*a),(2,-1):HALF*(u*a-l*d*q),(-2,-1):-l*a/(d*u)};return w*c[(k,g)]if(k,g)in c else None
 return None
def _A(f,x,c):
 cands,b=[],set()
 def _col(e):
  if not _b(e,x)or e==Sym(x):return
  t=e.tag
  if t=='call':
   for a in e.args:
    if _b(a,x)and a!=Sym(x):cands.append(a)
    _col(a)
   cands.append(e)
  elif t=='pow':
   for p in(e.base,e.exp):
    if _b(p,x)and p!=Sym(x):cands.append(p)
    _col(p)
  elif t=='mul':
   for b in e.factors:_col(b)
  elif t=='add':
   cands.append(e)
   for b in e.terms:_col(b)
 _col(f);h=Sym('_u')
 for u in cands:
  if u in b or u==f:continue
  b.add(u);i=_E(u,x)
  if _z(i):continue
  g=_S(_rsub(_S(f/i),u,h))
  if _b(g,x):
   d=_a(u,x)
   if d:g=_S(_s(g,x,(h-d[1])/d[0]))
  if not _b(g,x):
   j=_x(g,'_u',c+1)
   if j is not None:return _S(_s(j,'_u',u))
 return None
def _D(f,x,c):
 if c>=3:return None
 if f.tag=='mul':
  k,h,rest=None,None,[]
  for fac in f.factors:
   if k is None and fac.tag=='pow' and fac.base==E and _a(fac.exp,x):k=fac
   elif h is None and fac.tag=='call' and fac.name in('sin','cos')and len(fac.args)==1 and _a(fac.args[0],x):h=fac
   else:rest.append(fac)
  if k is not None and h is not None and all(not _b(r,x)for r in rest):a,b,e=_a(k.exp,x)[0],_a(h.args[0],x)[0],h.args[0];n=(a*_c('sin',e)-b*_c('cos',e))if h.name=='sin' else(a*_c('cos',e)+b*_c('sin',e));return((_C(rest)if rest else ONE)*k*n)/(a**2+b**2)
 else:
  if f.tag=='pow' and f.base.tag=='call' and f.base.name in('ln','asin','acos','atan')and f.exp.tag=='int' and 2<=f.exp.v<=4:v=Sym(x);d=_x(v*_E(f,x),x,c+1);return None if d is None else _S(f*v-d)
  return None
 facs=list(f.factors)
 def _rk(fac):
  if not _b(fac,x):return 99
  b=fac.base if fac.tag=='pow' else fac
  if b.tag=='call' and b.name in('ln','log','logb'):return 1
  if b.tag=='call' and b.name in('asin','acos','atan'):return 2
  if _f(fac,x)is not None:return 3
  if b.tag=='call' and b.name in('sin','cos','sec','csc','tan','cot'):return 4
  return 5 if(fac.tag=='pow' and not _b(fac.base,x))else 6
 pf=[fac for fac in facs if _f(fac,x)is not None and _b(fac,x)];of=[fac for fac in facs if fac not in pf]
 if pf and of and all(_rk(y)>=4 for y in of):
  p=_ex(_C(pf));o=_f(p,x)
  if o is not None and 1<=poly1_deg(o)<=5:
   l,m,g,q,s=p,_C(of),ONE,[],True
   for _ in range(poly1_deg(o)+1):
    m=_m(m,x)
    if m is None:s=False;break
    q.append(g*l*m);l=_E(l,x);g=-g
    if _z(l):break
   if s and _z(l):return _S(_ex(_I(q)))
 for i in sorted(range(len(facs)),key=lambda j:_rk(facs[j])):
  if _rk(facs[i])>3:break
  u,t=facs[i],_C(facs[:i]+facs[i+1:]);v=_x(t,x,c+1)
  if v is None:continue
  d=_x(_S(v*_E(u,x)),x,c+1)
  if d is not None:return _S(u*v-d)
 return None
def indef_integrate(f,x,depth=0):
 if depth>5:return None
 f=_S(f)
 if _z(f):return ZERO
 if not _b(f,x):return f*Sym(x)
 c,g=_B(f,x)
 if not _o(c):b=indef_integrate(g,x,depth);return None if b is None else _S(c*b)
 if f.tag=='add':
  ps=[indef_integrate(t,x,depth)for t in f.terms]
  if all(p is not None for p in ps):return _S(_I(ps))
 for d in(_m,_d,_g,_H,_i):
  r=d(f,x)
  if r is not None:return _S(r)
 if depth<4:
  r=_A(f,x,depth)
  if r is not None:return r
 r=_D(f,x,depth)
 if r is not None:return r
 a=_ex(f);return indef_integrate(a,x,depth+1)if(a!=f and a.tag=='add')else None
_x=indef_integrate;integrate_indef=indef_integrate
def _G(f,x,a,b,c='rad'):
 if a==b:return 0.0
 n=64;h=(b-a)/n;d,e=_p(f,{x:a},angle_mode=c),_p(f,{x:b},angle_mode=c)
 if d is None or e is None:
  s=0.0
  for k in range(n):
   v=_p(f,{x:a+(k+0.5)*h},angle_mode=c)
   if v is None:return None
   s+=v
  return s*h
 s=d+e
 for k in range(1,n):
  v=_p(f,{x:a+k*h},angle_mode=c)
  if v is None:return None
  s+=(4.0 if(k&1)else 2.0)*v
 return s*h/3.0
def _y(F,x,a,d,b='rad'):
 if _n(a):import felim;return felim.limit_expr(F,x,a,None,b)
 try:
  v=_S(_s(F,x,a),b)
  if v!=UNDEF and not _n(v)and not _b(v,'undef')and not _b(v,'oo'):return v
 except Exception:pass
 import felim;return felim.limit_expr(F,x,a,d,b)
def _J(F,x,a,b,c='rad'):
 vb,va=_y(F,x,b,None if _n(b)else '-',c),_y(F,x,a,None if _n(a)else '+',c)
 if any(v is None or v==UNDEF or v.tag=='str' or _n(v)for v in(va,vb)):return Str('diverges')
 r=_S(vb-va,c);return Str('diverges')if(r==UNDEF or _n(r))else r
def def_integrate(f,x,a,b,angle_mode='rad'):
 a,b=_S(a,angle_mode),_S(b,angle_mode)
 if a==b:return ZERO
 _,j=_af(f);c=-math.inf if _n(a)==-1 else(math.inf if _n(a)==1 else _p(a,{},angle_mode=angle_mode));d=-math.inf if _n(b)==-1 else(math.inf if _n(b)==1 else _p(b,{},angle_mode=angle_mode));pin=[]
 if _b(j,x)and c is not None and d is not None:
  m,n=(c,d)if c<d else(d,c);import fealg
  for p in fealg.solve_1var(j,x,False,angle_mode):
   k=_p(p,{},angle_mode=angle_mode)
   if k is not None and m+1e-9<k<n-1e-9:pin.append((k,p))
 F=_x(f,x)
 if F is not None:
  if pin:
   pin.sort(key=lambda t:t[0]);e=[a]+[p for _,p in pin]+[b];g=ZERO
   for i in range(len(e)-1):
    h=_J(F,x,e[i],e[i+1],angle_mode)
    if h.tag=='str':return h
    g=g+h
   return _S(g,angle_mode)
  return _J(F,x,a,b,angle_mode)
 if c is not None and d is not None and not math.isinf(c)and not math.isinf(d):
  l=_G(f,x,c,d,angle_mode)
  if l is not None:return Flt(l)
 return _c('integrate',f,Sym(x),a,b)
def limit_one_sided(f,x,target,direction,angle_mode='rad',depth=0):import felim;return felim.limit_one_sided(f,x,target,direction,angle_mode,depth)
def limit_expr(f,x,target,direction=None,angle_mode='rad'):import felim;return felim.limit_expr(f,x,target,direction,angle_mode)
def sum_expr(f,n,lo,hi,angle_mode='rad'):import felim;return felim.sum_expr(f,n,lo,hi,angle_mode)
def taylor_expr(f,x,center=ZERO,order=5,angle_mode='rad'):import felim;return felim.taylor_expr(f,x,center,order,angle_mode)
def riemann_expr(f,x,a,b,n,method='left',angle_mode='rad'):import felim;return felim.riemann_expr(f,x,a,b,n,method,angle_mode)

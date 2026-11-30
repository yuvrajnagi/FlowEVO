import math;import fecore as fc;from fecore import(Int,Rat,Flt,Sym,Add,Pow,Call,Str,ZERO,ONE,NEG_ONE,TWO,HALF,PI,E,OO,NEG_OO,UNDEF,is_num,is_exact_num,is_zero,is_one,is_neg_one,is_neg_num,is_inf,num_as_rat,num_val,mk_rat,mk_mul,mk_add,has_sym,free_vars,subst,eval_call_basic);from feparse import(eval_num_ast as eval_num,to_str,expr_to_poly_1var,poly1_deg,_r_sub)
def _c(n,*a):return Call(n,a)
_P=Pow;_ec=eval_call_basic;_hv=has_sym;_fv=free_vars;_sb=subst;_p1=expr_to_poly_1var;_z=is_zero;_o=is_one;_in=is_inf;_nm=is_num;_em=is_exact_num;_ng=is_neg_num;_no=is_neg_one;_mr=mk_rat;_ma=mk_add;_mm=mk_mul;_en=eval_num;from fealg import(_S,_af,_cf,_ex,_fnode,_rsub,_s1,combine_fraction,partfrac_expr)
def diff_expr(e,var_name,order=1):
 if order<=0:return e
 if e.tag=='rel' and e.op=='=':F=e.lhs-e.rhs;c=_fv(F)-{var_name};b='y' if 'y' in c else(sorted(c)[0]if c else None);return _S(-diff_expr(F,var_name,1)/diff_expr(F,b,1))if b else diff_expr(F,var_name,order)
 a=e
 for _ in range(order):a=_S(_D(a,var_name))
 return a
_df=diff_expr
def _D(e,x):
 t=e.tag
 if t in('int','rat','flt','str'):return ZERO
 if t=='sym':return ONE if e.name==x else ZERO
 if not _hv(e,x):return ZERO
 if t=='add':return _ma([_D(y,x)for y in e.terms])
 if t=='mul':fs=e.factors;h=[_mm(list(fs[:i])+[df]+list(fs[i+1:]))for i,f in enumerate(fs)for df in(_D(f,x),)if not _z(df)];return _ma(h)if h else ZERO
 if t=='pow':
  b,g=e.base,e.exp;j,k=_hv(b,x),_hv(g,x)
  if j and not k:return g*(b**(g-1))*_D(b,x)
  if not j and k:return e*(ONE if b==E else _ec('ln',(b,)))*_D(g,x)
  return e*(_D(g,x)*_ec('ln',(b,))+g*_D(b,x)/b)
 if t=='call':
  c,a=e.name,e.args
  if len(a)==1:
   u=a[0];d=_D(u,x)
   if _z(d):return ZERO
   if c=='sin':return _c('cos',u)*d
   if c=='cos':return-_c('sin',u)*d
   if c=='tan':return(_c('sec',u)**2)*d
   if c=='cot':return-(_c('csc',u)**2)*d
   if c=='sec':return _c('sec',u)*_c('tan',u)*d
   if c=='csc':return-_c('csc',u)*_c('cot',u)*d
   if c=='asin':return d/((1-u**2)**HALF)
   if c=='acos':return-d/((1-u**2)**HALF)
   if c=='atan':return d/(1+u**2)
   if c=='sinh':return _c('cosh',u)*d
   if c=='cosh':return _c('sinh',u)*d
   if c=='tanh':return d/(_c('cosh',u)**2)
   if c=='ln':return d/u
   if c=='log':return d/(u*_c('ln',Int(10)))
   if c=='abs':return u*d/_c('abs',u)
  if c=='logb' and len(a)==2:u,b=a;return _D(u,x)/(u*_ec('ln',(b,)))if not _hv(b,x)else _D(_c('ln',u)/_c('ln',b),x)
  return _c('diff',e,Sym(x))
 return ZERO
def _f(u,x):
 if not _hv(u,x):return None
 a=_df(u,x);return None if(_z(a)or _hv(a,x))else(a,_S(_sb(u,x,ZERO)))
def _q(e,x):
 if not _hv(e,x):return(e,ONE)
 if e.tag=='mul':a=[f for f in e.factors if not _hv(f,x)];b=[f for f in e.factors if _hv(f,x)];return(_mm(a)if a else ONE,_mm(b)if b else ONE)
 return(ONE,e)
def _x(f,x):
 if not _hv(f,x):return f*Sym(x)
 if f==Sym(x):return HALF*_P(Sym(x),TWO)
 if f.tag=='pow':
  b,g=f.base,f.exp
  if not _hv(g,x):
   d=_f(b,x)
   if d:a=d[0];return _c('ln',_c('abs',b))/a if _no(g)else(b**(g+1))/(a*(g+1))
   if b.tag=='call' and len(b.args)==1 and g.tag=='int':
    u,k,c=b.args[0],g.v,b.name;e=_f(u,x)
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
  if not _hv(b,x):
   d=_f(g,x)
   if d:return f/d[0]if b==E else f/(d[0]*_ec('ln',(b,)))
 if f.tag=='call' and len(f.args)==1:
  u=f.args[0];d=_f(u,x)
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
   d=_f(h.args[0],x)
   if d:
    s={h.name,i.name}
    if s=={'sec','tan'}:return _c('sec',h.args[0])/d[0]
    if s=={'csc','cot'}:return-_c('csc',h.args[0])/d[0]
 return None
def _s(f,x):
 c,u,m,n=ONE,None,0,0
 def _w(nd,em):
  nonlocal c,u,m,n
  if not _hv(nd,x):c=c*(nd**Int(em));return True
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
 b=_f(u,x)
 if not b:return None
 a,k,t=b[0],-(m+n),Sym('_tp')
 for d,g,h,i,j,o in((k>=2 and(k&1)==0 and m>=0,m,k//2-1,1,1,'tan'),(k>=2 and(k&1)==0 and n>=0,n,k//2-1,1,-1,'cot'),((n&1)and n>=1 and(not((m&1)and m>=1)or n<=m),m,(n-1)//2,-1,1,'sin'),((m&1)and m>=1,n,(m-1)//2,-1,-1,'cos'),):
  if d:
   F=_ii(_ex((t**Int(g))*((1+Int(i)*t**2)**Int(h))),'_tp',3)
   if F is not None:return((c if j>0 else-c)*_sb(F,'_tp',_c(o,u)))/a
 if m>=0 and n>=0 and not(m&1)and not(n&1)and m+n<=8:e=_c('cos',2*u);return _ii(_ex(c*((HALF*(1-e))**Int(m//2))*((HALF*(1+e))**Int(n//2))),x,3)
 if m>=3 and n==-m:
  l=_s(_c('tan',u)**Int(m-2),x)
  if l is not None:return c*((_c('tan',u)**Int(m-1))/(Int(m-1)*a)-l)
 return None
def _p(e,x):
 p=_p1(e,x)
 if p is None:return None
 xs=Sym(x);return _ma([_mr(pn,qn*(d+1))*(xs**Int(d+1))for d,(pn,qn)in p.items()])if p else ZERO
def _B(t,x):
 if _p1(t,x)is not None:return _p(t,x)
 c,g=_q(t,x)
 if not _o(c):k=_B(g,x);return None if k is None else c*k
 l=_x(t,x)
 if l is not None:return l
 e,d=_af(t);h,j=_p1(d,x),_p1(e,x)
 if h is not None and j is not None and poly1_deg(h)==2 and poly1_deg(j)<=1:
  a,b,q=_mr(*h.get(2,(0,1))),_mr(*h.get(1,(0,1))),_mr(*h.get(0,(0,1)));B,C=_mr(*j.get(1,(0,1))),_mr(*j.get(0,(0,1)));m=4*a*q-b**2;n=_en(m,{})
  if n is not None and n>0:
   f=[]if _z(B)else[(B/(2*a))*_c('ln',d)];o=C-B*b/(2*a)
   if not _z(o):p=m**HALF;f.append((2*o/p)*_c('atan',(2*a*Sym(x)+b)/p))
   return _ma(f)if f else ZERO
 if d.tag=='pow' and d.exp.tag=='int' and d.exp.v>=2 and not _hv(e,x):
  i=_f(d.base,x)
  if i:return e/(i[0]*Int(1-d.exp.v)*(d.base**Int(d.exp.v-1)))
 return None
def _O(f,x):
 b,c=_cf(*_af(f));e,d=_p1(b,x),_p1(c,x)
 if e is None or not d:return None
 if poly1_deg(d)==0:return _p(b/c,x)
 pf=partfrac_expr(b/c,x);acc=[_B(t,x)for t in(pf.terms if pf.tag=='add' else(pf,))];return _ma(acc)if all(a is not None for a in acc)else None
def _u(f,x):
 b=_fnode(f,lambda n:n.tag=='pow' and n.exp.tag=='rat' and n.exp.q==2 and _hv(n.base,x)and _p1(n.base,x)is not None and poly1_deg(_p1(n.base,x))==2)
 if b is None:return None
 p=_p1(b.base,x);A,B,C=_mr(*p.get(2,(0,1))),_mr(*p.get(1,(0,1))),_mr(*p.get(0,(0,1)))
 if not _z(B):r=B/(2*A);h=Sym('_qs');t=_u(_S(_sb(f,x,h-r)),'_qs');return None if t is None else _sb(t,'_qs',Sym(x)+r)
 i,j=_en(A,{}),_en(C,{})
 if not i or not j:return None
 m,g=Sym(x),b.exp.p;v,e=_q(_S(f/b),x);k=0 if _o(e)else(1 if e==m else(e.exp.v if(e.tag=='pow' and e.base==m and e.exp.tag=='int')else None))
 if k is None:return None
 if(k&1)and k>=1:h=Sym('_qu');F=_ii(_ex((v/(2*A))*(((h-C)/A)**Int((k-1)//2))*(h**Rat(g,2))),'_qu',4);return None if F is None else _sb(F,'_qu',b.base)
 s=(-A if i<0 else A)**HALF;d=-C if j<0 else C;y=d**HALF;u,a,w=s*m,b.base**HALF,v/(s**Int(k+1))
 if i<0 and j>0:o=_c('asin',u/y);c={(0,-1):o,(0,1):HALF*(u*a+d*o),(0,-3):u/(d*a),(2,-1):HALF*(d*o-u*a),(-2,-1):-a/(d*u)};return w*c[(k,g)]if(k,g)in c else None
 if i>0:l=ONE if j>0 else NEG_ONE;q=_c('ln',_c('abs',u+a));c={(0,-1):q,(0,1):HALF*(u*a+l*d*q),(0,-3):l*u/(d*a),(2,-1):HALF*(u*a-l*d*q),(-2,-1):-l*a/(d*u)};return w*c[(k,g)]if(k,g)in c else None
 return None
def _I(f,x,c):
 cands,b=[],set()
 def _col(e):
  if not _hv(e,x)or e==Sym(x):return
  t=e.tag
  if t=='call':
   for a in e.args:
    if _hv(a,x)and a!=Sym(x):cands.append(a)
    _col(a)
   cands.append(e)
  elif t=='pow':
   for p in(e.base,e.exp):
    if _hv(p,x)and p!=Sym(x):cands.append(p)
    _col(p)
  elif t=='mul':
   for b in e.factors:_col(b)
  elif t=='add':
   cands.append(e)
   for b in e.terms:_col(b)
 _col(f);h=Sym('_u')
 for u in cands:
  if u in b or u==f:continue
  b.add(u);i=_df(u,x)
  if _z(i):continue
  g=_S(_rsub(_S(f/i),u,h))
  if _hv(g,x):
   d=_f(u,x)
   if d:g=_S(_sb(g,x,(h-d[1])/d[0]))
  if not _hv(g,x):
   j=_ii(g,'_u',c+1)
   if j is not None:return _S(_sb(j,'_u',u))
 return None
def _K(f,x,c):
 if c>=3:return None
 if f.tag=='mul':
  k,h,rest=None,None,[]
  for fac in f.factors:
   if k is None and fac.tag=='pow' and fac.base==E and _f(fac.exp,x):k=fac
   elif h is None and fac.tag=='call' and fac.name in('sin','cos')and len(fac.args)==1 and _f(fac.args[0],x):h=fac
   else:rest.append(fac)
  if k is not None and h is not None and all(not _hv(r,x)for r in rest):a,b,e=_f(k.exp,x)[0],_f(h.args[0],x)[0],h.args[0];n=(a*_c('sin',e)-b*_c('cos',e))if h.name=='sin' else(a*_c('cos',e)+b*_c('sin',e));return((_mm(rest)if rest else ONE)*k*n)/(a**2+b**2)
 else:
  if f.tag=='pow' and f.base.tag=='call' and f.base.name in('ln','asin','acos','atan')and f.exp.tag=='int' and 2<=f.exp.v<=4:v=Sym(x);d=_ii(v*_df(f,x),x,c+1);return None if d is None else _S(f*v-d)
  return None
 facs=list(f.factors)
 def _rk(fac):
  if not _hv(fac,x):return 99
  b=fac.base if fac.tag=='pow' else fac
  if b.tag=='call' and b.name in('ln','log','logb'):return 1
  if b.tag=='call' and b.name in('asin','acos','atan'):return 2
  if _p1(fac,x)is not None:return 3
  if b.tag=='call' and b.name in('sin','cos','sec','csc','tan','cot'):return 4
  return 5 if(fac.tag=='pow' and not _hv(fac.base,x))else 6
 pf=[fac for fac in facs if _p1(fac,x)is not None and _hv(fac,x)];of=[fac for fac in facs if fac not in pf]
 if pf and of and all(_rk(y)>=4 for y in of):
  p=_ex(_mm(pf));o=_p1(p,x)
  if o is not None and 1<=poly1_deg(o)<=5:
   l,m,g,q,s=p,_mm(of),ONE,[],True
   for _ in range(poly1_deg(o)+1):
    m=_x(m,x)
    if m is None:s=False;break
    q.append(g*l*m);l=_df(l,x);g=-g
    if _z(l):break
   if s and _z(l):return _S(_ex(_ma(q)))
 for i in sorted(range(len(facs)),key=lambda j:_rk(facs[j])):
  if _rk(facs[i])>3:break
  u,t=facs[i],_mm(facs[:i]+facs[i+1:]);v=_ii(t,x,c+1)
  if v is None:continue
  d=_ii(_S(v*_df(u,x)),x,c+1)
  if d is not None:return _S(u*v-d)
 return None
def indef_integrate(f,x,depth=0):
 if depth>5:return None
 f=_S(f)
 if _z(f):return ZERO
 if not _hv(f,x):return f*Sym(x)
 c,g=_q(f,x)
 if not _o(c):b=indef_integrate(g,x,depth);return None if b is None else _S(c*b)
 if f.tag=='add':
  ps=[indef_integrate(t,x,depth)for t in f.terms]
  if all(p is not None for p in ps):return _S(_ma(ps))
 for d in(_x,_p,_s,_O,_u):
  r=d(f,x)
  if r is not None:return _S(r)
 if depth<4:
  r=_I(f,x,depth)
  if r is not None:return r
 r=_K(f,x,depth)
 if r is not None:return r
 a=_ex(f);return indef_integrate(a,x,depth+1)if(a!=f and a.tag=='add')else None
_ii=indef_integrate
def _N(f,x,a,b,c='rad'):
 if a==b:return 0.0
 n=64;h=(b-a)/n;d,e=_en(f,{x:a},angle_mode=c),_en(f,{x:b},angle_mode=c)
 if d is None or e is None:
  s=0.0
  for k in range(n):
   v=_en(f,{x:a+(k+0.5)*h},angle_mode=c)
   if v is None:return None
   s+=v
  return s*h
 s=d+e
 for k in range(1,n):
  v=_en(f,{x:a+k*h},angle_mode=c)
  if v is None:return None
  s+=(4.0 if(k&1)else 2.0)*v
 return s*h/3.0
def _H(F,x,a,d,b='rad'):
 if _in(a):return limit_expr(F,x,a,None,b)
 try:
  v=_S(_sb(F,x,a),b)
  if v!=UNDEF and not _in(v)and not _hv(v,'undef')and not _hv(v,'oo'):return v
 except Exception:pass
 return limit_expr(F,x,a,d,b)
def _L(F,x,a,b,c='rad'):
 vb,va=_H(F,x,b,None if _in(b)else '-',c),_H(F,x,a,None if _in(a)else '+',c)
 if any(v is None or v==UNDEF or v.tag=='str' or _in(v)for v in(va,vb)):return Str('diverges')
 r=_S(vb-va,c);return Str('diverges')if(r==UNDEF or _in(r))else r
def def_integrate(f,x,a,b,angle_mode='rad'):
 a,b=_S(a,angle_mode),_S(b,angle_mode)
 if a==b:return ZERO
 _,j=_af(f);c=-math.inf if _in(a)==-1 else(math.inf if _in(a)==1 else _en(a,{},angle_mode=angle_mode));d=-math.inf if _in(b)==-1 else(math.inf if _in(b)==1 else _en(b,{},angle_mode=angle_mode));pin=[]
 if _hv(j,x)and c is not None and d is not None:
  m,n=(c,d)if c<d else(d,c)
  for p in _s1(j,x,False,angle_mode):
   k=_en(p,{},angle_mode=angle_mode)
   if k is not None and m+1e-9<k<n-1e-9:pin.append((k,p))
 F=_ii(f,x)
 if F is not None:
  if pin:
   pin.sort(key=lambda t:t[0]);e=[a]+[p for _,p in pin]+[b];g=ZERO
   for i in range(len(e)-1):
    h=_L(F,x,e[i],e[i+1],angle_mode)
    if h.tag=='str':return h
    g=g+h
   return _S(g,angle_mode)
  return _L(F,x,a,b,angle_mode)
 if c is not None and d is not None and not math.isinf(c)and not math.isinf(d):
  l=_N(f,x,c,d,angle_mode)
  if l is not None:return Flt(l)
 return _c('integrate',f,Sym(x),a,b)
def _i(f,x,a,b='rad'):
 try:
  v=_S(_sb(f,x,a),b)
  if v!=UNDEF and not _hv(v,'undef')and not _hv(v,'oo'):return v
 except Exception:pass
 return None
def _n(f,x):
 b,c=_af(f)
 for a,d in((b,True),(c,False)):
  if a.tag=='add' and len(a.terms)==2:
   t0,t1=a.terms
   if any((t.tag=='pow' and t.exp==HALF)or(t.tag=='mul' and any(sf.tag=='pow' and sf.exp==HALF for sf in t.factors))for t in(t0,t1)):e=t0-t1;g,h=_cf(*((_ex(b*e),c*e)if d else(b*e,_ex(c*e))));return g/h
 return None
def _y(f,x,e,d,g='rad'):a=1e-5 if d=='+' else-1e-5;b,c=_en(f,{x:e+a},angle_mode=g),_en(f,{x:e+a*0.1},angle_mode=g);return 0 if(b is None or c is None)else(1 if(b>0 and c>0)else(-1 if(b<0 and c<0)else 0))
def _j(f,x,sinf,am='rad',depth=0):
 if depth>5:return UNDEF
 if not _hv(f,x):return f
 if f==Sym(x):return OO if sinf>0 else NEG_OO
 rec=lambda e2:_j(e2,x,sinf,am,depth+1);c,g=_q(f,x)
 if not _o(c):L=rec(g);return L if(L==UNDEF or L.tag=='str')else c*L
 if f.tag=='call' and len(f.args)==1:
  a=rec(f.args[0])
  if f.name in('sin','cos','tan'):
   if _in(a):return Str('does not exist (oscillates)')
   if a!=UNDEF and a.tag!='str':return _ec(f.name,(a,),am)
  elif f.name=='ln':
   if _in(a)==1:return OO
   if _z(a):return NEG_OO
   if a!=UNDEF and a.tag!='str':return _ec('ln',(a,),am)
  elif f.name=='atan':
   if _in(a)==1:return PI/2
   if _in(a)==-1:return-PI/2
   if a!=UNDEF and a.tag!='str':return _ec('atan',(a,),am)
 if f.tag=='pow' and f.base==E:
  e=rec(f.exp)
  if _in(e)==1:return OO
  if _in(e)==-1:return ZERO
  if e!=UNDEF and e.tag!='str':return E**e
 d,b=_af(f);o,p=_p1(d,x),_p1(b,x)
 if o is not None and p:
  j,k=poly1_deg(o),poly1_deg(p)
  if j<k:return ZERO
  u=_mr(*o[j])/_mr(*p[k])
  if j==k:return u
  q=-1 if _ng(u)else 1
  if sinf<0 and((j-k)&1):q=-q
  return OO if q>0 else NEG_OO
 if f.tag=='pow' and _hv(f.base,x)and _hv(f.exp,x):
  if _o(rec(f.base))and _in(rec(f.exp)):
   r=rec(f.exp*_c('ln',f.base))
   if r!=UNDEF and r.tag!='str':return E**r
 if f.tag=='add':
  s=_n(f,x)
  if s is not None and s!=f:return rec(s)
  ls=[rec(t)for t in f.terms]
  if all(l!=UNDEF and l.tag!='str' for l in ls):
   h=_ma(ls)
   if h!=UNDEF:return h
 if not _o(b):
  m,n=rec(d),rec(b)
  if _in(m)and _in(n):
   i=_df(b,x)
   if not _z(i):return rec(_S(_df(d,x)/i,am))
  if m!=UNDEF and n!=UNDEF and m.tag!='str' and n.tag!='str' and _in(n)and not _in(m):return ZERO
 return _Q(_S(_sb(f,x,ONE/Sym('_t')),am),'_t',ZERO,'+' if sinf>0 else '-',am,depth+1)
def limit_one_sided(f,x,target,direction,angle_mode='rad',depth=0):
 if depth>5:return UNDEF
 if not _hv(f,x):return f
 w=_in(target)
 if w:return _j(f,x,w,angle_mode,depth)
 a=lambda e2:limit_one_sided(e2,x,target,direction,angle_mode,depth+1);t=_en(target,{},angle_mode=angle_mode);o=_fnode(f,lambda n:n.tag=='call' and n.name=='abs' and _hv(n,x))
 if o is not None and t is not None and direction in('+','-'):
  p=_y(o.args[0],x,t,direction,angle_mode)
  if p:return a(_S(_rsub(f,o,o.args[0]if p>0 else-o.args[0]),angle_mode))
 q=_i(f,x,target,angle_mode)
 if q is not None:return q
 c,g=_q(f,x)
 if not _o(c):L=a(g);return L if(L==UNDEF or L.tag=='str')else c*L
 if f.tag=='pow' and f.base==E:
  j=a(f.exp)
  if _in(j)==1:return OO
  if _in(j)==-1:return ZERO
  if j!=UNDEF and j.tag!='str':return E**j
 if f.tag=='call' and f.name=='ln' and len(f.args)==1 and _z(a(f.args[0])):return NEG_OO
 if f.tag=='add':
  l=_n(f,x)
  if l is not None and l!=f:
   r=a(l)
   if r!=UNDEF:return r
  y=combine_fraction(f)
  if y!=f:return a(y)
 if f.tag=='pow' and _hv(f.base,x)and _hv(f.exp,x):
  u,j=a(f.base),a(f.exp)
  if(_o(u)and _in(j))or(_z(u)and _z(j))or(_in(u)and _z(j)):
   v=a(f.exp*_c('ln',f.base))
   if v!=UNDEF and v.tag!='str':return E**v
 k,b=_cf(*_af(f));e=k/b
 if e!=f:
  q=_i(e,x,target,angle_mode)
  if q is not None:return q
 l=_n(e,x)
 if l is not None and l!=e:return _i(l,x,target,angle_mode)or a(l)
 m,d=_i(k,x,target,angle_mode),_i(b,x,target,angle_mode)
 if m is not None and d is not None and _z(m)and _z(d):
  h=_df(b,x)
  if not _z(h):return a(_S(_df(k,x)/h,angle_mode))
 if d is not None and _z(d)and m is not None and not _z(m):
  if t is not None and direction in('+','-'):
   p=_y(e,x,t,direction,angle_mode)
   if p:return OO if p>0 else NEG_OO
  return UNDEF
 if f.tag=='mul' and _o(b):
  for i,s in enumerate(f.factors):
   z=_i(s,x,target,angle_mode)
   if z is not None and _z(z):
    A=_df(ONE/s,x)
    if not _z(A):
     r=a(_S(_df(_mm(f.factors[:i]+f.factors[i+1:]),x)/A,angle_mode))
     if r!=UNDEF:return r
 if not _o(b)and(m is None or _in(m))and(d is None or _in(d)):
  h=_df(b,x)
  if not _z(h):return a(_S(_df(k,x)/h,angle_mode))
 return UNDEF
_Q=limit_one_sided
def limit_expr(f,x,target,direction=None,angle_mode='rad'):
 f,target=_S(f,angle_mode),_S(target,angle_mode)
 if _in(target):return _j(f,x,_in(target),angle_mode)
 if direction in('+','-'):return _Q(f,x,target,direction,angle_mode)
 if _fnode(f,lambda n:n.tag=='call' and n.name=='abs' and _hv(n,x))is None:
  a=_i(f,x,target,angle_mode)
  if a is not None:return a
 L,R=_Q(f,x,target,'-',angle_mode),_Q(f,x,target,'+',angle_mode)
 if L==R and L!=UNDEF:return L
 if L!=UNDEF or R!=UNDEF:return Str('does not exist: '+(to_str(L)if L!=UNDEF else 'undefined')+' from the left, '+(to_str(R)if R!=UNDEF else 'undefined')+' from the right')
 return UNDEF
def _M(f,n):
 r,q=ONE,ONE
 def _w(nd,sg):
  nonlocal r,q
  if nd.tag=='mul':
   for b in nd.factors:_w(b,sg)
   return
  if nd.tag=='pow':
   if not _hv(nd.base,n)and _hv(nd.exp,n):
    a=_f(nd.exp,n)
    if a:r,q=r*(nd.base**(Int(sg)*a[0])),q*(nd.base**(Int(sg)*a[1]));return
   if _no(nd.exp):_w(nd.base,-sg);return
  q=(q*nd)if sg>0 else(q/nd)
 _w(f,1);return(_S(q),_S(r))
def _J(f,n,e):
 h,i=_af(f)
 if _p1(h,n)is None or _p1(i,n)is None:return None
 p=partfrac_expr(f,n)
 if p.tag!='add':return None
 a=[]
 for t in p.terms:
  q,u=_af(t)
  if _hv(q,n):return None
  b=_f(u,n)
  if not b or not _em(b[0])or not _em(b[1]):return None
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
  o=_mr(*c)
  for m in range(M-v):
   s=Int(e+m)+o
   if _z(s):return Str('diverges')
   g=g+l/s
 return _S(g)
def _G(c,f,n,b,d):
 a=c
 for k in range(b,d):a=a-_sb(f,n,Int(k))
 for k in range(d,b):a=a+_sb(f,n,Int(k))
 return _S(a)
def sum_expr(f,n,lo,hi,angle_mode='rad'):
 f,lo,hi=_S(f,angle_mode),_S(lo,angle_mode),_S(hi,angle_mode)
 if lo.tag=='int' and hi.tag=='int':
  a,b=lo.v,hi.v
  if b<a:return ZERO
  if b-a<=250:return _S(_ma([_S(_sb(f,n,Int(k)),angle_mode)for k in range(a,b+1)]),angle_mode)
  if b-a<=50000:
   s=0.0
   for k in range(a,b+1):
    v=_en(f,{n:float(k)},angle_mode=angle_mode)
    if v is None:return UNDEF
    s+=v
   return Flt(s)
 if lo.tag=='int' and not _in(hi)and hi.tag=='sym':
  p=_p1(f,n)
  if p is not None and poly1_deg(p)<=3:N=hi;fs=(N,N*(N+1)/2,N*(N+1)*(2*N+1)/6,(N**2)*((N+1)**2)/4);s=_ma([_mr(*pq)*fs[d]for d,pq in p.items()]);return _S(_G(s,f,n,1,lo.v)if lo.v!=1 else s,angle_mode)
 if _in(hi)==1 and lo.tag=='int':
  a,g=lo.v,Sym(n);q,r=_M(f,n);c=_en(r,{})
  if not _hv(q,n):
   if c is not None and abs(c)>=1.0-1e-12:return Str('diverges')
   if c is not None or _fv(r):return _S((q*(r**Int(a)))/(1-r),angle_mode)
  m=_S(q*g)
  if not _hv(m,n):
   if c is not None:
    if c>=1.0-1e-12 or c<-1.0-1e-12:return Str('diverges')
    return _G(-m*_c('ln',TWO if abs(c+1.0)<1e-12 else 1-r),f,n,1,a)
   if _fv(r):return _G(-m*_c('ln',1-r),f,n,1,a)
  t=_S(q/g)
  if not _hv(t,n):
   if c is not None and abs(c)>=1.0-1e-12:return Str('diverges')
   if c is not None or _fv(r):return _G(t*r/((1-r)**2),f,n,1,a)
  u=_S(q*_c('fact',g))
  if not _hv(u,n):return _G(u*(E**r),f,n,0,a)
  if not _hv(r,n)and r in(ONE,NEG_ONE):
   o,h=_q(q,n);i=NEG_ONE if h==g else(-h.exp if(h.tag=='pow' and h.base==g and _em(h.exp))else None)
   if i is not None:
    w=num_val(i)
    if r==ONE:
     if w<=1.0:return Str('diverges')
     for k,x in((2,6),(4,90),(6,945)):
      if i==Int(k):return _G(o*(PI**k)/x,f,n,1,a)
    else:
     if w<=0.0:return Str('diverges')
     if i==ONE:return _G(-o*_c('ln',TWO),f,n,1,a)
     if i==TWO:return _G(-o*(PI**2)/12,f,n,1,a)
  if r==NEG_ONE:
   j=_S(q*(2*g+1))
   if not _hv(j,n):return _G(j*PI/4,f,n,0,a)
  l=_J(f,n,a)
  if l is not None:return l
  if not(_fv(f)-{n}):
   e=limit_expr(f,n,OO,None,angle_mode)
   if e.tag=='str' or _in(e)or(e!=UNDEF and not _z(e)):return Str('diverges')
 return _c('sum',f,Sym(n),lo,hi)
def taylor_expr(f,x,center=ZERO,order=5,angle_mode='rad'):
 n=max(0,min(15,order.v if order.tag=='int' else int(order)));c=Sym(x)if _z(center)else Sym(x)-center;d,a,g=[],_S(f,angle_mode),1
 for k in range(n+1):
  if k:a=_df(a,x,1);g*=k
  e=_i(a,x,center,angle_mode)or limit_expr(a,x,center,None,angle_mode)
  if e is None or e==UNDEF or e.tag=='str' or _in(e):return UNDEF
  b=_S(e/Int(g),angle_mode)
  if not _z(b):d.append(b if k==0 else((c if _o(b)else b*c)if k==1 else(_P(c,Int(k))if _o(b)else b*_P(c,Int(k)))))
 d.append(_c('O',_P(c,Int(n+1))));return d[0]if len(d)==1 else Add(tuple(d))
def riemann_expr(f,x,a,b,n,method='left',angle_mode='rad'):
 ni=n.v if n.tag=='int' else int(_en(n,{})or 0)
 if not(0<ni<=10000):return UNDEF
 m=(method.name if method.tag=='sym' else(method.text if method.tag=='str' else str(method))).lower();d=m in('trap','trapezoid');c=m in('simp','simpson')and(ni&1)==0
 if ni<=50 and _em(a)and _em(b):
  dx=(b-a)/Int(ni)
  if d:return _S(dx*(HALF*(_sb(f,x,a)+_sb(f,x,b))+_ma([_sb(f,x,a+Int(k)*dx)for k in range(1,ni)])),angle_mode)
  if c:return _S((dx/3)*(_sb(f,x,a)+_sb(f,x,b)+_ma([Int(4 if(k&1)else 2)*_sb(f,x,a+Int(k)*dx)for k in range(1,ni)])),angle_mode)
  off=ZERO if m=='left' else(ONE if m=='right' else HALF);return _S(dx*_ma([_sb(f,x,a+(Int(k)+off)*dx)for k in range(ni)]),angle_mode)
 g,i=_en(a,{},angle_mode=angle_mode),_en(b,{},angle_mode=angle_mode)
 if g is None or i is None:return UNDEF
 h=(i-g)/ni;e=lambda xp:_en(f,{x:xp},angle_mode=angle_mode)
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

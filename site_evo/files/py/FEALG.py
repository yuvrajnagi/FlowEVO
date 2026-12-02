import math;from fecore import(Int,Rat,Flt,Sym,Pow,Call,Rel,Mat,Lst,Str,ZERO,ONE,NEG_ONE,TWO,HALF,PI,E,I,OO,NEG_OO,UNDEF,igcd,ilcm,isqrt_floor,iroot_exact,is_num,is_exact_num,is_zero,is_one,is_neg_one,is_neg_num,is_inf,num_as_rat,num_val,mk_rat,mk_mul,mk_add,has_sym,free_vars,expr_size,subst,eval_call_basic,eval_complex,eval_num_ast as eval_num,_split_coeff,_skey);from fesimp import(expr_to_poly_1var,poly1_mul,poly1_deg,poly1_divmod,poly1_gcd,poly1_to_expr,expr_to_mpoly,mpoly_to_expr,_r_add,_r_sub,_r_mul,_r_div,_monom_mul,expand_expr,_ex,_af,_cf,combine_fraction,_fnode,_rsub,simplify_expr,_S,solve_linear_rat)
def _c(n,*a):return Call(n,a)
_P=Pow;_q=eval_call_basic;_a=has_sym;_C=free_vars;_E=subst;_s=expr_to_poly_1var;_z=is_zero;_o=is_one;_y=is_inf;_I=is_num;_A=is_exact_num;_G=is_neg_num;_H=is_neg_one;_w=mk_rat;_x=mk_add;_D=mk_mul;_d=eval_num
def _i(e,a='x'):
 b=_C(e)
 if not b or a in b:return a
 for c in('x','t','y','n','u','theta'):
  if c in b:return c
 return sorted(b)[0]
def mat_det(M):
 rs,n=M.rows,len(M.rows)
 if not n or any(len(r)!=n for r in rs):return UNDEF
 if n==1:return rs[0][0]
 if n==2:return _S(rs[0][0]*rs[1][1]-rs[0][1]*rs[1][0])
 return _S(_x([Int(-1 if(j&1)else 1)*rs[0][j]*mat_det(Mat(tuple(r[:j]+r[j+1:]for r in rs[1:])))for j in range(n)]))
def mat_inv(M):
 rs,n=M.rows,len(M.rows)
 if not n or any(len(r)!=n for r in rs):return UNDEF
 aug=[list(rs[i])+[ONE if i==j else ZERO for j in range(n)]for i in range(n)]
 for col in range(n):
  a=next((r for r in range(col,n)if not _z(aug[r][col])),-1)
  if a<0:return Str('singular matrix')
  aug[col],aug[a]=aug[a],aug[col];c=aug[col][col]
  for j in range(2*n):aug[col][j]=_S(aug[col][j]/c)
  for r in range(n):
   if r!=col and not _z(aug[r][col]):
    b=aug[r][col]
    for j in range(2*n):aug[r][j]=_S(aug[r][j]-b*aug[col][j])
 return Mat(tuple(tuple(aug[i][n:])for i in range(n)))
def mat_mul(fs):
 acc=fs[0]
 for f in fs[1:]:
  if acc.tag=='mat' and f.tag=='mat':
   r1,c1,a,c2=len(acc.rows),len(acc.rows[0]),len(f.rows),len(f.rows[0])
   if c1!=a:return UNDEF
   acc=Mat(tuple(tuple(_S(_x([acc.rows[i][k]*f.rows[k][j]for k in range(c1)]))for j in range(c2))for i in range(r1)))
  elif acc.tag=='mat':acc=Mat(tuple(tuple(_S(c*f)for c in r)for r in acc.rows))
  elif f.tag=='mat':acc=Mat(tuple(tuple(_S(acc*c)for c in r)for r in f.rows))
  else:acc=acc*f
 return acc
def mat_pow(M,n):
 sz=len(M.rows)
 if not sz or any(len(r)!=sz for r in M.rows):return UNDEF
 c=Mat(tuple(tuple(ONE if i==j else ZERO for j in range(sz))for i in range(sz)))
 if n==0:return c
 if n<0:d=mat_inv(M);return d if d.tag!='mat' else mat_pow(d,-n)
 b,a,k=c,M,n
 while k:
  if k&1:b=mat_mul([b,a])
  k>>=1
  if k:a=mat_mul([a,a])
 return b
def factor_poly_list(e):import fefac;return fefac.factor_poly_list(e)
def factor_expr(e):import fefac;return fefac.factor_expr(e)
def poly_quo_rem(pe,qe,var_name=None):import fefac;return fefac.poly_quo_rem(pe,qe,var_name)
def complete_square(e,var_name=None):import fefac;return fefac.complete_square(e,var_name)
def partfrac_expr(e,var_name=None):import fefac;return fefac.partfrac_expr(e,var_name)
def _b(b):
 a=[]
 for x in b:
  if x not in a:a.append(x)
 return a
def _m(a,v,b,c='rad'):
 try:
  s=_S(_E(a,v,b),c)
  if _z(s):return True
  d=eval_complex(s,None,c);return d is not None and abs(d)<1e-6
 except Exception:return False
def _f(e,v):
 a,b,x=ZERO,ZERO,Sym(v);d=_ex(e)
 for t in(d.terms if d.tag=='add' else(d,)):
  if not _a(t,v):b=b+t
  elif t==x:a=a+1
  elif t.tag=='mul' and x in t.factors:
   c=_D([f for f in t.factors if f!=x])
   if _a(c,v):return None
   a=a+c
  else:return None
 return None if _z(a)else _S(-b/a)
def _j(e,v,k=False):
 a,b,c,x=ZERO,ZERO,ZERO,Sym(v);x2,g=_P(x,TWO),_ex(e)
 for t in(g.terms if g.tag=='add' else(g,)):
  if not _a(t,v):c=c+t
  elif t==x:b=b+1
  elif t==x2:a=a+1
  elif t.tag=='mul' and(x2 in t.factors or x in t.factors):
   is2=x2 in t.factors;r=_D([f for f in t.factors if f!=(x2 if is2 else x)])
   if _a(r,v):return None
   if is2:a=a+r
   else:b=b+r
  else:return None
 if _z(a):return None
 h=_S(b**2-4*a*c);j=_d(h,{})
 if j is not None and j<-1e-12:
  if not k:return[]
  d=I*((-h)**HALF)
 else:d=h**HALF
 i=2*a;return[_S(-b/i)]if _z(d)else _b([_S((-b+d)/i),_S((-b-d)/i)])
def _p(e):
 if e.tag!='add':return e
 for d in('ln','log','logb'):
  f,i,g=[],[],None
  for t in e.terms:
   c,b=_split_coeff(t)
   if b is not None and b.tag=='call' and b.name==d and _A(c):
    if d=='logb':
     if g is None:g=b.args[1]
     (f.append((c,b.args[0]))if b.args[1]==g else i.append(t))
    else:f.append((c,b.args[0]))
   else:i.append(t)
  if len(f)>=2:
   h=ONE
   for c,a in f:h=h*(a**c)
   return _x([(_c('logb',h,g)if d=='logb' else _c(d,h))]+i)
 return e
def _n(f,h,d,v,am='rad'):
 g=_d(d,{},angle_mode=am)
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
  o=_q('a'+f,(d,),am);c=[o,_S((e-o)if f=='sin' else((l-o)if f=='cos' else(o+e)),am)]
 b,n=[],(360.0 if am=='deg' else 2.0*math.pi);i=_s(h,v)
 if i is not None and poly1_deg(i)<=1:j=i.get(1);p=(j[0]/j[1])if j else 0.0
 else:import fecalc as _fcl;m=_fcl.diff_expr(h,v);p=_d(m,{})if not _a(m,v)else None
 q,u=(e if f=='tan' else l),(int(abs(p))+1 if(p is not None and 1<=abs(p)<=8)else 1)
 for a in c:
  for k in range(-u,u+2):
   r=_f(h-_S(a+Int(k)*q,am),v)
   if r is None:continue
   t=_d(r,{},angle_mode=am)
   if t is not None and-1e-7<=t<n-1e-7:b.append(ZERO if abs(t)<1e-9 else r)
 b=_b(b);b.sort(key=lambda s:_d(s,{},angle_mode=am)or 0.0);return b
def solve_1var(eq,v,allow_complex=False,angle_mode='rad',depth=0):
 if depth>6:return[]
 f=(eq.lhs-eq.rhs)if(eq.tag=='rel' and eq.op=='=')else eq;of=f;f=_p(f);num,i=_cf(*_af(f));rec=lambda e2,vv=v,ac=allow_complex:solve_1var(e2,vv,ac,angle_mode,depth+1);poles=rec(i,v,False)if _a(i,v)else[]
 def _flt(sols):
  a=[]
  for s in sols:
   sv=eval_complex(s,None,angle_mode)
   if any(s==p or(sv is not None and eval_complex(p,None,angle_mode)is not None and abs(sv-eval_complex(p,None,angle_mode))<1e-8)for p in poles):continue
   a.append(s)
  return _b(a)
 if num.tag=='mul':
  sols=[]
  for j in num.factors:
   if _a(j,v):sols.extend(rec(j))
  return _flt(sols)
 if num.tag=='pow' and _A(num.exp)and not _G(num.exp)and _a(num.base,v):return _flt(rec(num.base))
 k=_f(num,v)
 if k is not None:return _flt([k])
 x=_j(num,v,allow_complex)
 if x is not None:return _flt(x)
 e=_s(num,v)
 if e is not None and poly1_deg(e)>=2:
  b=poly1_deg(e)
  if len(e)==2 and 0 in e:
   g=-_w(*e[0])/_w(*e[b]);t=_d(g,{})
   if b&1:return _flt([g**Rat(1,b)])
   if t is not None and t>0:r=g**Rat(1,b);return _flt([r,-r])
   return _flt([ZERO])if t==0 else[]
  w=factor_poly_list(num)
  if w is not None:
   sols=[ZERO]if _a(w[0],v)else[]
   for m,_ in w[1]:
    y=poly1_deg(_s(m,v)or{})
    if y==1:
     r=_f(m,v)
     if r is not None:sols.append(r)
    elif y==2:sols.extend(_j(m,v,allow_complex)or[])
    else:sols.extend(_g(m,v,angle_mode))
   return _flt(sols)
 ac=_fnode(num,lambda n:n.tag=='call' and n.name=='abs' and _a(n,v))
 if ac is not None:u=ac.args[0];return _flt([c for c in _b(rec(_rsub(num,ac,u),v,False)+rec(_rsub(num,ac,-u),v,False))if _m(of,v,c,angle_mode)])
 sq=_fnode(num,lambda n:n.tag=='pow' and n.exp==HALF and _a(n.base,v))
 if sq is not None:
  tv=_f(_rsub(num,sq,Sym('_r')),'_r')
  if tv is not None:return _flt([c for c in rec(sq.base-tv**2,v,False)if _m(of,v,c,angle_mode)])
 h=_fnode(num,lambda n:n.tag=='call' and n.name in('ln','log','logb')and _a(n,v))
 if h is not None:
  a=_rsub(num,h,Sym('_l'))
  if not _a(a,v):
   A=E if h.name=='ln' else(Int(10)if h.name=='log' else h.args[1]);cs=[]
   for B in rec(a,'_l',False):cs.extend(rec(h.args[0]-A**B,v,False))
   return _flt([c for c in cs if _m(of,v,c,angle_mode)])
 d=_fnode(num,lambda n:n.tag=='pow' and not _a(n.base,v)and _a(n.exp,v))
 if d is not None:
  l=Sym('_e');a=_rsub(_rsub(num,d,l),d.base**(2*d.exp),l**2)
  if not _a(a,v):
   cs=[]
   for o in rec(a,'_e',False):
    z=_d(o,{})
    if z is not None and z<=0:continue
    C=_q('ln',(o,))if d.base==E else(_q('log',(o,))if d.base==Int(10)else _q('logb',(o,d.base)));cs.extend(rec(d.exp-C,v,False))
   return _flt(cs)
 q=_fnode(num,lambda n:n.tag=='call' and n.name in('sin','cos','tan','csc','sec','cot')and _a(n,v))
 if q is not None:
  a=_rsub(num,q,Sym('_t'))
  if not _a(a,v):
   cs=[]
   for tv in rec(a,'_t',False):cs.extend(_n(q.name,q.args[0],tv,v,angle_mode))
   return _flt(cs)
 return _flt(_g(num,v,angle_mode))if not(_C(num)-{v})else[]
_B=solve_1var
def _g(e,v,b='rad'):
 l,m,d=[],-20.0,_d(e,{v:-20.0},angle_mode=b)
 for k in range(1,161):
  f=-20.0+k*0.25;g=_d(e,{v:f},angle_mode=b)
  if d is not None and g is not None:
   if abs(g)<1e-11:l.append(f)
   elif d*g<0:
    h,i,n=m,f,d
    for _ in range(45):
     a=0.5*(h+i);j=_d(e,{v:a},angle_mode=b)
     if j is None:break
     if abs(j)<1e-12:h=i=a;break
     if n*j<=0:i=a
     else:h,n=a,j
    r=0.5*(h+i);o=_d(e,{v:r},angle_mode=b)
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
 return Lst(tuple(Rel('=',Sym(vns[i]),_w(*sol[i]))for i in range(n)))
def solve_ineq(rel,var_name=None,angle_mode='rad'):
 v=var_name or _i(rel);g,f=rel.op,rel.lhs-rel.rhs;o,h=_cf(*_af(f));b=[]
 for z in _B(o,v,False,angle_mode):
  zv=_d(z,{},angle_mode=angle_mode)
  if zv is not None:b.append((zv,z,False))
 if _a(h,v):
  for p in _B(h,v,False,angle_mode):
   r=_d(p,{},angle_mode=angle_mode)
   if r is not None:b.append((r,p,True))
 b.sort(key=lambda x:x[0]);a=[]
 for q,s,n in b:
  if a and abs(q-a[-1][0])<1e-8:
   if n:a[-1]=(q,s,True)
  else:a.append((q,s,n))
 c,d,j=g in('<=','>='),[(-math.inf,NEG_OO,True)]+a+[(math.inf,OO,True)],[]
 for i in range(len(d)-1):
  k,t,u=d[i];l,w,y=d[i+1];A=0.0 if(k==-math.inf and l==math.inf)else(l-1.0 if k==-math.inf else(k+1.0 if l==math.inf else 0.5*(k+l)));m=_d(f,{v:A},angle_mode=angle_mode)
  if m is not None and((g=='<' and m<-1e-11)or(g=='<=' and m<=1e-11)or(g=='>' and m>1e-11)or(g=='>=' and m>=-1e-11)):j.append([t,w,1 if(c and not u and k!=-math.inf)else 0,1 if(c and not y and l!=math.inf)else 0])
 mg=[]
 for iv in j:
  if mg and mg[-1][1]==iv[0]and mg[-1][3]==1 and iv[2]==1:mg[-1][1],mg[-1][3]=iv[1],iv[3]
  else:mg.append(iv)
 if c:
  for zv,ze,n in a:
   if not n and not any((iv[0]==ze and iv[2]==1)or(iv[1]==ze and iv[3]==1)or((-math.inf if _y(iv[0])==-1 else(_d(iv[0],{})or 0.0))<zv<(math.inf if _y(iv[1])==1 else(_d(iv[1],{})or 0.0)))for iv in mg):mg.append([ze,ze,1,1])
 if not mg:return Str('no solution')
 e=[_c('interval',iv[0],iv[1],Int(iv[2]),Int(iv[3]))for iv in mg];return e[0]if len(e)==1 else _c('union',*e)

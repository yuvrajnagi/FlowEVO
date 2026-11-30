import math;import sys;import fecore as fc;from fecore import(Expr,Int,Flt,Sym,Call,Rel,Vec,Mat,Lst,Str,ZERO,ONE,HALF,I,UNDEF,igcd,ilcm,is_exact_num,is_zero,is_one,is_inf,num_as_rat,mk_add,mk_mul,has_sym,free_vars,subst,eval_call_basic);from feparse import(eval_complex,eval_num_ast as eval_num,parse_expr,parse_expr_info,to_str,approx_str,to_2d,exact_sci_parts,expr_to_poly_1var,poly1_deg,poly1_divmod,poly1_gcd,poly1_to_expr)
def _c(n,*a):return Call(n,a)
_ec=eval_call_basic;_hv=has_sym;_fv=free_vars;_sb=subst;_p1=expr_to_poly_1var;_z=is_zero;_o=is_one;_in=is_inf;_em=is_exact_num;_ma=mk_add;_mm=mk_mul;_en=eval_num
def _alg():import fealg;return fealg
def _calc():import fecalc;return fecalc
def _S(e,am='rad',keep_rat=True):
 if e.tag in('int','rat','flt','sym','str'):return e
 return _alg().simplify_expr(e,am,keep_rat)
def _ex(e):return _alg().expand_expr(e)
def _af(e):return _alg()._af(e)
def _s1(eq,v,ac=False,am='rad'):return _alg().solve_1var(eq,v,ac,am)
def _df(e,v,order=1):return _calc().diff_expr(e,v,order)
def _ii(e,v):return _calc().indef_integrate(e,v)
def expand_expr(e):return _alg().expand_expr(e)
def combine_fraction(e):return _alg().combine_fraction(e)
def simplify_expr(e,angle_mode='rad',keep_rat=True):return _alg().simplify_expr(e,angle_mode,keep_rat)
def factor_expr(e):return _alg().factor_expr(e)
def partfrac_expr(e,v=None):return _alg().partfrac_expr(e,v)
def poly_quo_rem(a,b,v=None):return _alg().poly_quo_rem(a,b,v)
def complete_square(e,v=None):return _alg().complete_square(e,v)
def solve_1var(eq,v,allow_complex=False,angle_mode='rad',depth=0):return _alg().solve_1var(eq,v,allow_complex,angle_mode,depth)
def solve_system(eqs,var_list,angle_mode='rad'):return _alg().solve_system(eqs,var_list,angle_mode)
def solve_ineq(rel,v,angle_mode='rad'):return _alg().solve_ineq(rel,v,angle_mode)
def diff_expr(e,var_name,order=1):return _calc().diff_expr(e,var_name,order)
def indef_integrate(e,v,depth=0):return _calc().indef_integrate(e,v,depth)
integrate_indef=indef_integrate
def def_integrate(e,v,lo,hi,angle_mode='rad'):return _calc().def_integrate(e,v,lo,hi,angle_mode)
def limit_expr(e,v,target,direc=None,angle_mode='rad'):return _calc().limit_expr(e,v,target,direc,angle_mode)
def sum_expr(e,v,lo,hi,angle_mode='rad'):return _calc().sum_expr(e,v,lo,hi,angle_mode)
def taylor_expr(e,v,center=ZERO,order=5,angle_mode='rad'):return _calc().taylor_expr(e,v,center,order,angle_mode)
def riemann_expr(e,v,lo,hi,n,method=Str('left'),angle_mode='rad'):return _calc().riemann_expr(e,v,lo,hi,n,method,angle_mode)
_i={};_j={'dsolve':'fepkde','desolve':'fepkde','conv':'fepksr','ioc':'fepksr','taylor_sigma':'fepksr','seq':'fepksr','analyze':'fepkst','dot':'fepkvc','cross':'fepkvc','norm':'fepkvc','proj':'fepkvc','angle':'fepkvc','grad':'fepkvc','line2p':'fepkvc','lines':'fepkvc','plane':'fepkvc','tanline':'fepkvc','arclen':'fepkvc','curvature':'fepkvc','dblint':'fepkvc'};_n=set()
def register_pack_cmd(name,fn,pack=None):
 a=name.lower();_i[a]=(fn,pack or _j.get(a));fc.register_func_name(a)
 if name!=a:fc.register_func_name(name)
def _p(a):
 if not a:return
 if a in sys.modules:
  if sys.modules[a]is not None:return
  return
 if a in _n:return
 _n.add(a)
 try:__import__(a)
 except Exception:pass
def _s(a):return True if(a is None or a not in sys.modules)else(sys.modules[a]is not None)
def _pick_var(e,default='x'):
 a=_fv(e)
 if not a or default in a:return default
 for c in('x','t','y','n','u','theta'):
  if c in a:return c
 return sorted(a)[0]
def _I(M):
 rs,n=M.rows,len(M.rows)
 if not n or any(len(r)!=n for r in rs):return UNDEF
 if n==1:return rs[0][0]
 if n==2:return _S(rs[0][0]*rs[1][1]-rs[0][1]*rs[1][0])
 return _S(_ma([Int(-1 if(j&1)else 1)*rs[0][j]*_I(Mat(tuple(r[:j]+r[j+1:]for r in rs[1:])))for j in range(n)]))
def _G(M):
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
def _mmul(fs):
 acc=fs[0]
 for f in fs[1:]:
  if acc.tag=='mat' and f.tag=='mat':
   r1,c1,a,c2=len(acc.rows),len(acc.rows[0]),len(f.rows),len(f.rows[0])
   if c1!=a:return UNDEF
   acc=Mat(tuple(tuple(_S(_ma([acc.rows[i][k]*f.rows[k][j]for k in range(c1)]))for j in range(c2))for i in range(r1)))
  elif acc.tag=='mat':acc=Mat(tuple(tuple(_S(c*f)for c in r)for r in acc.rows))
  elif f.tag=='mat':acc=Mat(tuple(tuple(_S(acc*c)for c in r)for r in f.rows))
  else:acc=acc*f
 return acc
def _H(M,n):
 sz=len(M.rows)
 if not sz or any(len(r)!=sz for r in M.rows):return UNDEF
 c=Mat(tuple(tuple(ONE if i==j else ZERO for j in range(sz))for i in range(sz)))
 if n==0:return c
 if n<0:d=_G(M);return d if d.tag!='mat' else _H(d,-n)
 b,a,k=c,M,n
 while k:
  if k&1:b=_mmul([b,a])
  k>>=1
  if k:a=_mmul([a,a])
 return b
def _J(a,c,e,ivar,ig,am='rad'):
 forms,seen=[],{c}
 def _add(lbl,ev):
  if ev is None or ev==UNDEF or ev.tag=='str':return
  s=to_str(ev)
  if s not in seen:seen.add(s);forms.append((lbl,s,to_2d(ev)))
 if a.tag in('str','rel','lst','vec','set','mat')or a==UNDEF or _in(a):return forms
 if e and ivar and ig is not None:
  d=_S(_df(a,ivar,1),am)
  if d!=UNDEF:
   b=(d==ig)or _z(_S(d-ig,am))
   if not b:b=sum(1 for tx in(0.37,0.83,1.41)for v1,v2 in((_en(d,{ivar:tx},angle_mode=am),_en(ig,{ivar:tx},angle_mode=am)),)if v1 is not None and v2 is not None and abs(v1-v2)<=1e-5*max(1.0,abs(v2)))>=2
   l=ig if b else d;forms.append(('d/dx: matches the integrand' if b else 'd/dx of the answer',to_str(l),to_2d(l)))
 g=_fv(a)
 if g or a.tag not in('int','rat','flt','sym'):
  try:_add('simplified',_S(a,am))
  except(Exception,MemoryError):pass
 if a.tag=='add':
  try:_add('one fraction',combine_fraction(a))
  except(Exception,MemoryError):pass
 if g:
  try:
   m=factor_expr(a)
   if m.tag in('mul','pow'):_add('factored',m)
  except(Exception,MemoryError):pass
  try:
   o=_ex(a)
   if o.tag=='add':_add('expanded',o)
  except(Exception,MemoryError):pass
  if len(g)==1:
   v1=next(iter(g))
   try:_add('completed square',complete_square(a,v1))
   except(Exception,MemoryError):pass
   try:
    n,d=_af(a)
    if not _o(d):
     j,i=_p1(n,v1),_p1(d,v1)
     if j is not None and i and poly1_deg(i)>=1 and poly1_deg(j)>=poly1_deg(i):t,u=poly1_divmod(j,i);p,q=poly1_to_expr(t,v1),poly1_to_expr(u,v1);_add('long division',p if _z(q)else p+q/d)
   except(Exception,MemoryError):pass
 if a.tag=='rat' and abs(a.p)>a.q:
  h,(w,r)=(-1 if a.p<0 else 1),divmod(abs(a.p),a.q);k=('-' if h<0 else '')+str(w)+' '+str(r)+'/'+str(a.q)
  if k not in seen:seen.add(k);forms.append(('mixed number',k,('row',[('num',str(h*w)),('frac',('num',str(r)),('num',str(a.q)))])))
 f=approx_str(a,6,am)
 if f is not None and f not in seen:seen.add(f);forms.append(('decimal',f,('num',f)))
 return forms
def _f(e,c,b=None):
 if not c:return e
 f=set(b)if b else set()
 for k,a in c.items():
  if k in f or not _hv(e,k):continue
  if isinstance(a,Expr):d=a
  elif isinstance(a,int):d=Int(a)
  elif isinstance(a,float):d=Flt(a)
  elif isinstance(a,str):
   try:d=parse_expr(a)
   except Exception:continue
  else:continue
  e=_sb(e,k,d)
 return e
def _K(e,f):
 if not f or not _em(e):return None
 b=exact_sci_parts(*num_as_rat(e))
 if b is None or abs(b[1])<15:return None
 m,a=b;c=str(a)if a>=0 else '('+str(a)+')'
 if m=='1':return('10^'+c,('pow',('num','10'),('num',str(a))))
 if m=='-1':return('-10^'+c,('row',[('op','\u2212'),('pow',('num','10'),('num',str(a)))]))
 d=('row',[('op','\u2212'),('num',m[1:])])if m.startswith('-')else('num',m);return(m+'*10^'+c,('row',[d,('op','\u00d7'),('pow',('num','10'),('num',str(a)))]))
def _B(sols,v):
 if not sols:return Str('no solution')
 a=[Rel('=',Sym(v),s)for s in sols];return a[0]if len(a)==1 else Lst(tuple(a))
def _x(c,a,b,d):
 try:r=c(a,b,d)
 except TypeError:r=c(a)
 if isinstance(r,Expr):return r
 if isinstance(r,dict):
  if isinstance(r.get('expr'),Expr):return r['expr']
  if 'exact' in r:return Str(str(r['exact']))
 return Str(str(r))
def _y(a,i,b):return a[i].name if(len(a)>i and a[i].tag=='sym')else b
def _q(e,env,simp,am,o):
 ev=lambda x,s=True:_q(x,env,s,am,{})
 if e.tag=='call' and e.name=='assign' and len(e.args)==2 and e.args[0].tag=='sym':
  z=_q(e.args[1],env,simp,am,o)
  if env is not None:env[e.args[0].name]=z
  return z
 if e.tag=='rel':
  if _hv(e,"y'")or _hv(e,"y''"):_p('fepkde')
  if(_hv(e,"y'")or _hv(e,"y''"))and 'desolve' in _i and _s(_i['desolve'][1]):return _x(_i['desolve'][0],(e,),env,am)
  p=_fv(e);A=set(p)if(env and len(p)==1 and not(p-set(env.keys())))else set();h=_f(e,env,A);v=_pick_var(h)
  if h.op=='=':return _B(_s1(h,v,False,am)or _s1(h,v,True,am),v)
  return solve_ineq(h,v,am)if h.op in('<','<=','>','>=')else h
 if e.tag=='call':
  d,a=e.name,e.args;q=d.lower()
  if q not in _i and q in _j:_p(_j[q])
  if q in _i:
   K,E=_i[q]
   if _s(E):return _x(K,a,env,am)
   if q not in('dot','cross','norm'):return Str('pack not installed: '+str(E))
  if d=='factor' and a:return factor_expr(ev(a[0],False))
  if d=='expand' and a:return _ex(ev(a[0],False))
  if d in('simplify','normal','ratnormal')and a:return _S(ev(a[0],False),am,False)
  if d=='combine' and a:return combine_fraction(ev(a[0],False))
  if d=='partfrac' and a:v=_y(a,1,None);return partfrac_expr(_f(a[0],env,{v}if v else _fv(a[0])-{'Ans'}),v)
  if d in('quo','rem')and len(a)>=2:v=_y(a,2,None);A={v}if v else(_fv(a[0])|_fv(a[1]))-{'Ans'};G=poly_quo_rem(_f(a[0],env,A),_f(a[1],env,A),v);return UNDEF if G is None else G[0 if d=='quo' else 1]
  if d in('complete_square','csquare')and a:v=_y(a,1,None);a0=_f(a[0],env,{v}if v else _fv(a[0])-{'Ans'});return complete_square(a0,v)or a0
  if d in('solve','csolve','fsolve','linsolve')and a:
   if a[0].tag=='lst':L=list(a[1].items)if(len(a)>=2 and a[1].tag=='lst')else[Sym(v)for v in sorted(set().union(*[_fv(x)for x in a[0].items]))];return solve_system(a[0].items,L,am)or Str('no solution')
   v=_y(a,1,_pick_var(a[0]));h=_f(a[0],env,{v})
   if h.tag=='rel' and h.op in('<','<=','>','>='):return solve_ineq(h,v,am)
   k=_s1(h,v,d=='csolve',am)
   if not k and d=='solve':k=_s1(h,v,True,am)
   return _B(k,v)
  if d=='diff' and a:v=_y(a,1,_pick_var(a[0]));return _df(_f(a[0],env,{v,'y'}),v,a[2].v if(len(a)>=3 and a[2].tag=='int')else 1)
  if d=='integrate' and a:
   v=_y(a,1,_pick_var(a[0]));l=_f(a[0],env,{v})
   if len(a)>=4:return def_integrate(l,v,ev(a[2]),ev(a[3]),am)
   F=_ii(l,v)
   if F is None:return _c('integrate',l,Sym(v))
   o['is_antideriv'],o['ivar'],o['integrand']=True,v,_S(l,am);return F
  if d=='limit' and len(a)>=3:v=_y(a,1,_pick_var(a[0]));return limit_expr(_f(a[0],env,{v}),v,ev(a[2]),a[3].text if(len(a)>=4 and a[3].tag=='str')else None,am)
  if d=='sum' and len(a)==4:v=_y(a,1,'n');return sum_expr(_f(a[0],env,{v}),v,ev(a[2]),ev(a[3]),am)
  if d in('taylor','maclaurin')and a:
   l=a[0]
   if len(a)==1:v,B,C=_pick_var(l),ZERO,5
   elif len(a)==2:v,B,C=(a[1].name,ZERO,5)if a[1].tag=='sym' else(_pick_var(l),ZERO,a[1])
   elif len(a)==3:v,B,C=_y(a,1,_pick_var(l)),ZERO,a[2]
   else:v,B,C=_y(a,1,_pick_var(l)),ev(a[2]),ev(a[3])
   return taylor_expr(_f(l,env,{v}),v,B,C,am)
  if d=='riemann' and len(a)>=5:v=_y(a,1,'x');return riemann_expr(_f(a[0],env,{v}),v,ev(a[2]),ev(a[3]),ev(a[4]),a[5]if len(a)>=6 else Str('left'),am)
  if d in('approx','evalf')and a:
   a0=ev(a[0]);v=eval_complex(a0,None,am)
   if v is None:return a0
   return(Flt(v.real)if abs(v.imag)<1e-12 else Flt(v.real)+Flt(v.imag)*I)if isinstance(v,complex)else Flt(v)
  if d in('gcd','lcm','nCr','comb','nPr','perm')and len(a)==2:
   a0,a1=ev(a[0]),ev(a[1])
   if a0.tag=='int' and a1.tag=='int':
    if d=='gcd':return Int(igcd(a0.v,a1.v))
    if d=='lcm':return Int(ilcm(a0.v,a1.v))
    if 0<=a1.v<=a0.v:
     r=1
     if d in('nCr','comb'):
      for i in range(min(a1.v,a0.v-a1.v)):r=r*(a0.v-i)//(i+1)
     else:
      for i in range(a1.v):r*=(a0.v-i)
     return Int(r)
   if d=='gcd':
    v=_pick_var(a0+a1);H,J=_p1(a0,v),_p1(a1,v)
    if H is not None and J is not None:return poly1_to_expr(poly1_gcd(H,J),v)
  if d in('det','inv','transpose')and len(a)==1:
   a0=ev(a[0])
   if a0.tag=='mat':
    if d=='det':return _I(a0)
    if d=='inv':return _G(a0)
    return Mat(tuple(tuple(a0.rows[r][c]for r in range(len(a0.rows)))for c in range(len(a0.rows[0]))))if a0.rows else a0
  if d in('dot','cross')and len(a)==2:
   a0,a1=ev(a[0]),ev(a[1])
   if a0.tag in('lst','vec')and a1.tag in('lst','vec'):
    if d=='dot' and len(a0.items)==len(a1.items):return _S(_ma([x*y for x,y in zip(a0.items,a1.items)]),am)
    if d=='cross' and len(a0.items)==3 and len(a1.items)==3:u,w=a0.items,a1.items;return Lst((_S(u[1]*w[2]-u[2]*w[1],am),_S(u[2]*w[0]-u[0]*w[2],am),_S(u[0]*w[1]-u[1]*w[0],am)))
  if d=='norm' and len(a)==1:
   a0=ev(a[0])
   if a0.tag in('lst','vec'):return _S(_ma([x**2 for x in a0.items])**HALF,am)
  g=_ec(d,tuple(ev(x,simp)for x in a),am);return _S(g,am,True)if simp else g
 e=_f(e,env);t=e.tag
 if t=='add':
  ts=[ev(x,simp)for x in e.terms]
  if len(ts)>=2 and all(x.tag=='mat' for x in ts):r0,c0=len(ts[0].rows),len(ts[0].rows[0]);return UNDEF if any(len(m.rows)!=r0 or len(m.rows[0])!=c0 for m in ts[1:])else Mat(tuple(tuple(_S(_ma([m.rows[i][j]for m in ts]))for j in range(c0))for i in range(r0)))
  if len(ts)>=2 and all(x.tag in('lst','vec')for x in ts):n=len(ts[0].items);return UNDEF if any(len(v.items)!=n for v in ts[1:])else Lst(tuple(_S(_ma([v.items[i]for v in ts]))for i in range(n)))
  g=_ma(ts);return _S(g,am,True)if simp else g
 if t=='mul':
  fs=[ev(x,simp)for x in e.factors]
  if any(f.tag=='mat' for f in fs):return _mmul(fs)
  if any(f.tag in('lst','vec')for f in fs):
   vs=[f for f in fs if f.tag in('lst','vec')]
   if len(vs)!=1:return UNDEF
   sc=_mm([f for f in fs if f not in vs]);return Lst(tuple(_S(sc*x)for x in vs[0].items))
  g=_mm(fs);return _S(g,am,True)if simp else g
 if t=='pow':
  b,D=ev(e.base,simp),ev(e.exp,simp)
  if b.tag=='mat' and D.tag=='int':return _H(b,D.v)
  g=b**D;return _S(g,am,True)if simp else g
 if t in('lst','vec'):return(Lst if t=='lst' else Vec)(tuple(ev(x,simp)for x in e.items))
 if t=='mat':return Mat(tuple(tuple(ev(c,simp)for c in r)for r in e.rows))
 return e
def _D(b,a=''):return{'ok':False,'expr':None,'exact':a,'approx':None,'spec2d':('sym',a),'forms':[],'is_antideriv':False,'error':b}
def eval_cas(text,env=None,simplify=True,angle_mode='rad'):
 try:g,j=(text,False)if isinstance(text,Expr)else parse_expr_info(str(text),angle_mode)
 except Exception as ex:return _D('Syntax error: '+str(ex))
 d={'is_antideriv':False,'ivar':None,'integrand':None}
 try:res=_q(g,env,simplify,angle_mode,d)
 except ZeroDivisionError:return _D('undefined (division by 0)','undefined')
 except Exception as ex:return _D(str(ex))
 if res==UNDEF:return _D('undefined','undefined')
 a=bool(d['is_antideriv']);h=_K(res,j)
 if h is not None:b,c=h
 elif res.tag=='lst' and res.items and all(x.tag=='rel' and x.op=='=' for x in res.items):
  b=', '.join(to_str(x)for x in res.items);e=[]
  for i,x in enumerate(res.items):
   if i:e.append(('op',', '))
   e.append(to_2d(x))
  c=('row',e)
 else:b,c=to_str(res,a),to_2d(res,a)
 f=approx_str(res,6,angle_mode)if not a else None
 if f==b:f=None
 return{'ok':True,'expr':res,'exact':b,'approx':f,'spec2d':c,'forms':_J(res,b,a,d['ivar'],d['integrand'],angle_mode),'is_antideriv':a,'error':None}

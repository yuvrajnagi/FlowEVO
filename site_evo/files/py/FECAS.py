import gc;import sys;import fecore as fc;from fecore import(Expr,Int,Flt,Sym,Call,Rel,Vec,Mat,Lst,Str,ZERO,ONE,HALF,I,UNDEF,igcd,ilcm,is_zero,is_one,is_inf,mk_add,mk_mul,has_sym,free_vars,subst,eval_call_basic,eval_complex,eval_num_ast as eval_num,)
def _c(n,*a):return Call(n,a)
_Q=eval_call_basic;_H=has_sym;_D=free_vars;_P=subst;_z=is_zero;_o=is_one;_O=is_inf;_I=mk_add;_N=mk_mul;_L=eval_num;_g=0
def _f(b):
 a=False
 for m in b:
  if sys.modules.get(m)is not None:del sys.modules[m];a=True
 if a:gc.collect()
def _p():import fesimp;return fesimp
def _E():import fefac;return fefac
def _w():import fealg;return fealg
def _G():import fediff;return fediff
def _calc():import fecalc;return fecalc
def _C():import felim;return felim
def _S(e,am='rad',keep_rat=True):
 if e.tag in('int','rat','flt','sym','str'):return e
 return _p().simplify_expr(e,am,keep_rat)
def _M(e):return _p().expand_expr(e)
def _af(e):return _p()._af(e)
def _J(a,v,b=False,c='rad'):return _w().solve_1var(a,v,b,c)
def _K(e,v,a=1):return _G().diff_expr(e,v,a)
def _R(e,v):return _calc().indef_integrate(e,v)
def expand_expr(e):return _p().expand_expr(e)
def combine_fraction(e):return _p().combine_fraction(e)
def simplify_expr(e,angle_mode='rad',keep_rat=True):return _p().simplify_expr(e,angle_mode,keep_rat)
def factor_expr(e):return _E().factor_expr(e)
def partfrac_expr(e,v=None):return _E().partfrac_expr(e,v)
def poly_quo_rem(a,b,v=None):return _E().poly_quo_rem(a,b,v)
def complete_square(e,v=None):return _E().complete_square(e,v)
def solve_1var(eq,v,allow_complex=False,angle_mode='rad',depth=0):return _w().solve_1var(eq,v,allow_complex,angle_mode,depth)
def solve_system(eqs,var_list,angle_mode='rad'):return _w().solve_system(eqs,var_list,angle_mode)
def solve_ineq(rel,v,angle_mode='rad'):return _w().solve_ineq(rel,v,angle_mode)
def diff_expr(e,var_name,order=1):return _G().diff_expr(e,var_name,order)
def indef_integrate(e,v,depth=0):return _calc().indef_integrate(e,v,depth)
integrate_indef=indef_integrate
def def_integrate(e,v,lo,hi,angle_mode='rad'):return _calc().def_integrate(e,v,lo,hi,angle_mode)
def limit_expr(e,v,target,direc=None,angle_mode='rad'):return _C().limit_expr(e,v,target,direc,angle_mode)
def sum_expr(e,v,lo,hi,angle_mode='rad'):return _C().sum_expr(e,v,lo,hi,angle_mode)
def taylor_expr(e,v,center=ZERO,order=5,angle_mode='rad'):return _C().taylor_expr(e,v,center,order,angle_mode)
def riemann_expr(e,v,lo,hi,n,method=Str('left'),angle_mode='rad'):return _C().riemann_expr(e,v,lo,hi,n,method,angle_mode)
def parse_expr(t,angle_mode='rad'):import feparse;return feparse.parse_expr(t,angle_mode)
def to_str(e,plus_c=False):import fefmt;return fefmt.to_str(e,plus_c)
def to_2d(e,plus_c=False):import fefmt;return fefmt.to_2d(e,plus_c)
def approx_str(e,digits=6,angle_mode='rad'):import fefmt;return fefmt.approx_str(e,digits,angle_mode)
_d={};_i={'dsolve':'fepkde','desolve':'fepkde','conv':'fepksr','ioc':'fepksr','taylor_sigma':'fepksr','seq':'fepksr','analyze':'fepkst','dot':'fepkvc','cross':'fepkvc','norm':'fepkvc','proj':'fepkvc','angle':'fepkvc','grad':'fepkvc','line2p':'fepkvc','lines':'fepkvc','plane':'fepkvc','tanline':'fepkvc','arclen':'fepkvc','curvature':'fepkvc','dblint':'fepkvc'};_m=set()
def register_pack_cmd(name,fn,pack=None):
 a=name.lower();_d[a]=(fn,pack or _i.get(a));fc.register_func_name(a)
 if name!=a:fc.register_func_name(name)
def _j(a):
 if not a or a in sys.modules or a in _m:return
 _m.add(a)
 try:__import__(a)
 except Exception:pass
def _s(a):return True if(a is None or a not in sys.modules)else(sys.modules[a]is not None)
def _b(e,a='x'):
 b=_D(e)
 if not b or a in b:return a
 for c in('x','t','y','n','u','theta'):
  if c in b:return c
 return sorted(b)[0]
def _q(a,e,ivar,ig,am='rad',k=False):
 b=[]
 if a.tag in('str','rel','lst','vec','set','mat')or a==UNDEF or _O(a):return b
 if e and ivar and ig is not None:
  try:
   d=_S(_K(a,ivar,1),am)
   if d!=UNDEF:
    c=(d==ig)or _z(_S(d-ig,am))
    if not c:c=sum(1 for tx in(0.37,0.83,1.41)for v1,v2 in((_L(d,{ivar:tx},angle_mode=am),_L(ig,{ivar:tx},angle_mode=am)),)if v1 is not None and v2 is not None and abs(v1-v2)<=1e-5*max(1.0,abs(v2)))>=2
    b.append(('d/dx: matches the integrand' if c else 'd/dx of the answer',ig if c else d,True))
  except(Exception,MemoryError):pass
 f=_D(a)
 if f or a.tag not in('int','rat','flt','sym'):
  try:b.append(('simplified',_S(a,am),False))
  except(Exception,MemoryError):pass
 if a.tag=='add':
  try:b.append(('one fraction',combine_fraction(a),False))
  except(Exception,MemoryError):pass
 h=k and gc.mem_free()<38000
 if f and not h:
  try:
   l=factor_expr(a)
   if l.tag in('mul','pow'):b.append(('factored',l,False))
  except(Exception,MemoryError):pass
  try:
   m=_M(a)
   if m.tag=='add':b.append(('expanded',m,False))
  except(Exception,MemoryError):pass
  if len(f)==1 and not(k and gc.mem_free()<38000):
   v1=next(iter(f))
   try:
    o=complete_square(a,v1)
    if o is not None:b.append(('completed square',o,False))
   except(Exception,MemoryError):pass
   try:
    g=_p();n,d=g._af(a)
    if not _o(d):
     j,i=g.expr_to_poly_1var(n,v1),g.expr_to_poly_1var(d,v1)
     if j is not None and i and g.poly1_deg(i)>=1 and g.poly1_deg(j)>=g.poly1_deg(i):r,s=g.poly1_divmod(j,i);p,q=g.poly1_to_expr(r,v1),g.poly1_to_expr(s,v1);b.append(('long division',p if _z(q)else p+q/d,False))
   except(Exception,MemoryError):pass
 return b
def _a(e,c,b=None):
 if not c:return e
 f=set(b)if b else set()
 for k,a in c.items():
  if k in f or not _H(e,k):continue
  if isinstance(a,Expr):d=a
  elif isinstance(a,int):d=Int(a)
  elif isinstance(a,float):d=Flt(a)
  elif isinstance(a,str):
   try:d=parse_expr(a)
   except Exception:continue
  else:continue
  e=_P(e,k,d)
 return e
def _A(sols,v):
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
def _n(e,env,simp,am,o):
 ev=lambda x,s=True:_n(x,env,s,am,{})
 if e.tag=='call' and e.name=='assign' and len(e.args)==2 and e.args[0].tag=='sym':
  z=_n(e.args[1],env,simp,am,o)
  if env is not None:env[e.args[0].name]=z
  return z
 if e.tag=='rel':
  if _H(e,"y'")or _H(e,"y''"):_j('fepkde')
  if(_H(e,"y'")or _H(e,"y''"))and 'desolve' in _d and _s(_d['desolve'][1]):return _x(_d['desolve'][0],(e,),env,am)
  p=_D(e);A=set(p)if(env and len(p)==1 and not(p-set(env.keys())))else set();h=_a(e,env,A);v=_b(h)
  if h.op=='=':return _A(_J(h,v,False,am)or _J(h,v,True,am),v)
  return solve_ineq(h,v,am)if h.op in('<','<=','>','>=')else h
 if e.tag=='call':
  d,a=e.name,e.args;q=d.lower()
  if q not in _d and q in _i:_j(_i[q])
  if q in _d:
   L,G=_d[q]
   if _s(G):return _x(L,a,env,am)
   if q not in('dot','cross','norm'):return Str('pack not installed: '+str(G))
  if d=='factor' and a:return factor_expr(ev(a[0],False))
  if d=='expand' and a:return _M(ev(a[0],False))
  if d in('simplify','normal','ratnormal')and a:return _S(ev(a[0],False),am,False)
  if d=='combine' and a:return combine_fraction(ev(a[0],False))
  if d=='partfrac' and a:v=_y(a,1,None);return partfrac_expr(_a(a[0],env,{v}if v else _D(a[0])-{'Ans'}),v)
  if d in('quo','rem')and len(a)>=2:v=_y(a,2,None);A={v}if v else(_D(a[0])|_D(a[1]))-{'Ans'};H=poly_quo_rem(_a(a[0],env,A),_a(a[1],env,A),v);return UNDEF if H is None else H[0 if d=='quo' else 1]
  if d in('complete_square','csquare')and a:v=_y(a,1,None);a0=_a(a[0],env,{v}if v else _D(a[0])-{'Ans'});return complete_square(a0,v)or a0
  if d in('solve','csolve','fsolve','linsolve')and a:
   if a[0].tag=='lst':M=list(a[1].items)if(len(a)>=2 and a[1].tag=='lst')else[Sym(v)for v in sorted(set().union(*[_D(x)for x in a[0].items]))];return solve_system(a[0].items,M,am)or Str('no solution')
   v=_y(a,1,_b(a[0]));h=_a(a[0],env,{v})
   if h.tag=='rel' and h.op in('<','<=','>','>='):return solve_ineq(h,v,am)
   k=_J(h,v,d=='csolve',am)
   if not k and d=='solve':k=_J(h,v,True,am)
   return _A(k,v)
  if d=='diff' and a:v=_y(a,1,_b(a[0]));return _K(_a(a[0],env,{v,'y'}),v,a[2].v if(len(a)>=3 and a[2].tag=='int')else 1)
  if d=='integrate' and a:
   v=_y(a,1,_b(a[0]));l=_a(a[0],env,{v})
   if len(a)>=4:return def_integrate(l,v,ev(a[2]),ev(a[3]),am)
   F=_R(l,v)
   if F is None:return _c('integrate',l,Sym(v))
   o['is_antideriv'],o['ivar'],o['integrand']=True,v,_S(l,am);return F
  if d=='limit' and len(a)>=3:v=_y(a,1,_b(a[0]));return limit_expr(_a(a[0],env,{v}),v,ev(a[2]),a[3].text if(len(a)>=4 and a[3].tag=='str')else None,am)
  if d=='sum' and len(a)==4:v=_y(a,1,'n');return sum_expr(_a(a[0],env,{v}),v,ev(a[2]),ev(a[3]),am)
  if d in('taylor','maclaurin')and a:
   l=a[0]
   if len(a)==1:v,B,C=_b(l),ZERO,5
   elif len(a)==2:v,B,C=(a[1].name,ZERO,5)if a[1].tag=='sym' else(_b(l),ZERO,a[1])
   elif len(a)==3:v,B,C=_y(a,1,_b(l)),ZERO,a[2]
   else:v,B,C=_y(a,1,_b(l)),ev(a[2]),ev(a[3])
   return taylor_expr(_a(l,env,{v}),v,B,C,am)
  if d=='riemann' and len(a)>=5:v=_y(a,1,'x');return riemann_expr(_a(a[0],env,{v}),v,ev(a[2]),ev(a[3]),ev(a[4]),a[5]if len(a)>=6 else Str('left'),am)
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
    D=_p();v=_b(a0+a1);J,K=D.expr_to_poly_1var(a0,v),D.expr_to_poly_1var(a1,v)
    if J is not None and K is not None:return D.poly1_to_expr(D.poly1_gcd(J,K),v)
  if d in('det','inv','transpose')and len(a)==1:
   a0=ev(a[0])
   if a0.tag=='mat':
    if d=='det':return _w().mat_det(a0)
    if d=='inv':return _w().mat_inv(a0)
    return Mat(tuple(tuple(a0.rows[r][c]for r in range(len(a0.rows)))for c in range(len(a0.rows[0]))))if a0.rows else a0
  if d in('dot','cross')and len(a)==2:
   a0,a1=ev(a[0]),ev(a[1])
   if a0.tag in('lst','vec')and a1.tag in('lst','vec'):
    if d=='dot' and len(a0.items)==len(a1.items):return _S(_I([x*y for x,y in zip(a0.items,a1.items)]),am)
    if d=='cross' and len(a0.items)==3 and len(a1.items)==3:u,w=a0.items,a1.items;return Lst((_S(u[1]*w[2]-u[2]*w[1],am),_S(u[2]*w[0]-u[0]*w[2],am),_S(u[0]*w[1]-u[1]*w[0],am)))
  if d=='norm' and len(a)==1:
   a0=ev(a[0])
   if a0.tag in('lst','vec'):return _S(_I([x**2 for x in a0.items])**HALF,am)
  g=_Q(d,tuple(ev(x,simp)for x in a),am);return _S(g,am,True)if simp else g
 e=_a(e,env);t=e.tag
 if t=='add':
  ts=[ev(x,simp)for x in e.terms]
  if len(ts)>=2 and all(x.tag=='mat' for x in ts):r0,c0=len(ts[0].rows),len(ts[0].rows[0]);return UNDEF if any(len(m.rows)!=r0 or len(m.rows[0])!=c0 for m in ts[1:])else Mat(tuple(tuple(_S(_I([m.rows[i][j]for m in ts]))for j in range(c0))for i in range(r0)))
  if len(ts)>=2 and all(x.tag in('lst','vec')for x in ts):n=len(ts[0].items);return UNDEF if any(len(v.items)!=n for v in ts[1:])else Lst(tuple(_S(_I([v.items[i]for v in ts]))for i in range(n)))
  g=_I(ts);return _S(g,am,True)if simp else g
 if t=='mul':
  fs=[ev(x,simp)for x in e.factors]
  if any(f.tag=='mat' for f in fs):return _w().mat_mul(fs)
  if any(f.tag in('lst','vec')for f in fs):
   vs=[f for f in fs if f.tag in('lst','vec')]
   if len(vs)!=1:return UNDEF
   sc=_N([f for f in fs if f not in vs]);return Lst(tuple(_S(sc*x)for x in vs[0].items))
  g=_N(fs);return _S(g,am,True)if simp else g
 if t=='pow':
  b,E=ev(e.base,simp),ev(e.exp,simp)
  if b.tag=='mat' and E.tag=='int':return _w().mat_pow(b,E.v)
  g=b**E;return _S(g,am,True)if simp else g
 if t in('lst','vec'):return(Lst if t=='lst' else Vec)(tuple(ev(x,simp)for x in e.items))
 if t=='mat':return Mat(tuple(tuple(ev(c,simp)for c in r)for r in e.rows))
 return e
def _B(b,a=''):return{'ok':False,'expr':None,'exact':a,'approx':None,'spec2d':('sym',a),'forms':[],'is_antideriv':False,'error':b}
def eval_cas(text,env=None,simplify=True,angle_mode='rad',want_forms=True):
 global _g;_g+=1;p=(_g==1)and(getattr(gc,'mem_free',None)is not None)
 try:
  try:
   if isinstance(text,Expr):d,z=text,False
   else:import feparse;d,z=feparse.parse_expr_info(str(text),angle_mode)
   a=env
   if env:
    need=_D(d)
    if any(isinstance(env.get(k),str)for k in need):
     import feparse;a=dict(env)
     for k in need:
      v=a.get(k)
      if isinstance(v,str):
       try:a[k]=feparse.parse_expr(v,angle_mode)
       except Exception:pass
  except Exception as ex:return _B('Syntax error: '+str(ex))
  if p:_f(('feparse','febase'))
  m={'is_antideriv':False,'ivar':None,'integrand':None}
  try:
   res=_n(d,a,simplify,angle_mode,m)
   if env is not None and a is not env:
    for k,v in a.items():
     if k not in env or env[k]!=v:
      if not isinstance(env.get(k),str)or not isinstance(v,Expr):env[k]=v
    if d.tag=='call' and d.name=='assign' and len(d.args)==2 and d.args[0].tag=='sym':env[d.args[0].name]=a[d.args[0].name]
  except ZeroDivisionError:return _B('undefined (division by 0)','undefined')
  except Exception as ex:return _B(str(ex))
  if res==UNDEF:return _B('undefined','undefined')
  c=bool(m['is_antideriv'])
  if p:_f(('fecalc','felim','fealg'))
  g=_q(res,c,m['ivar'],m['integrand'],angle_mode,p)if want_forms else[]
  if p:_f(('fecalc','fediff','felim','fefac','fealg','fesimp','febase'))
  import fefmt;A=fefmt.fsci(res,z)
  if A is not None:b,h=A
  elif res.tag=='lst' and res.items and all(x.tag=='rel' and x.op=='=' for x in res.items):
   b=', '.join(fefmt.to_str(x)for x in res.items)
   if want_forms:
    n=[]
    for i,x in enumerate(res.items):
     if i:n.append(('op',', '))
     n.append(fefmt.to_2d(x))
    h=('row',n)
   else:h=('sym',b)
  else:b=fefmt.to_str(res,c);h=fefmt.to_2d(res,c)if want_forms else('sym',b)
  j=None if c else fefmt.approx_str(res,6,angle_mode);l=fefmt.to_2d(d)if want_forms else None;f=[]
  if want_forms:
   e={b}
   for u,q,o in g:
    if q is None or q==UNDEF or q.tag=='str':continue
    s=fefmt.to_str(q)
    if o or s not in e:e.add(s);f.append((u,s,fefmt.to_2d(q)))
   if res.tag=='rat' and abs(res.p)>res.q:
    t,(w,r)=(-1 if res.p<0 else 1),divmod(abs(res.p),res.q);y=('-' if t<0 else '')+str(w)+' '+str(r)+'/'+str(res.q)
    if y not in e:e.add(y);f.append(('mixed number',y,('row',[('num',str(t*w)),('frac',('num',str(r)),('num',str(res.q)))])))
   if j is not None and j not in e:e.add(j);f.append(('decimal',j,('num',j)))
  if p:_f(('fefmt','febase'))
  return{'ok':True,'expr':res,'exact':b,'approx':j,'spec2d':h,'in_spec':l,'forms':f,'is_antideriv':c,'error':None}
 finally:_g-=1

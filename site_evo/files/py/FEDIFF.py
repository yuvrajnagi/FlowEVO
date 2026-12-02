from fecore import(Int,Sym,Call,ZERO,ONE,HALF,E,is_zero,mk_mul,mk_add,has_sym,free_vars,eval_call_basic);from fesimp import _S
def _c(n,*a):return Call(n,a)
def diff_expr(e,var_name,order=1):
 if order<=0:return e
 if e.tag=='rel' and e.op=='=':F=e.lhs-e.rhs;c=free_vars(F)-{var_name};b='y' if 'y' in c else(sorted(c)[0]if c else None);return _S(-diff_expr(F,var_name,1)/diff_expr(F,b,1))if b else diff_expr(F,var_name,order)
 a=e
 for _ in range(order):a=_S(_a(a,var_name))
 return a
def _a(e,x):
 t=e.tag
 if t in('int','rat','flt','str'):return ZERO
 if t=='sym':return ONE if e.name==x else ZERO
 if not has_sym(e,x):return ZERO
 if t=='add':return mk_add([_a(y,x)for y in e.terms])
 if t=='mul':fs=e.factors;h=[mk_mul(list(fs[:i])+[df]+list(fs[i+1:]))for i,f in enumerate(fs)for df in(_a(f,x),)if not is_zero(df)];return mk_add(h)if h else ZERO
 if t=='pow':
  b,g=e.base,e.exp;j,k=has_sym(b,x),has_sym(g,x)
  if j and not k:return g*(b**(g-1))*_a(b,x)
  if not j and k:return e*(ONE if b==E else eval_call_basic('ln',(b,)))*_a(g,x)
  return e*(_a(g,x)*eval_call_basic('ln',(b,))+g*_a(b,x)/b)
 if t=='call':
  c,a=e.name,e.args
  if len(a)==1:
   u=a[0];d=_a(u,x)
   if is_zero(d):return ZERO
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
  if c=='logb' and len(a)==2:u,b=a;return _a(u,x)/(u*eval_call_basic('ln',(b,)))if not has_sym(b,x)else _a(_c('ln',u)/_c('ln',b),x)
  return _c('diff',e,Sym(x))
 return ZERO

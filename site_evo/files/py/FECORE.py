import math
def igcd(a,b):
 a,b=abs(a),abs(b)
 while b:a,b=b,a%b
 return a
def ilcm(a,b):return 0 if(a==0 or b==0)else abs(a//igcd(a,b)*b)
def isqrt_floor(n):
 if n<0:return-1
 if n<2:return n
 x=1<<((n.bit_length()+1)>>1)
 while True:
  y=(x+n//x)>>1
  if y>=x:return x
  x=y
def iroot_exact(n,k):
 if n<0 or k<=0:return-1
 if n<=1 or k==1:return n
 if k==2:r=isqrt_floor(n);return r if r*r==n else-1
 b,c=1,1<<((n.bit_length()+k-1)//k+1)
 while b<=c:
  a=(b+c)>>1;p=a**k
  if p==n:return a
  if p<n:b=a+1
  else:c=a-1
 return-1
def prime_factors_int(n,limit=10000):
 if n<=0:return None
 f={}
 while(n&1)==0:f[2]=f.get(2,0)+1;n>>=1
 d=3
 while d*d<=n and d<=limit:
  while n%d==0:f[d]=f.get(d,0)+1;n//=d
  d+=2
 if n>1:
  if d>limit and n>limit*limit:return None
  f[n]=f.get(n,0)+1
 return f
def simplify_radical_int(n,k=2):
 if n<=1:return(n,1)
 r=iroot_exact(n,k)
 if r>=0:return(r,1)
 c=prime_factors_int(n,2000)
 if c is None:return(1,n)
 a,b=1,1
 for p,e in c.items():
  q,d=divmod(e,k)
  if q:a*=p**q
  if d:b*=p**d
 return(a,b)
def exact_log_rat(p1,q1,p2,q2):
 if p1<=0 or q1<=0 or p2<=0 or q2<=0 or p2==q2:return None
 if p1==q1:return(0,1)
 fs=[prime_factors_int(v)for v in(p1,q1,p2,q2)]
 if any(x is None for x in fs):return None
 ex,eb={},{}
 for p,e in fs[0].items():ex[p]=ex.get(p,0)+e
 for p,e in fs[1].items():ex[p]=ex.get(p,0)-e
 for p,e in fs[2].items():eb[p]=eb.get(p,0)+e
 for p,e in fs[3].items():eb[p]=eb.get(p,0)-e
 ex={p:e for p,e in ex.items()if e};eb={p:e for p,e in eb.items()if e}
 if not eb or set(ex.keys())!=set(eb.keys()):return None
 a=None
 for p,d in ex.items():
  f=eb[p];g=igcd(d,f);c,b=d//g,f//g
  if b<0:c,b=-c,-b
  if a is None:a=(c,b)
  elif a!=(c,b):return None
 return a
def _format_float(val,digits=6):
 if math.isnan(val)or math.isinf(val):return None
 if val==0.0:return '0'
 a=abs(val);s=('{:.'+str(digits)+'g}').format(val)
 if a>=1e10 or a<1e-4:return s.replace('e+0','e').replace('e+','e').replace('e-0','e-')
 if 'e' not in s and '.' in s:s=s.rstrip('0').rstrip('.')
 return '0' if s=='-0' else s
def exact_sci_parts(num,den=1):
 if num==0:return('0',0)
 d=(num<0)^(den<0);num,den=abs(num),abs(den);g=igcd(num,den);num//=g;den//=g;a=b=0
 while(den&1)==0:den>>=1;a+=1
 while den%5==0:den//=5;b+=1
 if den!=1:return None
 k=a if a>b else b
 if k>a:num*=1<<(k-a)
 elif k>b:num*=5**(k-b)
 s=str(num);e=len(s)-1-k;c=s.rstrip('0')
 if len(c)>12:return None
 m=c if len(c)==1 else c[0]+'.'+c[1:];return(('-'+m)if d else m,e)
class Expr:
 __slots__=();tag='expr'
 def __add__(a,o):return mk_add((a,_j(o)))
 def __radd__(a,o):return mk_add((_j(o),a))
 def __sub__(a,o):return mk_add((a,mk_neg(_j(o))))
 def __rsub__(a,o):return mk_add((_j(o),mk_neg(a)))
 def __mul__(a,o):return mk_mul((a,_j(o)))
 def __rmul__(a,o):return mk_mul((_j(o),a))
 def __truediv__(a,o):return mk_div(a,_j(o))
 def __rtruediv__(a,o):return mk_div(_j(o),a)
 def __pow__(a,o):return mk_pow(a,_j(o))
 def __rpow__(a,o):return mk_pow(_j(o),a)
 def __neg__(a):return mk_neg(a)
 def __pos__(a):return a
 def __repr__(a):return to_str(a)
class Int(Expr):
 __slots__=('v',);tag='int'
 def __init__(a,v):a.v=int(v)
 def __eq__(a,o):return isinstance(o,Int)and a.v==o.v
 def __hash__(a):return hash(('i',a.v))
class Rat(Expr):
 __slots__=('p','q');tag='rat'
 def __init__(a,p,q):
  if q==0:raise ZeroDivisionError('division by zero')
  if q<0:p,q=-p,-q
  g=igcd(p,q);a.p,a.q=p//g,q//g
 def __eq__(a,o):return isinstance(o,Rat)and a.p==o.p and a.q==o.q
 def __hash__(a):return hash(('r',a.p,a.q))
class Flt(Expr):
 __slots__=('v',);tag='flt'
 def __init__(a,v):a.v=float(v)
 def __eq__(a,o):return isinstance(o,Flt)and a.v==o.v
 def __hash__(a):return hash(('f',a.v))
class Sym(Expr):
 __slots__=('name',);tag='sym'
 def __init__(a,name):a.name=name
 def __eq__(a,o):return isinstance(o,Sym)and a.name==o.name
 def __hash__(a):return hash(('s',a.name))
class Add(Expr):
 __slots__=('terms','_h');tag='add'
 def __init__(a,terms):a.terms=tuple(terms);a._h=hash(('+',a.terms))
 def __eq__(a,o):return isinstance(o,Add)and a._h==o._h and a.terms==o.terms
 def __hash__(a):return a._h
class Mul(Expr):
 __slots__=('factors','_h');tag='mul'
 def __init__(a,factors):a.factors=tuple(factors);a._h=hash(('*',a.factors))
 def __eq__(a,o):return isinstance(o,Mul)and a._h==o._h and a.factors==o.factors
 def __hash__(a):return a._h
class Pow(Expr):
 __slots__=('base','exp','_h');tag='pow'
 def __init__(a,base,exp):a.base,a.exp=base,exp;a._h=hash(('^',base,exp))
 def __eq__(a,o):return isinstance(o,Pow)and a._h==o._h and a.base==o.base and a.exp==o.exp
 def __hash__(a):return a._h
class Call(Expr):
 __slots__=('name','args','_h');tag='call'
 def __init__(a,name,args):a.name,a.args=name,tuple(args);a._h=hash(('c',name,a.args))
 def __eq__(a,o):return isinstance(o,Call)and a._h==o._h and a.name==o.name and a.args==o.args
 def __hash__(a):return a._h
class Rel(Expr):
 __slots__=('op','lhs','rhs','_h');tag='rel'
 def __init__(a,op,lhs,rhs):a.op,a.lhs,a.rhs=op,lhs,rhs;a._h=hash(('=',op,lhs,rhs))
 def __eq__(a,o):return isinstance(o,Rel)and a._h==o._h and a.op==o.op and a.lhs==o.lhs and a.rhs==o.rhs
 def __hash__(a):return a._h
def Eq(lhs,rhs):return Rel('=',lhs,rhs)
def Ineq(op,lhs,rhs):return Rel(op,lhs,rhs)
class Vec(Expr):
 __slots__=('items','_h');tag='vec'
 def __init__(a,items):a.items=tuple(items);a._h=hash(('v',a.items))
 def __eq__(a,o):return isinstance(o,Vec)and a._h==o._h and a.items==o.items
 def __hash__(a):return a._h
class Mat(Expr):
 __slots__=('rows','_h');tag='mat'
 def __init__(a,rows):a.rows=tuple(tuple(r)for r in rows);a._h=hash(('m',a.rows))
 def __eq__(a,o):return isinstance(o,Mat)and a._h==o._h and a.rows==o.rows
 def __hash__(a):return a._h
class Lst(Expr):
 __slots__=('items','_h');tag='lst'
 def __init__(a,items):a.items=tuple(items);a._h=hash(('l',a.items))
 def __eq__(a,o):return isinstance(o,Lst)and a._h==o._h and a.items==o.items
 def __hash__(a):return a._h
List=Lst
class Set(Expr):
 __slots__=('items','_h');tag='set'
 def __init__(a,items):a.items=tuple(items);a._h=hash(('S',a.items))
 def __eq__(a,o):return isinstance(o,Set)and a._h==o._h and a.items==o.items
 def __hash__(a):return a._h
class Str(Expr):
 __slots__=('text',);tag='str'
 def __init__(a,text):a.text=str(text)
 def __eq__(a,o):return isinstance(o,Str)and a.text==o.text
 def __hash__(a):return hash(('T',a.text))
ZERO=Int(0);ONE=Int(1);NEG_ONE=Int(-1);TWO=Int(2);HALF=Rat(1,2);NEG_HALF=Rat(-1,2);PI=Sym('pi');E=Sym('e');I=Sym('i');OO=Sym('oo');NEG_OO=Mul((NEG_ONE,OO));UNDEF=Sym('undef');CONST_NAMES={'pi','e','i','oo','undef'}
def _j(x):
 if isinstance(x,Expr):return x
 if isinstance(x,int):return Int(x)
 if isinstance(x,float):return Flt(x)
 if isinstance(x,str):return Sym(x)
 raise TypeError('Bad expr')
def is_num(e):return e.tag in('int','rat','flt')
def is_exact_num(e):return e.tag in('int','rat')
def is_zero(e):return(e.tag=='int' and e.v==0)or(e.tag=='flt' and e.v==0.0)
def is_one(e):return(e.tag=='int' and e.v==1)or(e.tag=='flt' and e.v==1.0)
def is_neg_one(e):return(e.tag=='int' and e.v==-1)or(e.tag=='flt' and e.v==-1.0)
def num_as_rat(e):return(e.v,1)if e.tag=='int' else((e.p,e.q)if e.tag=='rat' else None)
def num_val(e):return float(e.v)if e.tag=='int' else(e.p/e.q if e.tag=='rat' else(e.v if e.tag=='flt' else None))
def is_neg_num(e):return(e.tag=='int' and e.v<0)or(e.tag=='rat' and e.p<0)or(e.tag=='flt' and e.v<0.0)
def is_inf(e):
 if e==OO:return 1
 if e.tag=='mul' and len(e.factors)==2 and e.factors[0]==NEG_ONE and e.factors[1]==OO:return-1
 return 0
def mk_rat(p,q=1):
 if q==0:return UNDEF
 if p==0:return ZERO
 if q<0:p,q=-p,-q
 g=igcd(p,q);p//=g;q//=g;return Int(p)if q==1 else Rat(p,q)
def _n(a,b):
 if a.tag=='flt' or b.tag=='flt':return Flt(num_val(a)+num_val(b))
 e,c=num_as_rat(a);f,d=num_as_rat(b);return mk_rat(e*d+f*c,c*d)
def _f(a,b):
 if a.tag=='flt' or b.tag=='flt':return Flt(num_val(a)*num_val(b))
 c,d=num_as_rat(a);e,f=num_as_rat(b);return mk_rat(c*e,d*f)
def _num_neg(a):
 if a.tag=='int':return Int(-a.v)
 if a.tag=='rat':return Rat(-a.p,a.q)
 if a.tag=='flt':return Flt(-a.v)
 return mk_mul((NEG_ONE,a))
def _H(a):
 if is_zero(a):return UNDEF
 if a.tag=='int':return mk_rat(1,a.v)
 if a.tag=='rat':return mk_rat(a.q,a.p)
 if a.tag=='flt':return Flt(1.0/a.v)
 return mk_pow(a,NEG_ONE)
def _i(e):
 if is_num(e):return(e,ZERO)
 if e==I:return(ZERO,ONE)
 if e.tag=='mul' and len(e.factors)==2 and is_num(e.factors[0])and e.factors[1]==I:return(ZERO,e.factors[0])
 if e.tag=='add' and len(e.terms)==2:
  c,d=e.terms
  for a,b in((c,d),(d,c)):
   if is_num(a):
    if b==I:return(a,ONE)
    if b.tag=='mul' and len(b.factors)==2 and is_num(b.factors[0])and b.factors[1]==I:return(a,b.factors[0])
 return None
def _y(b,c):
 if is_zero(c):return b
 a=I if is_one(c)else Mul((c,I));return a if is_zero(b)else Add((b,a))
def has_sym(e,name):
 t=e.tag
 if t=='sym':return e.name==name
 if t=='add':return any(has_sym(x,name)for x in e.terms)
 if t=='mul':return any(has_sym(x,name)for x in e.factors)
 if t=='pow':return has_sym(e.base,name)or has_sym(e.exp,name)
 if t=='call':return any(has_sym(x,name)for x in e.args)
 if t=='rel':return has_sym(e.lhs,name)or has_sym(e.rhs,name)
 if t in('lst','vec','set'):return any(has_sym(x,name)for x in e.items)
 if t=='mat':return any(has_sym(c,name)for r in e.rows for c in r)
 return False
def free_vars(e,out=None):
 if out is None:out=set()
 t=e.tag
 if t=='sym':
  if e.name not in CONST_NAMES and e.name!='C':out.add(e.name)
 elif t=='add':
  for x in e.terms:free_vars(x,out)
 elif t=='mul':
  for x in e.factors:free_vars(x,out)
 elif t=='pow':free_vars(e.base,out);free_vars(e.exp,out)
 elif t=='call':
  if e.name in('integrate','sum','limit','riemann')and len(e.args)>=2 and e.args[1].tag=='sym':
   b=free_vars(e.args[0]);b.discard(e.args[1].name);out.update(b)
   for a in e.args[2:]:free_vars(a,out)
  else:
   for a in e.args:free_vars(a,out)
 elif t=='rel':free_vars(e.lhs,out);free_vars(e.rhs,out)
 elif t in('lst','vec','set'):
  for x in e.items:free_vars(x,out)
 elif t=='mat':
  for r in e.rows:
   for c in r:free_vars(c,out)
 return out
def subst(e,var_name,val):
 t=e.tag
 if t=='sym':return val if e.name==var_name else e
 if t in('int','rat','flt','str'):return e
 if t=='add':return mk_add([subst(x,var_name,val)for x in e.terms])
 if t=='mul':return mk_mul([subst(x,var_name,val)for x in e.factors])
 if t=='pow':return mk_pow(subst(e.base,var_name,val),subst(e.exp,var_name,val))
 if t=='call':
  if e.name in('integrate','sum','limit')and len(e.args)>=2 and e.args[1].tag=='sym' and e.args[1].name==var_name:return Call(e.name,(e.args[0],e.args[1])+tuple(subst(a,var_name,val)for a in e.args[2:]))
  return eval_call_basic(e.name,tuple(subst(a,var_name,val)for a in e.args))
 if t=='rel':return Rel(e.op,subst(e.lhs,var_name,val),subst(e.rhs,var_name,val))
 if t=='lst':return Lst(tuple(subst(x,var_name,val)for x in e.items))
 if t=='vec':return Vec(tuple(subst(x,var_name,val)for x in e.items))
 if t=='set':return Set(tuple(subst(x,var_name,val)for x in e.items))
 if t=='mat':return Mat(tuple(tuple(subst(c,var_name,val)for c in r)for r in e.rows))
 return e
def expr_size(e):
 t=e.tag
 if t in('int','rat','flt','sym','str'):return 1
 if t=='add':return 1+sum(expr_size(x)for x in e.terms)
 if t=='mul':return 1+sum(expr_size(x)for x in e.factors)
 if t=='pow':return 1+expr_size(e.base)+expr_size(e.exp)
 if t=='call':return 1+sum(expr_size(x)for x in e.args)
 if t=='rel':return 1+expr_size(e.lhs)+expr_size(e.rhs)
 if t in('lst','vec','set'):return 1+sum(expr_size(x)for x in e.items)
 if t=='mat':return 1+sum(expr_size(c)for r in e.rows for c in r)
 return 1
def mk_neg(e):
 if is_num(e):return _num_neg(e)
 if e==UNDEF:return UNDEF
 if e.tag=='mul':
  if is_num(e.factors[0]):
   c=_num_neg(e.factors[0])
   if is_one(c):return e.factors[1]if len(e.factors)==2 else Mul(e.factors[1:])
   return Mul((c,)+e.factors[1:])
  return Mul((NEG_ONE,)+e.factors)
 if e.tag=='add':return mk_add([mk_neg(x)for x in e.terms])
 return Mul((NEG_ONE,e))
def mk_sub(a,b):return mk_add((a,mk_neg(b)))
def mk_div(a,b):
 if is_zero(b):return UNDEF
 if is_zero(a):return ZERO
 if is_one(b):return a
 if is_neg_one(b):return mk_neg(a)
 if is_num(a)and is_num(b):return _f(a,_H(b))
 g,f=_i(a),_i(b)
 if g is not None and f is not None and not is_zero(f[1]):h,i=g;d,e=f;c=_n(_f(d,d),_f(e,e));j=_f(_n(_f(h,d),_f(i,e)),_H(c));k=_f(_n(_f(i,d),_num_neg(_f(h,e))),_H(c));return _y(j,k)
 return mk_mul((a,mk_pow(b,NEG_ONE)))
def _s(p,q,n):
 if n==0:return ONE
 if n<0:
  if p==0:return UNDEF
  p,q,n=q,p,-n
  if q<0:p,q=-p,-q
 if p==0:return ZERO
 if q==1 and abs(p)==1:return ONE if(p==1 or(n&1)==0)else NEG_ONE
 if max(abs(p).bit_length(),q.bit_length())*n>6000:return None
 return mk_rat(p**n,q**n)
def _q(p,q,a,b):
 if p==0:return ZERO if a>0 else UNDEF
 if p<0:
  p=-p
  if(b&1)==1:d=_q(p,q,a,b);return None if d is None else(mk_neg(d)if(a&1)else d)
  if b==2:d=_q(p,q,a,b);return None if d is None else mk_mul((mk_pow(I,Int(a)),d))
  return None
 if a<0:p,q,a=q,p,-a
 h,f=divmod(a,b);l,m=simplify_radical_int(p,b);n,o=simplify_radical_int(q,b)
 if m==1 and o==1:
  r=_s(l,n,a)
  if r is not None:return r
 if f*max(p.bit_length(),q.bit_length())<200 and(b-f)*q.bit_length()<200:
  i=(p**f)*(q**(b-f));j,e=simplify_radical_int(i,b);g=_s(p,q,h)
  if g is None:return None
  c=_f(g,mk_rat(j,q))
  if e==1:return c
  k=Pow(Int(e),Rat(1,b));return k if is_one(c)else Mul((c,k))
 return None
def mk_pow(base,exp):
 if base==UNDEF or exp==UNDEF:return UNDEF
 if is_zero(exp):return UNDEF if(is_zero(base)or is_inf(base))else ONE
 if is_one(exp):return base
 if is_one(base)and not is_inf(exp):return ONE
 if is_zero(base):
  if is_num(exp):return ZERO if not is_neg_num(exp)else UNDEF
 i=is_inf(base)
 if i and is_num(exp):
  d=num_val(exp)
  if d<0:return ZERO
  if d>0:
   if i>0:return OO
   if exp.tag=='int':return OO if(exp.v&1)==0 else NEG_OO
 if base==I and exp.tag=='int':return(ONE,I,NEG_ONE,Mul((NEG_ONE,I)))[exp.v&3]
 if base==E:
  if exp.tag=='call' and exp.name=='ln' and len(exp.args)==1:return exp.args[0]
  if exp.tag=='mul' and len(exp.factors)==2 and is_exact_num(exp.factors[0]):
   h=exp.factors[1]
   if h.tag=='call' and h.name=='ln' and len(h.args)==1:return mk_pow(h.args[0],exp.factors[0])
  j=is_inf(exp)
  if j==1:return OO
  if j==-1:return ZERO
 if is_exact_num(base)and exp.tag=='int':
  r=_s(*num_as_rat(base),exp.v)
  if r is not None:return r
 if is_exact_num(base)and exp.tag=='rat':
  r=_q(*num_as_rat(base),exp.p,exp.q)
  if r is not None:return r
 if is_num(base)and is_num(exp)and(base.tag=='flt' or exp.tag=='flt'):
  e,d=num_val(base),num_val(exp)
  if e<0:
   if exp.tag=='int':return Flt(e**exp.v)
   if exp.tag=='rat' and(exp.q&1):r=abs(e)**(exp.p/exp.q);return Flt(-r if(exp.p&1)else r)
   if abs(d-0.5)<1e-12:return mk_mul((Flt(math.sqrt(-e)),I))
   return UNDEF
  if e==0.0 and d<0:return UNDEF
  try:return Flt(e**d)
  except Exception:return UNDEF
 if exp.tag=='int' and abs(exp.v)<=12:
  l=_i(base)
  if l is not None and not is_zero(l[1]):
   if exp.v<0:return mk_div(ONE,mk_pow(base,Int(-exp.v)))
   b,a,k=ONE,base,exp.v
   while k:
    if k&1:b=mk_mul((b,a))
    k>>=1
    if k:a=mk_mul((a,a))
   return b
 if base.tag=='pow':
  if exp.tag=='int' or base.base==E:return mk_pow(base.base,mk_mul((base.exp,exp)))
  if is_exact_num(base.base)and not is_neg_num(base.base)and is_exact_num(base.exp)and is_exact_num(exp):return mk_pow(base.base,_f(base.exp,exp))
 if base.tag=='mul' and exp.tag=='int':return mk_mul([mk_pow(f,exp)for f in base.factors])
 if base.tag=='mul' and exp.tag=='rat' and is_exact_num(base.factors[0]):
  c=base.factors[0]
  if not is_neg_num(c)and not is_one(c):g=base.factors[1]if len(base.factors)==2 else Mul(base.factors[1:]);return mk_mul((mk_pow(c,exp),Pow(g,exp)))
 return Pow(base,exp)
_I={'sin':1,'cos':2,'sec':3,'csc':4,'tan':5,'cot':6}
def _B(e):
 t=e.tag
 if t in('int','rat','flt'):return(0,0,'')
 if e==PI:return(1,0,'pi')
 if e==I:return(1,1,'i')
 if t=='sym':return(2,0,e.name)
 if t=='pow':
  a=e.base.tag
  if e.base==PI:return(1,0,'pi')
  if e.base==E:return(3,0,to_str(e.exp))
  if a=='sym':return(2,0,e.base.name)
  if is_exact_num(e.base):return(4,0,to_str(e))
  if a=='call':return(4,_I.get(e.base.name,10),to_str(e))
  if a=='add':return(5,expr_size(e.base),to_str(e))
 if t=='call':return(4,_I.get(e.name,10),to_str(e))
 if t=='add':return(5,expr_size(e),to_str(e))
 return(6,0,to_str(e))
def mk_mul(factors):
 flat=[]
 for f in factors:
  if f==UNDEF:return UNDEF
  if f.tag=='mul':flat.extend(f.factors)
  else:flat.append(f)
 if not flat:return ONE
 a,g,e=ONE,0,[]
 for f in flat:
  if is_zero(f):
   if g or any(r==UNDEF or is_inf(r)for r in flat):return UNDEF
   return ZERO
  if f==OO:g=1
  elif is_num(f):a=_f(a,f)
  else:e.append(f)
 if g:
  if is_zero(a):return UNDEF
  if not e:return NEG_OO if is_neg_num(a)else OO
 if len(e)>=2:
  n,h,q=None,[],0
  for f in e:
   m=_i(f)
   if m is not None:
    q+=1
    if n is None:n=m
    else:u,w=n;x,y=m;n=(_n(_f(u,x),_num_neg(_f(w,y))),_n(_f(u,y),_f(w,x)))
   else:h.append(f)
  if q>=2:return mk_mul([a,_y(n[0],n[1])]+h)
 d,i,j={},[],[]
 for f in e:
  b,o=(f.base,f.exp)if f.tag=='pow' else(f,ONE)
  if b.tag=='int' and b.v>1 and o==HALF:j.append(b.v);continue
  if b in d:d[b]=mk_add((d[b],o))
  else:d[b]=o;i.append(b)
 c=[]
 if j:
  z=1
  for v in j:z*=v
  k,l=simplify_radical_int(z,2)
  if k!=1:a=_f(a,Int(k))
  if l!=1:
   s=Int(l)
   if s in d:d[s]=mk_add((d[s],HALF))
   else:c.append(Pow(s,HALF))
 for b in i:
  o=d[b]
  if is_zero(o):continue
  p=mk_pow(b,o)
  if is_num(p):a=_f(a,p)
  elif p.tag=='mul':
   for t in p.factors:
    if is_num(t):a=_f(a,t)
    else:c.append(t)
  else:c.append(p)
 if is_zero(a):return ZERO
 if len(c)==1 and c[0].tag=='add' and not is_one(a):
  m=_i(c[0])
  if m is not None:return _y(_f(a,m[0]),_f(a,m[1]))
 c.sort(key=_B)
 if g:c.append(OO)
 if not c:return a
 if not is_one(a):c.insert(0,a)
 return c[0]if len(c)==1 else Mul(c)
def _split_coeff(term):
 if is_num(term):return(term,None)
 if term.tag=='mul' and is_num(term.factors[0]):a=term.factors[1]if len(term.factors)==2 else Mul(term.factors[1:]);return(term.factors[0],a)
 return(ONE,term)
def _p(e):
 _,a=_split_coeff(e)
 if a is None:return(1,0,'~',0,0,'')
 if a==I or(has_sym(a,'i')and not free_vars(a)):return(2,0,'~i',0,1,to_str(a))
 j=a.tag
 if j=='sym':
  if a.name in CONST_NAMES:return(1,-1,a.name,0,0,a.name)
  c=a.name.count("'");return(0,-100-c*50,a.name.rstrip("'"),-100-c*50,0,a.name)
 if j=='pow' and a.base.tag=='sym' and a.base.name not in CONST_NAMES:
  h=num_val(a.exp)
  if h is not None:i=int(h*100);return(0,-i,a.base.name,-i,0,a.base.name)
 if j=='mul':
  g,b,d,k=0,None,0,False
  for f in a.factors:
   if f.tag=='sym' and f.name not in CONST_NAMES:
    k=True;g+=100
    if b is None or f.name<b:b,d=f.name,100
   elif f.tag=='pow' and f.base.tag=='sym' and f.base.name not in CONST_NAMES:
    h=num_val(f.exp)
    if h is not None:
     k=True;i=int(h*100);g+=i
     if b is None or f.base.name<b:b,d=f.base.name,i
  if k:return(0,-g,b or 'z',-d,0,to_str(a))
 if j=='call' and a.name=='O':return(3,0,'~O',0,0,to_str(a))
 return(0,0,'~',0,0,to_str(a))
def mk_add(terms):
 g=[]
 for t in terms:
  if t==UNDEF:return UNDEF
  if t.tag=='add':g.extend(t.terms)
  else:g.append(t)
 if not g:return ZERO
 e,f,j,h=ZERO,False,False,False;a,i={},[]
 for t in g:
  k=is_inf(t)
  if k==1:j=True;continue
  if k==-1:h=True;continue
  c,d=_split_coeff(t)
  if d is None:e=_n(e,c)if f else c;f=True
  elif d in a:a[d]=_n(a[d],c)
  else:a[d]=c;i.append(d)
 if j and h:return UNDEF
 if j:return OO
 if h:return NEG_OO
 b=[]
 for d in i:
  c=a[d]
  if not is_zero(c):b.append(d if is_one(c)else mk_mul((c,d)))
 if f and not is_zero(e):b.append(e)
 if not b:return ZERO
 if len(b)==1:return b[0]
 b.sort(key=_p)
 if len(b)==2:
  l,m=_p(b[0]),_p(b[1]);n,_=_split_coeff(b[0]);o,_=_split_coeff(b[1])
  if l[4]==0 and m[4]==0 and is_neg_num(n)and not is_neg_num(o):b[0],b[1]=b[1],b[0]
 return Add(b)
def _x(p,q):
 p=p%(2*q)
 if p==0 or p==q:return ZERO
 b=1
 if p>q:p,b=2*q-p,-1
 if 2*p>q:p=q-p
 g=igcd(p,q);p//=g;q//=g;a=None
 if(p,q)==(1,2):a=ONE
 elif(p,q)==(1,6):a=HALF
 elif(p,q)==(1,4):a=HALF*Pow(TWO,HALF)
 elif(p,q)==(1,3):a=HALF*Pow(Int(3),HALF)
 elif(p,q)==(1,12):a=Rat(1,4)*(Pow(Int(6),HALF)-Pow(TWO,HALF))
 elif(p,q)==(5,12):a=Rat(1,4)*(Pow(Int(6),HALF)+Pow(TWO,HALF))
 return None if a is None else(mk_neg(a)if b<0 else a)
def _D(a):
 if is_zero(a):return(0,1)
 if a==PI:return(1,1)
 if a.tag=='mul' and len(a.factors)==2 and is_exact_num(a.factors[0])and a.factors[1]==PI:return num_as_rat(a.factors[0])
 return None
def _J(a,d,b='rad'):
 e=None
 if b=='deg' and is_exact_num(d):p,q=num_as_rat(d);g=igcd(p,180*q);e=(p//g,(180*q)//g)
 elif b=='rad':e=_D(d)
 if e is None:return None
 p,q=e;s=_x(p,q)if a in('sin','tan','csc','cot')else None;c=_x(q-2*p,2*q)if a in('cos','tan','sec','cot')else None
 if a=='sin':return s
 if a=='cos':return c
 if a=='tan' and s is not None and c is not None:return UNDEF if is_zero(c)else mk_div(s,c)
 if a=='cot' and s is not None and c is not None:return UNDEF if is_zero(s)else mk_div(c,s)
 if a=='csc' and s is not None:return UNDEF if is_zero(s)else mk_div(ONE,s)
 if a=='sec' and c is not None:return UNDEF if is_zero(c)else mk_div(ONE,c)
 return None
def _G(b,a,angle_mode='rad'):
 def _ret(p,q):
  if angle_mode=='deg':return mk_rat(p*180,q)
  return ZERO if p==0 else mk_rat(p,q)*PI
 e=HALF*Pow(TWO,HALF);d=HALF*Pow(Int(3),HALF);f=Rat(1,3)*Pow(Int(3),HALF);g=Pow(Int(3),HALF)
 if b=='asin':
  for k,c in((ZERO,(0,1)),(HALF,(1,6)),(e,(1,4)),(d,(1,3)),(ONE,(1,2))):
   if a==k:return _ret(*c)
   if a==mk_neg(k):return _ret(-c[0],c[1])
 elif b=='acos':
  for k,c in((ONE,(0,1)),(d,(1,6)),(e,(1,4)),(HALF,(1,3)),(ZERO,(1,2)),(NEG_HALF,(2,3)),(mk_neg(e),(3,4)),(mk_neg(d),(5,6)),(NEG_ONE,(1,1))):
   if a==k:return _ret(*c)
 elif b=='atan':
  if is_inf(a)==1:return _ret(1,2)
  if is_inf(a)==-1:return _ret(-1,2)
  for k,c in((ZERO,(0,1)),(f,(1,6)),(ONE,(1,4)),(g,(1,3))):
   if a==k:return _ret(*c)
   if a==mk_neg(k):return _ret(-c[0],c[1])
 return None
_K={'arcsin':'asin','arccos':'acos','arctan':'atan'}
def eval_call_basic(name,args,angle_mode='rad'):
 name=_K.get(name,name)
 if name=='exp' and len(args)==1:return mk_pow(E,args[0])
 if name=='sqrt' and len(args)==1:return mk_pow(args[0],HALF)
 if name=='log' and len(args)==2:name='logb'
 if name=='ln' and len(args)==1:
  a=args[0]
  if a==ONE:return ZERO
  if a==E:return ONE
  if a.tag=='pow' and a.base==E:return a.exp
  if is_zero(a):return NEG_OO
  if is_inf(a)==1:return OO
  if a.tag=='flt':return UNDEF if a.v<=0 else Flt(math.log(a.v))
  if a.tag=='rat' and a.p==1 and a.q>1:return mk_neg(Call('ln',(Int(a.q),)))
  return Call('ln',(a,))
 if name=='log' and len(args)==1:
  a=args[0]
  if a==ONE:return ZERO
  if a==Int(10):return ONE
  if a.tag=='pow' and a.base==Int(10):return a.exp
  if is_exact_num(a)and not is_neg_num(a)and not is_zero(a):
   r=exact_log_rat(*num_as_rat(a),10,1)
   if r is not None:return mk_rat(*r)
  if a.tag=='flt':return UNDEF if a.v<=0 else Flt(math.log10(a.v))
  return Call('log',(a,))
 if name=='logb' and len(args)==2:
  x,b=args
  if x==ONE:return ZERO
  if x==b:return ONE
  if x.tag=='pow' and x.base==b:return x.exp
  if is_exact_num(x)and is_exact_num(b):
   r=exact_log_rat(*num_as_rat(x),*num_as_rat(b))
   if r is not None:return mk_rat(*r)
  if x.tag=='flt' or b.tag=='flt':
   g,f=num_val(x),num_val(b)
   if g is not None and f is not None and g>0 and f>0 and f!=1.0:return Flt(math.log(g)/math.log(f))
  if b==E:return eval_call_basic('ln',(x,),angle_mode)
  if b==Int(10):return eval_call_basic('log',(x,),angle_mode)
  return Call('logb',(x,b))
 if name=='abs' and len(args)==1:
  a=args[0]
  if is_num(a):return _num_neg(a)if is_neg_num(a)else a
  d=_i(a)
  if d is not None and not is_zero(d[1]):return mk_pow(_n(_f(d[0],d[0]),_f(d[1],d[1])),HALF)
  if is_inf(a):return OO
  if a.tag=='call' and a.name=='abs':return a
  if a.tag=='mul' and is_num(a.factors[0])and is_neg_num(a.factors[0]):return Call('abs',(mk_neg(a),))
  return Call('abs',(a,))
 if name=='fact' and len(args)==1:
  a=args[0]
  if a.tag=='int' and 0<=a.v<=200:
   r=1
   for k in range(2,a.v+1):r*=k
   return Int(r)
  return Call('fact',(a,))
 if name in('floor','ceil')and len(args)==1:
  a=args[0]
  if a.tag=='int':return a
  if a.tag=='rat':return Int(a.p//a.q if name=='floor' else-((-a.p)//a.q))
  if a.tag=='flt':return Int(math.floor(a.v)if name=='floor' else math.ceil(a.v))
  return Call(name,(a,))
 if name in('sin','cos','tan','csc','sec','cot')and len(args)==1:
  a=args[0];e=_J(name,a,angle_mode)
  if e is not None:return e
  if a.tag=='flt':
   c=math.radians(a.v)if angle_mode=='deg' else a.v
   if name in('sin','cos','tan'):return Flt(getattr(math,name)(c))
   v=math.sin(c)if name=='csc' else(math.cos(c)if name=='sec' else math.tan(c));return UNDEF if abs(v)<1e-15 else Flt(1.0/v)
  if a.tag=='mul' and is_num(a.factors[0])and is_neg_num(a.factors[0]):h=mk_neg(a);return Call(name,(h,))if name in('cos','sec')else mk_neg(Call(name,(h,)))
  return Call(name,(a,))
 if name in('asin','acos','atan')and len(args)==1:
  a=args[0];e=_G(name,a,angle_mode)
  if e is not None:return e
  if a.tag=='flt':
   v=a.v
   if name!='atan':
    if abs(v)>1.0:
     if abs(v)<1.0+1e-12:v=1.0 if v>0 else-1.0
     else:return UNDEF
   r=getattr(math,name)(v);return Flt(math.degrees(r)if angle_mode=='deg' else r)
  return Call(name,(a,))
 if name in('sinh','cosh','tanh')and len(args)==1:
  a=args[0]
  if is_zero(a):return ONE if name=='cosh' else ZERO
  if a.tag=='flt':return Flt(getattr(math,name)(a.v))
  return Call(name,(a,))
 return Call(name,args)
_EXTRA_FUNCS=set()
def register_func_name(name):_EXTRA_FUNCS.add(name)
def parse_expr(text,angle_mode="rad"):import feparse;return feparse.parse_expr(text,angle_mode)
def parse_expr_info(text,angle_mode="rad"):import feparse;return feparse.parse_expr_info(text,angle_mode)
def to_str(expr,is_antideriv=False):import feparse;return feparse.to_str(expr,is_antideriv)
def eval_complex(expr,var_map=None,angle_mode="rad"):import feparse;return feparse.eval_complex(expr,var_map,angle_mode)
def approx_str(expr,digits=6,angle_mode="rad"):import feparse;return feparse.approx_str(expr,digits,angle_mode)
def to_2d(expr,is_antideriv=False):import feparse;return feparse.to_2d(expr,is_antideriv)
def _r_add(a,b):import feparse;return feparse._r_add(a,b)
def _r_sub(a,b):import feparse;return feparse._r_sub(a,b)
def _r_mul(a,b):import feparse;return feparse._r_mul(a,b)
def _r_div(a,b):import feparse;return feparse._r_div(a,b)
def poly1_add(a,b):import feparse;return feparse.poly1_add(a,b)
def poly1_mul(a,b):import feparse;return feparse.poly1_mul(a,b)
def poly1_deg(p):import feparse;return feparse.poly1_deg(p)
def poly1_divmod(a,b):import feparse;return feparse.poly1_divmod(a,b)
def poly1_gcd(a,b):import feparse;return feparse.poly1_gcd(a,b)
def expr_to_poly_1var(e,v):import feparse;return feparse.expr_to_poly_1var(e,v)
def poly1_to_expr(p,v):import feparse;return feparse.poly1_to_expr(p,v)
def _monom_mul(m1,m2):import feparse;return feparse._monom_mul(m1,m2)
def expr_to_mpoly(e):import feparse;return feparse.expr_to_mpoly(e)
def mpoly_to_expr(mp):import feparse;return feparse.mpoly_to_expr(mp)
def eval_num_ast(expr_or_text,var_map=None,env=None,angle_mode="rad"):import feparse;return feparse.eval_num_ast(expr_or_text,var_map,env,angle_mode)

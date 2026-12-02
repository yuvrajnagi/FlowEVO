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
def iroot_exact(n,k):import febase;return febase.iroot_exact(n,k)
def _format_float(val,digits=6):
 if math.isnan(val)or math.isinf(val):return None
 if val==0.0:return '0'
 a=abs(val);s=('{:.'+str(digits)+'g}').format(val)
 if a>=1e10 or a<1e-4:return s.replace('e+0','e').replace('e+','e').replace('e-0','e-')
 if 'e' not in s and '.' in s:s=s.rstrip('0').rstrip('.')
 return '0' if s=='-0' else s
def _skey(e):
 t=e.tag
 if t in('int','flt'):return str(e.v)
 if t=='rat':return '%d/%d'%(e.p,e.q)
 if t=='sym':return e.name
 if t=='str':return e.text
 if t=='pow':return _skey(e.base)+'^'+_skey(e.exp)
 if t=='mul':return '*'.join(_skey(x)for x in e.factors)
 if t=='add':return '+'.join(_skey(x)for x in e.terms)
 if t=='call':return e.name+'('+','.join(_skey(x)for x in e.args)+')'
 return t
class Expr:
 __slots__=();tag='expr'
 def __add__(a,o):return mk_add((a,_a(o)))
 def __radd__(a,o):return mk_add((_a(o),a))
 def __sub__(a,o):return mk_add((a,mk_neg(_a(o))))
 def __rsub__(a,o):return mk_add((_a(o),mk_neg(a)))
 def __mul__(a,o):return mk_mul((a,_a(o)))
 def __rmul__(a,o):return mk_mul((_a(o),a))
 def __truediv__(a,o):return mk_div(a,_a(o))
 def __rtruediv__(a,o):return mk_div(_a(o),a)
 def __pow__(a,o):return mk_pow(a,_a(o))
 def __rpow__(a,o):return mk_pow(_a(o),a)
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
class _i(Expr):
 __slots__=('items','_h')
 def __init__(a,items):a.items=tuple(items);a._h=hash((a.tag,a.items))
 def __eq__(a,o):return type(o)is type(a)and a._h==o._h and a.items==o.items
 def __hash__(a):return a._h
class Vec(_i):tag='vec'
class Lst(_i):tag='lst'
List=Lst
class Set(_i):tag='set'
class Mat(Expr):
 __slots__=('rows','_h');tag='mat'
 def __init__(a,rows):a.rows=tuple(tuple(r)for r in rows);a._h=hash(('m',a.rows))
 def __eq__(a,o):return isinstance(o,Mat)and a._h==o._h and a.rows==o.rows
 def __hash__(a):return a._h
class Str(Expr):
 __slots__=('text',);tag='str'
 def __init__(a,text):a.text=str(text)
 def __eq__(a,o):return isinstance(o,Str)and a.text==o.text
 def __hash__(a):return hash(('T',a.text))
ZERO=Int(0);ONE=Int(1);NEG_ONE=Int(-1);TWO=Int(2);HALF=Rat(1,2);NEG_HALF=Rat(-1,2);PI=Sym('pi');E=Sym('e');I=Sym('i');OO=Sym('oo');NEG_OO=Mul((NEG_ONE,OO));UNDEF=Sym('undef');CONST_NAMES={'pi','e','i','oo','undef'}
def _a(x):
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
def _num_add(a,b):
 if a.tag=='flt' or b.tag=='flt':return Flt(num_val(a)+num_val(b))
 e,c=num_as_rat(a);f,d=num_as_rat(b);return mk_rat(e*d+f*c,c*d)
def _num_mul(a,b):
 if a.tag=='flt' or b.tag=='flt':return Flt(num_val(a)*num_val(b))
 c,d=num_as_rat(a);e,f=num_as_rat(b);return mk_rat(c*e,d*f)
def _num_neg(a):t=a.tag;return Int(-a.v)if t=='int' else(Rat(-a.p,a.q)if t=='rat' else(Flt(-a.v)if t=='flt' else mk_mul((NEG_ONE,a))))
def _f(a):
 if is_zero(a):return UNDEF
 t=a.tag;return mk_rat(1,a.v)if t=='int' else(mk_rat(a.q,a.p)if t=='rat' else(Flt(1.0/a.v)if t=='flt' else mk_pow(a,NEG_ONE)))
def _as_complex_pair(e):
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
def _c(b,c):
 if is_zero(c):return b
 a=I if is_one(c)else Mul((c,I));return a if is_zero(b)else Add((b,a))
def _j(e):
 t=e.tag
 if t=='add':return e.terms
 if t=='mul':return e.factors
 if t=='pow':return(e.base,e.exp)
 if t=='call':return e.args
 if t=='rel':return(e.lhs,e.rhs)
 if t in('lst','vec','set'):return e.items
 if t=='mat':return tuple(c for r in e.rows for c in r)
 return()
def has_sym(e,name):return(e.name==name)if e.tag=='sym' else any(has_sym(x,name)for x in _j(e))
def free_vars(e,out=None):
 if out is None:out=set()
 t=e.tag
 if t=='sym':
  if e.name not in CONST_NAMES and e.name!='C':out.add(e.name)
 elif t=='call' and e.name in('integrate','sum','limit','riemann')and len(e.args)>=2 and e.args[1].tag=='sym':
  b=free_vars(e.args[0]);b.discard(e.args[1].name);out.update(b)
  for a in e.args[2:]:free_vars(a,out)
 else:
  for x in _j(e):free_vars(x,out)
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
 if t in('lst','vec','set'):return type(e)(tuple(subst(x,var_name,val)for x in e.items))
 if t=='mat':return Mat(tuple(tuple(subst(c,var_name,val)for c in r)for r in e.rows))
 return e
def expr_size(e):return 1+sum(expr_size(x)for x in _j(e))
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
 if is_num(a)and is_num(b):return _num_mul(a,_f(b))
 g,f=_as_complex_pair(a),_as_complex_pair(b)
 if g is not None and f is not None and not is_zero(f[1]):h,i=g;d,e=f;c=_num_add(_num_mul(d,d),_num_mul(e,e));j=_num_mul(_num_add(_num_mul(h,d),_num_mul(i,e)),_f(c));k=_num_mul(_num_add(_num_mul(i,d),_num_neg(_num_mul(h,e))),_f(c));return _c(j,k)
 return mk_mul((a,mk_pow(b,NEG_ONE)))
def _pow_exact_int(p,q,n):
 if n==0:return ONE
 if n<0:
  if p==0:return UNDEF
  p,q,n=q,p,-n
  if q<0:p,q=-p,-q
 if p==0:return ZERO
 if q==1 and abs(p)==1:return ONE if(p==1 or(n&1)==0)else NEG_ONE
 if max(abs(p).bit_length(),q.bit_length())*n>6000:return None
 return mk_rat(p**n,q**n)
def _pow_exact_rat(p,q,a,b):import febase;return febase._pow_exact_rat(p,q,a,b)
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
  r=_pow_exact_int(*num_as_rat(base),exp.v)
  if r is not None:return r
 if is_exact_num(base)and exp.tag=='rat':
  r=_pow_exact_rat(*num_as_rat(base),exp.p,exp.q)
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
  l=_as_complex_pair(base)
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
  if is_exact_num(base.base)and not is_neg_num(base.base)and is_exact_num(base.exp)and is_exact_num(exp):return mk_pow(base.base,_num_mul(base.exp,exp))
 if base.tag=='mul' and exp.tag=='int':return mk_mul([mk_pow(f,exp)for f in base.factors])
 if base.tag=='mul' and exp.tag=='rat' and is_exact_num(base.factors[0]):
  c=base.factors[0]
  if not is_neg_num(c)and not is_one(c):g=base.factors[1]if len(base.factors)==2 else Mul(base.factors[1:]);return mk_mul((mk_pow(c,exp),Pow(g,exp)))
 return Pow(base,exp)
_g={'sin':1,'cos':2,'sec':3,'csc':4,'tan':5,'cot':6}
def _d(e):
 t=e.tag
 if t in('int','rat','flt'):return(0,0,'')
 if e==PI:return(1,0,'pi')
 if e==I:return(1,1,'i')
 if t=='sym':return(2,0,e.name)
 if t=='pow':
  a=e.base.tag
  if e.base==PI:return(1,0,'pi')
  if e.base==E:return(3,0,_skey(e.exp))
  if a=='sym':return(2,0,e.base.name)
  if is_exact_num(e.base):return(4,0,_skey(e))
  if a=='call':return(4,_g.get(e.base.name,10),_skey(e))
  if a=='add':return(5,expr_size(e.base),_skey(e))
 if t=='call':return(4,_g.get(e.name,10),_skey(e))
 if t=='add':return(5,expr_size(e),_skey(e))
 return(6,0,_skey(e))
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
  elif is_num(f):a=_num_mul(a,f)
  else:e.append(f)
 if g:
  if is_zero(a):return UNDEF
  if not e:return NEG_OO if is_neg_num(a)else OO
 if len(e)>=2:
  n,h,q=None,[],0
  for f in e:
   m=_as_complex_pair(f)
   if m is not None:
    q+=1
    if n is None:n=m
    else:u,w=n;x,y=m;n=(_num_add(_num_mul(u,x),_num_neg(_num_mul(w,y))),_num_add(_num_mul(u,y),_num_mul(w,x)))
   else:h.append(f)
  if q>=2:return mk_mul([a,_c(n[0],n[1])]+h)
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
  if k!=1:a=_num_mul(a,Int(k))
  if l!=1:
   s=Int(l)
   if s in d:d[s]=mk_add((d[s],HALF))
   else:c.append(Pow(s,HALF))
 for b in i:
  o=d[b]
  if is_zero(o):continue
  p=mk_pow(b,o)
  if is_num(p):a=_num_mul(a,p)
  elif p.tag=='mul':
   for t in p.factors:
    if is_num(t):a=_num_mul(a,t)
    else:c.append(t)
  else:c.append(p)
 if is_zero(a):return ZERO
 if len(c)==1 and c[0].tag=='add' and not is_one(a):
  m=_as_complex_pair(c[0])
  if m is not None:return _c(_num_mul(a,m[0]),_num_mul(a,m[1]))
 c.sort(key=_d)
 if g:c.append(OO)
 if not c:return a
 if not is_one(a):c.insert(0,a)
 return c[0]if len(c)==1 else Mul(c)
def _split_coeff(term):
 if is_num(term):return(term,None)
 if term.tag=='mul' and is_num(term.factors[0]):a=term.factors[1]if len(term.factors)==2 else Mul(term.factors[1:]);return(term.factors[0],a)
 return(ONE,term)
def _b(e):
 _,a=_split_coeff(e)
 if a is None:return(1,0,'~',0,0,'')
 if a==I or(has_sym(a,'i')and not free_vars(a)):return(2,0,'~i',0,1,_skey(a))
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
  if k:return(0,-g,b or 'z',-d,0,_skey(a))
 if j=='call' and a.name=='O':return(3,0,'~O',0,0,_skey(a))
 return(0,0,'~',0,0,_skey(a))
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
  if d is None:e=_num_add(e,c)if f else c;f=True
  elif d in a:a[d]=_num_add(a[d],c)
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
 b.sort(key=_b)
 if len(b)==2:
  l,m=_b(b[0]),_b(b[1]);n,_=_split_coeff(b[0]);o,_=_split_coeff(b[1])
  if l[4]==0 and m[4]==0 and is_neg_num(n)and not is_neg_num(o):b[0],b[1]=b[1],b[0]
 return Add(b)
_EXTRA_FUNCS=set()
def register_func_name(name):_EXTRA_FUNCS.add(name)
def simplify_radical_int(n,k=2):import febase;return febase.simplify_radical_int(n,k)
def eval_call_basic(name,args,angle_mode='rad'):
 name={'arcsin':'asin','arccos':'acos','arctan':'atan'}.get(name,name)
 if len(args)==1:
  a=args[0]
  if name=='exp':return mk_pow(E,a)
  if name=='sqrt':return mk_pow(a,HALF)
  if name=='ln':
   if a==ONE:return ZERO
   if a==E:return ONE
   if a.tag=='pow' and a.base==E:return a.exp
   if is_zero(a):return NEG_OO
   if is_inf(a)==1:return OO
  if name in('sin','cos','tan')and is_zero(a):return ONE if name=='cos' else ZERO
  if free_vars(a):
   if name=='abs':
    if a.tag=='call' and a.name=='abs':return a
    if a.tag=='mul' and is_num(a.factors[0])and is_neg_num(a.factors[0]):return Call('abs',(mk_neg(a),))
    return Call('abs',(a,))
   if name in('sin','cos','tan','csc','sec','cot'):
    if a.tag=='mul' and is_num(a.factors[0])and is_neg_num(a.factors[0]):b=mk_neg(a);return Call(name,(b,))if name in('cos','sec')else mk_neg(Call(name,(b,)))
    return Call(name,(a,))
   if name in('ln','log','asin','acos','atan','sinh','cosh','tanh','fact','floor','ceil'):return Call(name,(a,))
 import febase;return febase.eval_call_basic(name,args,angle_mode)
def eval_complex(expr,var_map=None,angle_mode='rad'):import febase;return febase.eval_complex(expr,var_map,angle_mode)
def eval_num_ast(expr_or_text,var_map=None,env=None,angle_mode='rad'):
 if isinstance(expr_or_text,Expr)and is_num(expr_or_text):return num_val(expr_or_text)
 import febase;return febase.eval_num_ast(expr_or_text,var_map,env,angle_mode)
eval_num=eval_num_ast
def parse_expr(text,angle_mode='rad'):import feparse;return feparse.parse_expr(text,angle_mode)
def parse_expr_info(text,angle_mode='rad'):import feparse;return feparse.parse_expr_info(text,angle_mode)
def to_str(expr,is_antideriv=False):import fefmt;return fefmt.to_str(expr,is_antideriv)
def approx_str(expr,digits=6,angle_mode='rad'):import fefmt;return fefmt.approx_str(expr,digits,angle_mode)
def to_2d(expr,is_antideriv=False):import fefmt;return fefmt.to_2d(expr,is_antideriv)

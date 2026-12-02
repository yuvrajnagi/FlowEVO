import math;import fecore as _fc;from fecore import(Expr,Int,Rat,Flt,Pow,Mul,ZERO,ONE,NEG_ONE,TWO,HALF,NEG_HALF,PI,E,I,OO,NEG_OO,UNDEF,Call,igcd,isqrt_floor,is_num,is_exact_num,is_zero,is_one,is_neg_num,is_inf,num_as_rat,num_val,mk_rat,mk_neg,mk_div,mk_mul,mk_pow,_num_add,_num_mul,_num_neg,_as_complex_pair,_pow_exact_int,)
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
def _pow_exact_rat(p,q,a,b):
 if p==0:return ZERO if a>0 else UNDEF
 if p<0:
  p=-p
  if(b&1)==1:d=_pow_exact_rat(p,q,a,b);return None if d is None else(mk_neg(d)if(a&1)else d)
  if b==2:d=_pow_exact_rat(p,q,a,b);return None if d is None else mk_mul((mk_pow(I,Int(a)),d))
  return None
 if a<0:p,q,a=q,p,-a
 h,f=divmod(a,b);l,m=simplify_radical_int(p,b);n,o=simplify_radical_int(q,b)
 if m==1 and o==1:
  r=_pow_exact_int(l,n,a)
  if r is not None:return r
 if f*max(p.bit_length(),q.bit_length())<200 and(b-f)*q.bit_length()<200:
  i=(p**f)*(q**(b-f));j,e=simplify_radical_int(i,b);g=_pow_exact_int(p,q,h)
  if g is None:return None
  c=_num_mul(g,mk_rat(j,q))
  if e==1:return c
  k=Pow(Int(e),Rat(1,b));return k if is_one(c)else Mul((c,k))
 return None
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
def _a(p,q):
 p=p%(2*q)
 if p==0 or p==q:return ZERO
 b=1
 if p>q:p,b=2*q-p,-1
 if 2*p>q:p=q-p
 g=igcd(p,q);p//=g;q//=g;a=None
 if(p,q)==(1,2):a=ONE
 elif(p,q)==(1,6):a=HALF
 elif(p,q)==(1,4):a=HALF*_fc.Pow(TWO,HALF)
 elif(p,q)==(1,3):a=HALF*_fc.Pow(Int(3),HALF)
 elif(p,q)==(1,12):a=Rat(1,4)*(_fc.Pow(Int(6),HALF)-_fc.Pow(TWO,HALF))
 elif(p,q)==(5,12):a=Rat(1,4)*(_fc.Pow(Int(6),HALF)+_fc.Pow(TWO,HALF))
 return None if a is None else(mk_neg(a)if b<0 else a)
def _c(a):
 if is_zero(a):return(0,1)
 if a==PI:return(1,1)
 if a.tag=='mul' and len(a.factors)==2 and is_exact_num(a.factors[0])and a.factors[1]==PI:return num_as_rat(a.factors[0])
 return None
def _d(a,d,b='rad'):
 e=None
 if b=='deg' and is_exact_num(d):p,q=num_as_rat(d);g=igcd(p,180*q);e=(p//g,(180*q)//g)
 elif b=='rad':e=_c(d)
 if e is None:return None
 p,q=e;s=_a(p,q)if a in('sin','tan','csc','cot')else None;c=_a(q-2*p,2*q)if a in('cos','tan','sec','cot')else None
 if a=='sin':return s
 if a=='cos':return c
 if a=='tan' and s is not None and c is not None:return UNDEF if is_zero(c)else mk_div(s,c)
 if a=='cot' and s is not None and c is not None:return UNDEF if is_zero(s)else mk_div(c,s)
 if a=='csc' and s is not None:return UNDEF if is_zero(s)else mk_div(ONE,s)
 if a=='sec' and c is not None:return UNDEF if is_zero(c)else mk_div(ONE,c)
 return None
def _b(b,a,angle_mode='rad'):
 def _ret(p,q):
  if angle_mode=='deg':return mk_rat(p*180,q)
  return ZERO if p==0 else mk_rat(p,q)*PI
 e=HALF*_fc.Pow(TWO,HALF);d=HALF*_fc.Pow(Int(3),HALF);f=Rat(1,3)*_fc.Pow(Int(3),HALF);g=_fc.Pow(Int(3),HALF)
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
_f={'arcsin':'asin','arccos':'acos','arctan':'atan'}
def eval_call_basic(name,args,angle_mode='rad'):
 name=_f.get(name,name)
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
  d=_as_complex_pair(a)
  if d is not None and not is_zero(d[1]):return mk_pow(_num_add(_num_mul(d[0],d[0]),_num_mul(d[1],d[1])),HALF)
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
  a=args[0];e=_d(name,a,angle_mode)
  if e is not None:return e
  if a.tag=='flt':
   c=math.radians(a.v)if angle_mode=='deg' else a.v
   if name in('sin','cos','tan'):return Flt(getattr(math,name)(c))
   v=math.sin(c)if name=='csc' else(math.cos(c)if name=='sec' else math.tan(c));return UNDEF if abs(v)<1e-15 else Flt(1.0/v)
  if a.tag=='mul' and is_num(a.factors[0])and is_neg_num(a.factors[0]):h=mk_neg(a);return Call(name,(h,))if name in('cos','sec')else mk_neg(Call(name,(h,)))
  return Call(name,(a,))
 if name in('asin','acos','atan')and len(args)==1:
  a=args[0];e=_b(name,a,angle_mode)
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
def eval_complex(e,var_map=None,angle_mode='rad'):
 h=var_map or{}
 try:
  t=e.tag
  if t=='int':return float(e.v)
  if t=='rat':return e.p/e.q
  if t=='flt':return e.v
  if t=='sym':
   a=e.name
   if a=='pi':return math.pi
   if a=='e':return math.e
   if a=='i':return 1j
   return h.get(a)
  if t=='add':
   g=0.0
   for x in e.terms:
    v=eval_complex(x,h,angle_mode)
    if v is None:return None
    g+=v
   return g
  if t=='mul':
   g=1.0
   for x in e.factors:
    v=eval_complex(x,h,angle_mode)
    if v is None:return None
    g*=v
   return g
  if t=='pow':
   b,i=eval_complex(e.base,h,angle_mode),eval_complex(e.exp,h,angle_mode)
   if b is None or i is None:return None
   if not isinstance(b,complex)and b<0 and e.exp.tag=='rat' and(e.exp.q&1):r=abs(b)**(e.exp.p/e.exp.q);return-r if(e.exp.p&1)else r
   if not isinstance(b,complex)and not isinstance(i,complex):
    if b==0.0 and i<0:return None
    if b<0 and i!=int(i):return complex(b,0.0)**i
    return b**i
   return complex(b)**complex(i)
  if t=='call':
   a,d=e.name,e.args
   if len(d)==1:
    v=eval_complex(d[0],h,angle_mode)
    if v is None:return None
    if a=='abs':return abs(v)
    if isinstance(v,complex):return None
    if a=='ln':return None if v<=0 else math.log(v)
    if a=='log':return None if v<=0 else math.log10(v)
    if a in('sin','cos','tan','csc','sec','cot'):
     f=math.radians(v)if angle_mode=='deg' else v
     if a in('sin','cos'):return getattr(math,a)(f)
     if a=='tan':c=math.cos(f);return None if abs(c)<1e-14 else math.sin(f)/c
     if a=='csc':s=math.sin(f);return None if abs(s)<1e-14 else 1.0/s
     if a=='sec':c=math.cos(f);return None if abs(c)<1e-14 else 1.0/c
     s=math.sin(f);return None if abs(s)<1e-14 else math.cos(f)/s
    if a in('asin','acos','atan'):
     if a!='atan':
      if abs(v)>1.0+1e-12:return None
      v=max(-1.0,min(1.0,v))
     r=getattr(math,a)(v);return math.degrees(r)if angle_mode=='deg' else r
    if a in('sinh','cosh','tanh'):return getattr(math,a)(v)
    if a=='sign':return 1.0 if v>0 else(-1.0 if v<0 else 0.0)
    if a in('floor','ceil'):return float(getattr(math,a)(v))
    if a=='fact':return None if(v<0 or v!=int(v)or v>170)else float(math.gamma(v+1.0))
   elif a=='logb' and len(d)==2:
    v,b=eval_complex(d[0],h,angle_mode),eval_complex(d[1],h,angle_mode)
    if v is None or b is None or isinstance(v,complex)or isinstance(b,complex):return None
    return None if(v<=0 or b<=0 or b==1.0)else math.log(v)/math.log(b)
  return None
 except Exception:return None
def eval_num_ast(expr_or_text,var_map=None,env=None,angle_mode='rad'):
 if isinstance(expr_or_text,(int,float)):v=float(expr_or_text);return None if(math.isnan(v)or math.isinf(v))else v
 if isinstance(expr_or_text,str):
  try:import feparse;e=feparse.parse_expr(expr_or_text,angle_mode)
  except Exception:return None
 elif isinstance(expr_or_text,Expr):e=expr_or_text
 else:return None
 b={}
 if env:
  for k,a in env.items():
   if var_map and k in var_map:continue
   if isinstance(a,(int,float)):b[k]=float(a)
   elif isinstance(a,str):
    try:
     import feparse;c=eval_complex(feparse.parse_expr(a,angle_mode),b,angle_mode)
     if c is not None:b[k]=c
    except Exception:pass
   elif isinstance(a,Expr):
    c=eval_complex(a,b,angle_mode)
    if c is not None:b[k]=c
 if var_map:
  for k,a in var_map.items():
   if isinstance(a,Expr):
    c=eval_complex(a,b,angle_mode)
    if c is None:return None
    b[k]=c
   else:b[k]=float(a)
 r=eval_complex(e,b,angle_mode)
 if r is None:return None
 if isinstance(r,complex):
  if abs(r.imag)>1e-9*max(1.0,abs(r.real)):return None
  r=r.real
 return None if(math.isnan(r)or math.isinf(r))else float(r)
eval_num=eval_num_ast

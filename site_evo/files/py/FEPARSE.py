import math;import fecore as _fc;from fecore import(Expr,Int,Rat,Flt,Sym,Pow,Call,Rel,Mat,Lst,Str,ZERO,NEG_ONE,HALF,PI,OO,UNDEF,CONST_NAMES,igcd,is_num,is_exact_num,is_one,is_neg_num,is_inf,mk_rat,mk_neg,mk_pow,mk_mul,mk_add,eval_call_basic,_format_float,_num_neg,exact_sci_parts);_Q=(' sin cos tan csc sec cot asin acos atan arcsin arccos arctan sinh cosh tanh asinh acosh atanh ' 'ln log logb log10 exp sqrt cbrt abs sign floor ceil fact factorial diff derive integrate int ' 'limit lim sum product taylor series maclaurin riemann factor expand simplify partfrac combine ' 'normal ratnormal solve csolve fsolve linsolve nsolve quo rem gcd lcm igcd ilcm ifactor ' 'complete_square csquare approx evalf exact det inv transpose trn rref trace dot cross norm ' 'proj angle grad div curl laplacian desolve ode ode2 ivp analyze area volume arclen surfarea ' 'avgval converges series_test roc ioc seq mean median stdev variance five_num linreg quadreg ' 'expreg powreg lnreg normalpdf normalcdf invnorm tcdf invt ttest tint chi2cdf binompdf ' 'binomcdf poissonpdf poissoncdf nCr nPr comb perm O interval union min max re im conj arg ');_O=(' pi oo inf infinity theta Ans ans undef nan true false left right mid midpoint trap trapezoid ' 'simpson lin quad exp pow ln rad deg and or diverges converges dne ')
def _y(w):return((' '+w+' ')in _Q)or(w in _fc._EXTRA_FUNCS)
def _K(w):return(' '+w+' ')in _O
_H={'\u2212':'-','\u2013':'-','\u00d7':'*','\u00b7':'*','\u2217':'*','\u00f7':'/','\u03c0':' pi ','\u221e':' oo ','\u03b8':' theta ','\u221a':' sqrt ','\u2264':'<=','\u2265':'>=','\u2260':'!=','\u2192':'->','\u2032':"'",'\u2033':"''",'\u222b':' integrate ','\u2211':' sum ','\u00b2':'^2','\u00b3':'^3','\u2074':'^4','\u2075':'^5','\u2076':'^6','\u2077':'^7','\u2078':'^8','\u2079':'^9','\u2070':'^0','\u00b9':'^1'}
def register_func_name(name):_fc._EXTRA_FUNCS.add(name)
def _B(a):
 b=[];i,n=0,len(a)
 while i<n:
  c=a[i]
  if c=='\u207b' and i+1<n and a[i+1]=='\u00b9':b.append('^(-1)');i+=2;continue
  b.append(_H.get(c,c));i+=1
 return ''.join(b)
def _s(s):
 h=s.lower()
 if 'e' in h:
  g=h.index('e');a,e=h[:g],int(h[g+1:])
  if '.' in a:f=a.index('.');d=len(a)-f-1;c=a[:f]+a[f+1:]
  else:d,c=0,a
  b=int(c)if c else 0;i=e-d
  if b==0:return(ZERO,True)
  if abs(i)<=600:return(Int(b*(10**i)),True)if i>=0 else(mk_rat(b,10**(-i)),True)
  return(Flt(float(s)),True)
 return(Flt(float(s)),False)if '.' in s else(Int(int(s)),False)
def _J(h):
 s=_B(h);a,i,n,b=[],0,len(s),False
 while i<n:
  d=s[i]
  if d in ' \t\r\n':i+=1;continue
  if d=='"' or(d=="'" and(not a or a[-1][0]in('(',',','OP','REL'))):
   j=i+1
   while j<n and s[j]!=d:j+=1
   if j<n and(d=='"' or j-i<=2):a.append(('STR',s[i+1:j]));i=j+1;continue
  if d=="'":
   j=i
   while j<n and s[j]=="'":j+=1
   a.append(('PRIME',s[i:j]));i=j;continue
  if d.isdigit()or(d=='.' and i+1<n and s[i+1].isdigit()):
   j=i
   while j<n and s[j].isdigit():j+=1
   if j<n and s[j]=='.':
    j+=1
    while j<n and s[j].isdigit():j+=1
   if j<n and s[j]in('e','E'):
    k=j+1
    if k<n and s[k]in('+','-'):k+=1
    if k<n and s[k].isdigit():
     while k<n and s[k].isdigit():k+=1
     j=k
   o,l=_s(s[i:j])
   if l:b=True
   a.append(('NUM',o));i=j;continue
  if i+1<n:
   e=s[i:i+2]
   if e=='**':a.append(('OP','^'));i+=2;continue
   if e in('<=','>=','!=','=='):a.append(('REL','=' if e=='==' else e));i+=2;continue
   if e==':=':a.append(('ASSIGN',':='));i+=2;continue
   if e=='->':a.append(('STO','->'));i+=2;continue
  if d in '+-*/^!':a.append(('OP',d));i+=1;continue
  if d in '=<>':a.append(('REL',d));i+=1;continue
  if d in '()[],|;':a.append((d,d));i+=1;continue
  if d.isalpha()or d=='_':
   j=i
   while j<n and(s[j].isalnum()or s[j]=='_'):j+=1
   w=s[i:j];k=j
   while k<n and s[k]in ' \t':k+=1
   f=(k<n and s[k]=='(')
   if w=='d' and k<n and s[k]=='/':a.append(('ID','d'));i=j;continue
   m=w.lower()
   if(len(w)==1 or _y(w)or _y(m)or _K(w)or _K(m)or '_' in w or any(c.isdigit()for c in w)):a.append(('ID',w));i=j;continue
   if len(w)==2 and w[0]=='d' and len(a)>=2 and a[-1]==('OP','/')and a[-2]==('ID','d'):a.append(('ID',w));i=j;continue
   if f:
    g=False
    for p in range(1,len(w)):
     if _y(w[p:])or _y(w[p:].lower()):
      for c in w[:p]:a.append(('ID',c))
      a.append(('ID',w[p:]));g=True;break
    if not g:a.append(('ID',w))
    i=j;continue
   if len(w)<=3 and w.isalpha()and w.islower():
    for c in w:a.append(('ID',c))
   else:a.append(('ID',w))
   i=j;continue
  raise ValueError('Unexpected character: '+d)
 return a,b
def _D(a,b,d):
 if _y(a)or _y(a.lower()):return True
 if a in('f','g','h','F','G','H','r','P','Q','u','v'):return True
 if a=='y':
  j,c,inner=d+2,1,[]
  while j<len(b)and c>0:
   if b[j][0]=='(':c+=1
   elif b[j][0]==')':
    c-=1
    if c==0:break
   inner.append(b[j]);j+=1
  return(not any(t[0]=='ID' and t[1]=='y' for t in inner))and len(inner)<=3
 if a in('a','b','s')and d+3<len(b)and b[d+3][0]==')':e=b[d+2];return e[0]=='NUM' or(e[0]=='ID' and e[1]in('n','k','i','t'))
 return len(a)>1 and a not in('pi','oo','inf','theta','Ans','ans')
class _L:
 __slots__=('toks','pos','n','in_abs','angle_mode')
 def __init__(a,toks,angle_mode='rad'):a.toks,a.pos,a.n,a.in_abs,a.angle_mode=toks,0,len(toks),0,angle_mode
 def peek(a,off=0):b=a.pos+off;return a.toks[b]if b<a.n else('EOF','')
 def next(a):t=a.peek();a.pos+=1;return t
 def expect(a,kind,val=None):
  t=a.peek()
  if t[0]!=kind or(val is not None and t[1]!=val):raise ValueError('Expected '+str(val or kind))
  a.pos+=1;return t
 def parse_top(a):
  e=a.parse_rel();t=a.peek()
  if t[0]=='ASSIGN':
   a.next();c=a.parse_rel()
   if e.tag!='sym':raise ValueError('Bad assign target')
   return Call('assign',(e,c))
  if t[0]=='STO':
   a.next();b=a.parse_primary()
   if b.tag!='sym':raise ValueError('Bad store target')
   return Call('assign',(b,e))
  return e
 def parse_rel(b):
  d=b.parse_add();a=[]
  while b.peek()[0]=='REL':a.append((b.next()[1],b.parse_add()))
  if not a:return d
  if len(a)==1:return Rel(a[0][0],d,a[0][1])
  c,e=[],d
  for g,f in a:c.append(Rel(g,e,f));e=f
  return Call('and',tuple(c))
 def parse_add(b):
  a=[b.parse_mul()]
  while b.peek()[0]=='OP' and b.peek()[1]in('+','-'):c=b.next()[1];r=b.parse_mul();a.append(r if c=='+' else mk_neg(r))
  return a[0]if len(a)==1 else mk_add(a)
 def parse_mul(a):
  b=[a.parse_unary()]
  while True:
   t=a.peek()
   if t==('OP','*'):a.next();b.append(a.parse_unary())
   elif t==('OP','/'):a.next();b.append(mk_pow(a.parse_unary(),NEG_ONE))
   elif t[0]in('ID','(','[')or(t[0]=='|' and a.in_abs==0):b.append(a.parse_pow())
   else:break
  return b[0]if len(b)==1 else mk_mul(b)
 def parse_unary(a):
  t=a.peek()
  if t==('OP','+'):a.next();return a.parse_unary()
  if t==('OP','-'):a.next();return mk_neg(a.parse_unary())
  return a.parse_pow()
 def parse_pow(a):
  b=a.parse_postfix()
  if a.peek()==('OP','^'):a.next();return mk_pow(b,a.parse_unary())
  return b
 def parse_postfix(a):
  e=a.parse_primary()
  while a.peek()==('OP','!'):a.next();e=eval_call_basic('fact',(e,),a.angle_mode)
  return e
 def _try_leibniz(a):
  e=a.pos
  if a.peek()!=('ID','d'):return None
  a.next();b=1
  if a.peek()==('OP','^'):
   a.next()
   if a.peek()[0]=='NUM' and a.peek()[1].tag=='int':b=a.next()[1].v
   else:a.pos=e;return None
  if a.peek()!=('OP','/'):a.pos=e;return None
  a.next();t=a.peek()
  if t[0]=='ID' and len(t[1])==2 and t[1][0]=='d' and t[1][1].isalpha():d=Sym(t[1][1]);a.next()
  elif t==('ID','d')and a.peek(1)[0]=='ID' and len(a.peek(1)[1])==1:a.next();d=Sym(a.next()[1])
  else:a.pos=e;return None
  if b>1:
   if a.peek()==('OP','^')and a.peek(1)[0]=='NUM' and a.peek(1)[1]==Int(b):a.next();a.next()
   else:a.pos=e;return None
  if a.peek()[0]in('(','['):f=')' if a.next()[0]=='(' else ']';c=a.parse_rel();a.expect(f)
  else:c=a.parse_mul()
  return Call('diff',(c,d)if b==1 else(c,d,Int(b)))
 def parse_primary(a):
  if a.peek()==('ID','d'):
   h=a._try_leibniz()
   if h is not None:return h
  t=a.peek()
  if t[0]=='NUM':a.next();return t[1]
  if t[0]=='STR':a.next();return Str(t[1])
  if t[0]=='(':a.next();e=a.parse_rel();a.expect(')');return e
  if t[0]=='|':a.next();a.in_abs+=1;e=a.parse_add();a.in_abs-=1;a.expect('|');return eval_call_basic('abs',(e,),a.angle_mode)
  if t[0]=='[':
   a.next();items=[]
   if a.peek()[0]!=']':
    items.append(a.parse_rel())
    while a.peek()[0]==',':
     a.next()
     if a.peek()[0]==']':break
     items.append(a.parse_rel())
   a.expect(']')
   if items and all(x.tag=='lst' for x in items):
    cols=len(items[0].items)
    if cols>0 and all(len(x.items)==cols for x in items):return Mat([x.items for x in items])
   return Lst(items)
  if t[0]=='ID':
   g=a.pos;b=a.next()[1]
   if a.peek()[0]=='PRIME':i=b+a.next()[1];return Call(i,a._parse_args())if a.peek()[0]=='(' else Sym(i)
   d=b.lower()
   if d=='pi':return PI
   if d in('oo','inf','infinity'):return OO
   if d=='ans':return Sym('Ans')
   if d=='undef':return UNDEF
   if d in('sin','cos','tan','csc','sec','cot','ln','log','sinh','cosh','tanh')and a.peek()==('OP','^'):
    j=a.pos;a.next()
    if a.peek()[0]=='(':a.next();f=a.parse_add();a.expect(')')
    elif a.peek()==('OP','-'):a.next();f=mk_neg(a.parse_primary())
    else:f=a.parse_primary()
    if a.peek()[0]=='(':
     c=a._parse_args()
     if len(c)==1 and f==NEG_ONE and d in('sin','cos','tan'):return eval_call_basic('a'+d,c,a.angle_mode)
     return mk_pow(eval_call_basic(d,c,a.angle_mode),f)
    a.pos=j
   if a.peek()[0]=='(' and _D(b,a.toks,g):return a._build_call(b,a._parse_args())
   if d in('sqrt','sin','cos','tan','csc','sec','cot','ln','log')and a.peek()[0]in('NUM','ID'):return a._build_call(d,(a.parse_pow(),))
   return Sym(b)
  raise ValueError('Unexpected token: '+str(t))
 def _parse_args(a):
  a.expect('(');b=[]
  if a.peek()[0]!=')':
   b.append(a._parse_arg())
   while a.peek()[0]==',':a.next();b.append(a._parse_arg())
  a.expect(')');return tuple(b)
 def _parse_arg(a):
  t=a.peek()
  if t[0]=='OP' and t[1]in('+','-')and a.peek(1)[0]in(')',','):return Str(a.next()[1])
  e=a.parse_rel()
  if a.peek()[0]=='STO':
   a.next();b=a.parse_rel()
   if a.peek()[0]=='OP' and a.peek()[1]in('+','-')and a.peek(1)[0]in(')',','):return Call('lim_target',(e,b,Str(a.next()[1])))
   return Call('lim_target',(e,b))
  if a.peek()[0]=='OP' and a.peek()[1]in('+','-')and a.peek(1)[0]in(')',','):return Call('sided',(e,Str(a.next()[1])))
  return e
 def _build_call(b,name,args):
  a=name.lower();a={'int':'integrate','lim':'limit','derive':'diff','log10':'log','factorial':'fact','series':'taylor','trn':'transpose'}.get(a,a)
  if a=='cbrt' and len(args)==1:return mk_pow(args[0],Rat(1,3))
  if name=='O':return Call('O',args)
  if a=='limit':args=_p(args)
  if name in('nCr','nPr'):return Call(name,args)
  return eval_call_basic(a,args,b.angle_mode)
def _G(d):
 if d.tag=='str':return Str('+')if d.text in('+','right','1')else(Str('-')if d.text in('-','left','-1')else d)
 if d.tag=='sym':return Str('+')if d.name in('right','plus')else(Str('-')if d.name in('left','minus')else d)
 if d.tag=='int':return Str('+')if d.v>0 else(Str('-')if d.v<0 else d)
 return d
def _p(b):
 if len(b)==2 and b[1].tag=='rel' and b[1].op=='=':
  a=b[1]
  if a.rhs.tag=='call' and a.rhs.name=='sided':return(b[0],a.lhs,a.rhs.args[0],a.rhs.args[1])
  return(b[0],a.lhs,a.rhs)
 if len(b)==2 and b[1].tag=='call' and b[1].name=='lim_target':return(b[0],)+b[1].args
 if len(b)==3 and b[1].tag=='rel' and b[1].op=='=':return(b[0],b[1].lhs,b[1].rhs,_G(b[2]))
 if len(b)==3 and b[2].tag=='call' and b[2].name=='sided':return(b[0],b[1],b[2].args[0],b[2].args[1])
 if len(b)==4:return(b[0],b[1],b[2],_G(b[3]))
 return b
def parse_expr_info(text,angle_mode='rad'):
 if not text or not text.strip():raise ValueError('Empty expression')
 b,a=_J(text)
 if not b:raise ValueError('Empty expression')
 p=_L(b,angle_mode);e=p.parse_top()
 if p.pos<p.n:raise ValueError('Unexpected trailing token: '+str(p.peek()))
 return e,a
def parse_expr(text,angle_mode='rad'):e,_=parse_expr_info(text,angle_mode);return e
def _q(e):
 if e.tag=='rat':return(-1,[Int(-e.p)],[Int(e.q)])if e.p<0 else(1,[Int(e.p)],[Int(e.q)])
 if e.tag=='pow' and is_exact_num(e.exp)and is_neg_num(e.exp):d=_num_neg(e.exp);return(1,[],[e.base if is_one(d)else Pow(e.base,d)])
 if e.tag=='mul':
  a,b,c=1,[],[]
  for f in e.factors:
   g=f.tag
   if g=='int':
    if f.v<0:a=-a
    if abs(f.v)!=1:b.append(Int(abs(f.v)))
   elif g=='rat':
    p=f.p
    if p<0:a,p=-a,-p
    if p!=1:b.append(Int(p))
    if f.q!=1:c.append(Int(f.q))
   elif g=='flt':
    if f.v<0:a=-a
    if abs(f.v)!=1.0:b.append(Flt(abs(f.v)))
   elif g=='pow' and is_exact_num(f.exp)and is_neg_num(f.exp):d=_num_neg(f.exp);c.append(f.base if is_one(d)else Pow(f.base,d))
   else:b.append(f)
  return(a,b,c)
 return(1,[e],[])
def _x(e):return is_neg_num(e)if is_num(e)else(e.tag=='mul' and is_num(e.factors[0])and is_neg_num(e.factors[0]))
def _j(a):
 if not a:return '1'
 b=[]
 for i,f in enumerate(a):
  s=('('+to_str(f)+')')if f.tag in('add','rel','rat')else to_str(f)
  if i>0:d=a[i-1];c=((d.tag=='int' and((f.tag=='sym' and len(f.name)==1)or(f.tag=='pow' and f.base.tag=='sym' and len(f.base.name)==1)))or(d.tag in('add','rel')and f.tag in('add','rel'))or(d.tag=='pow' and d.base.tag=='add' and(f.tag=='add' or(f.tag=='pow' and f.base.tag=='add'))));b.append(s if c else '*'+s)
  else:b.append(s)
 return ''.join(b)
def to_str(e,plus_c=False):s=_i(e);return s+' + C' if plus_c else s
def _i(e):
 t=e.tag
 if t=='int':return str(e.v)
 if t=='rat':return str(e.p)+'/'+str(e.q)
 if t=='flt':return _format_float(e.v,6)or str(e.v)
 if t=='sym':return e.name
 if t=='str':return e.text
 if t=='add':
  h=[_i(e.terms[0])]
  for x in e.terms[1:]:h.append((' - '+_i(mk_neg(x)))if _x(x)else(' + '+_i(x)))
  return ''.join(h)
 if t=='mul':
  k,b,f=_q(e);i='-' if k<0 else ''
  if not f:return i+_j(b)
  p=('('+_i(b[0])+')')if(len(b)==1 and b[0].tag=='add')else(_j(b)if b else '1')
  if len(f)==1:l=f[0];j=('('+_i(l)+')')if l.tag in('add','mul','rat')else _i(l)
  else:j='('+_j(f)+')'
  return i+p+'/'+j
 if t=='pow':
  if e.exp==HALF:return 'sqrt('+_i(e.base)+')'
  if is_exact_num(e.exp)and is_neg_num(e.exp):o=_num_neg(e.exp);d=e.base if is_one(o)else Pow(e.base,o);j=_i(d);return '1/'+(('('+j+')')if d.tag in('add','mul','rat')else j)
  m=_i(e.base)
  if e.base.tag in('add','mul','pow','rat')or is_neg_num(e.base):m='('+m+')'
  n=_i(e.exp)
  if e.exp.tag in('add','mul','pow','rat')or is_neg_num(e.exp):n='('+n+')'
  return m+'^'+n
 if t=='call':
  g,a=e.name,e.args
  if g=='logb' and len(a)==2:return 'log('+_i(a[0])+', '+_i(a[1])+')'
  if g=='abs' and len(a)==1:return '|'+_i(a[0])+'|'
  if g=='fact' and len(a)==1:s=_i(a[0]);return('('+s+')!')if a[0].tag in('add','mul','pow','rat')else s+'!'
  if g=='and':return ' and '.join(_i(x)for x in a)
  if g=='union':return ' U '.join(_i(x)for x in a)
  if g=='interval' and len(a)==4:q='[' if(a[2].tag=='int' and a[2].v==1)else '(';u=']' if(a[3].tag=='int' and a[3].v==1)else ')';return q+_i(a[0])+', '+_i(a[1])+u
  if g=='assign' and len(a)==2:return _i(a[0])+' := '+_i(a[1])
  return g+'('+', '.join(_i(x)for x in a)+')'
 if t=='rel':return _i(e.lhs)+' '+e.op+' '+_i(e.rhs)
 if t in('lst','vec'):return '['+', '.join(_i(x)for x in e.items)+']'
 if t=='set':return '{'+', '.join(_i(x)for x in e.items)+'}'
 if t=='mat':return '['+', '.join('['+', '.join(_i(c)for c in r)+']' for r in e.rows)+']'
 return str(e)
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
   b=eval_complex(e.base,h,angle_mode);i=eval_complex(e.exp,h,angle_mode)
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
    v=eval_complex(d[0],h,angle_mode);b=eval_complex(d[1],h,angle_mode)
    if v is None or b is None or isinstance(v,complex)or isinstance(b,complex):return None
    return None if(v<=0 or b<=0 or b==1.0)else math.log(v)/math.log(b)
  return None
 except Exception:return None
def approx_str(e,digits=6,angle_mode='rad'):
 if e.tag in('rel','lst','vec','set','mat','str')or e==UNDEF or is_inf(e):return None
 if e.tag=='int' and abs(e.v)>=10**300:
  f=exact_sci_parts(e.v,1)
  if f is not None:return f[0]+'e'+str(f[1])
  s=str(abs(e.v));m=(s[0]+'.'+s[1:digits]).rstrip('0').rstrip('.');return('-' if e.v<0 else '')+m+'e'+str(len(s)-1)
 v=eval_complex(e,None,angle_mode)
 if v is None:return None
 if isinstance(v,complex):
  d,c=v.real,v.imag
  if abs(c)<1e-12*max(1.0,abs(d)):return _format_float(d,digits)
  g,b=_format_float(d,digits),_format_float(abs(c),digits)
  if g is None or b is None:return None
  a=('' if b=='1' else b)+'i'
  if abs(d)<1e-12*max(1.0,abs(c)):return('-' if c<0 else '')+a
  return g+(' - ' if c<0 else ' + ')+a
 return _format_float(v,digits)
_I={'pi':'\u03c0','theta':'\u03b8','oo':'\u221e'};_N={'=':'=','<':'<','>':'>','<=':'\u2264','>=':'\u2265','!=':'\u2260'}
def _M(a):
 if a in _I:return('sym',_I[a])
 if a.endswith("'"):b=a.rstrip("'");return('row',[('sym',b),('sym','\u2032'*(len(a)-len(b)))])
 if '_' in a:
  p=a.split('_',1)
  if p[0]and p[1]:return('sub',('sym',p[0]),('num',p[1])if p[1].isdigit()else('sym',p[1]))
 return('sym',a)
def _n(a):
 if not a:return('num','1')
 if len(a)==1:f=a[0];return('paren',to_2d(f))if f.tag=='add' else to_2d(f)
 b=[]
 for i,f in enumerate(a):
  d=('paren',to_2d(f))if f.tag in('add','rel','rat')else to_2d(f)
  if i>0:
   c=a[i-1]
   if((is_num(c)and is_num(f))or(f.tag=='pow' and is_num(f.base)and f.exp!=HALF)or(c.tag=='pow' and is_num(c.base)and f.tag in('int','flt'))or(c.tag=='call' and f.tag=='call')):b.append(('op','\u00b7'))
  b.append(d)
 return('row',b)
def to_2d(e,plus_c=False):
 a=_f(e)
 if plus_c:return('row',(list(a[1])if a[0]=='row' else[a])+[('op','+'),('sym','C')])
 return a
def _f(e):
 t=e.tag
 if t=='int':return('row',[('op','\u2212'),('num',str(-e.v))])if e.v<0 else('num',str(e.v))
 if t=='rat':j=('frac',('num',str(abs(e.p))),('num',str(e.q)));return('row',[('op','\u2212'),j])if e.p<0 else j
 if t=='flt':s=_format_float(e.v,6)or str(e.v);return('row',[('op','\u2212'),('num',s[1:])])if s.startswith('-')else('num',s)
 if t=='sym':return _M(e.name)
 if t=='str':return('sym',e.text)
 if t=='add':
  b=[_f(e.terms[0])]
  for x in e.terms[1:]:
   if _x(x):b.extend([('op','\u2212'),_f(mk_neg(x))])
   else:b.extend([('op','+'),_f(x)])
  return('row',b)
 if t=='mul':
  k,f,h=_q(e)
  if not h:
   d=_n(f)
   if k<0:return('row',[('op','\u2212')]+(list(d[1])if d[0]=='row' else[d]))
   return d
  m=('num','1')if not f else(_f(f[0])if(len(f)==1 and f[0].tag=='add')else _n(f));n=_f(h[0])if(len(h)==1 and h[0].tag=='add')else _n(h);j=('frac',m,n);return('row',[('op','\u2212'),j])if k<0 else j
 if t=='pow':
  if e.exp==HALF:return('sqrt',_f(e.base),None)
  if e.exp.tag=='rat' and e.exp.p==1 and e.exp.q>=3:return('sqrt',_f(e.base),('num',str(e.exp.q)))
  if is_exact_num(e.exp)and is_neg_num(e.exp):w=_num_neg(e.exp);return('frac',('num','1'),_f(e.base if is_one(w)else Pow(e.base,w)))
  o=_f(e.base)
  if e.base.tag in('add','mul','pow','rat')or is_neg_num(e.base):o=('paren',o)
  return('pow',o,_f(e.exp))
 if t=='call':
  g,a=e.name,e.args
  if g=='abs' and len(a)==1:return('abs',_f(a[0]))
  if g=='logb' and len(a)==2:return('logb',_f(a[1]),_f(a[0]))
  if g=='integrate' and len(a)>=2:return('int',_f(a[0]),_f(a[1]),_f(a[2])if len(a)>=4 else None,_f(a[3])if len(a)>=4 else None)
  if g=='sum' and len(a)==4:return('sum',_f(a[0]),_f(a[1]),_f(a[2]),_f(a[3]))
  if g=='limit' and len(a)>=3:return('lim',_f(a[0]),_f(a[1]),_f(a[2]),a[3].text if(len(a)>=4 and a[3].tag=='str')else None)
  if g=='diff' and len(a)>=2:return('deriv',_f(a[0]),_f(a[1]),a[2].v if(len(a)>=3 and a[2].tag=='int')else 1)
  if g=='fact' and len(a)==1:p=('paren',_f(a[0]))if a[0].tag in('add','mul','pow','rat')else _f(a[0]);return('row',[p,('op','!')])
  if g in('and','union'):
   q=('op',' and ')if g=='and' else('op',' \u222a ');b=[]
   for i,x in enumerate(a):
    if i:b.append(q)
    b.append(_f(x))
   return('row',b)
  if g=='interval' and len(a)==4:u='[' if(a[2].tag=='int' and a[2].v==1)else '(';v=']' if(a[3].tag=='int' and a[3].v==1)else ')';return('row',[('op',u),_f(a[0]),('op',', '),_f(a[1]),('op',v)])
  if g=='assign' and len(a)==2:return('row',[_f(a[0]),('op',' := '),_f(a[1])])
  l=[]
  for i,x in enumerate(a):
   if i:l.append(('op',', '))
   l.append(_f(x))
  return('row',[('sym',g),('paren',l[0]if len(l)==1 else('row',l))])
 if t=='rel':return('row',[_f(e.lhs),('op',_N.get(e.op,e.op)),_f(e.rhs)])
 if t in('lst','vec','set'):
  u,v=('{','}')if t=='set' else('[',']');b=[('op',u)]
  for i,x in enumerate(e.items):
   if i:b.append(('op',', '))
   b.append(_f(x))
  b.append(('op',v));return('row',b)
 if t=='mat':return('mat',[[_f(c)for c in r]for r in e.rows])
 return('sym',str(e))
def _r_add(a,b):
 p,q=a[0]*b[1]+b[0]*a[1],a[1]*b[1]
 if p==0:return(0,1)
 g=igcd(p,q);return(p//g,q//g)
def _r_sub(a,b):return _r_add(a,(-b[0],b[1]))
def _r_mul(a,b):
 p=a[0]*b[0]
 if p==0:return(0,1)
 q=a[1]*b[1];g=igcd(p,q);return(p//g,q//g)
def _r_div(a,b):
 p,q=a[0]*b[1],a[1]*b[0]
 if q<0:p,q=-p,-q
 if p==0:return(0,1)
 g=igcd(p,q);return(p//g,q//g)
def poly1_add(a,b):
 e=dict(a)
 for d,c in b.items():
  f=_r_add(e[d],c)if d in e else c
  if f[0]==0:e.pop(d,None)
  else:e[d]=f
 return e
def poly1_sub(a,b):return poly1_add(a,{d:(-c[0],c[1])for d,c in b.items()})
def poly1_mul(a,b):
 if not a or not b:return{}
 c={}
 for f,g in a.items():
  for h,i in b.items():
   d=f+h;p=_r_mul(g,i);e=_r_add(c[d],p)if d in c else p
   if e[0]==0:c.pop(d,None)
   else:c[d]=e
 return c
def poly1_deg(p):return max(p.keys())if p else-1
def poly1_divmod(a,b):
 if not b:raise ZeroDivisionError('poly division by zero')
 d,e,f=dict(a),{},poly1_deg(b);l=b[f]
 while d and poly1_deg(d)>=f:
  h=poly1_deg(d);i=h-f;c=_r_div(d[h],l);e[i]=c
  for k,m in b.items():
   g=k+i;j=_r_sub(d.get(g,(0,1)),_r_mul(c,m))
   if j[0]==0:d.pop(g,None)
   else:d[g]=j
 return e,d
def poly1_gcd(a,b):
 while b:_,r=poly1_divmod(a,b);a,b=b,r
 if not a:return{}
 la=a[poly1_deg(a)];return{d:_r_div(c,la)for d,c in a.items()}
def expr_to_poly_1var(e,var_name):
 t=e.tag
 if t=='int':return{0:(e.v,1)}if e.v else{}
 if t=='rat':return{0:(e.p,e.q)}if e.p else{}
 if t=='sym':return{1:(1,1)}if e.name==var_name else None
 if t=='add':
  a={}
  for x in e.terms:
   c=expr_to_poly_1var(x,var_name)
   if c is None:return None
   a=poly1_add(a,c)
  return a
 if t=='mul':
  a={0:(1,1)}
  for f in e.factors:
   d=expr_to_poly_1var(f,var_name)
   if d is None:return None
   a=poly1_mul(a,d)
  return a
 if t=='pow' and e.exp.tag=='int' and 0<=e.exp.v<=40:
  g=expr_to_poly_1var(e.base,var_name)
  if g is None:return None
  a,b,k={0:(1,1)},g,e.exp.v
  while k:
   if k&1:a=poly1_mul(a,b)
   k>>=1
   if k:b=poly1_mul(b,b)
  return a
 return None
def poly1_to_expr(p,var_name):
 if not p:return ZERO
 x=Sym(var_name);a=[]
 for d in sorted(p.keys(),reverse=True):
  c=mk_rat(*p[d])
  if d==0:a.append(c)
  elif d==1:a.append(x if is_one(c)else mk_mul((c,x)))
  else:b=Pow(x,Int(d));a.append(b if is_one(c)else mk_mul((c,b)))
 return a[0]if len(a)==1 else mk_add(a)
def _monom_mul(m1,m2):
 d=dict(m1)
 for k,v in m2:d[k]=d.get(k,0)+v
 return tuple(sorted((k,v)for k,v in d.items()if v))
def mpoly_add(a,b):
 d=dict(a)
 for m,c in b.items():
  e=_r_add(d[m],c)if m in d else c
  if e[0]==0:d.pop(m,None)
  else:d[m]=e
 return d
def mpoly_mul(a,b):
 if not a or not b:return{}
 c={}
 for e,f in a.items():
  for g,h in b.items():
   m=_monom_mul(e,g);p=_r_mul(f,h);d=_r_add(c[m],p)if m in c else p
   if d[0]==0:c.pop(m,None)
   else:c[m]=d
 return c
def expr_to_mpoly(e):
 t=e.tag
 if t=='int':return{():(e.v,1)}if e.v else{}
 if t=='rat':return{():(e.p,e.q)}if e.p else{}
 if t=='sym':return None if e.name in CONST_NAMES else{((e.name,1),):(1,1)}
 if t=='add':
  a={}
  for x in e.terms:
   c=expr_to_mpoly(x)
   if c is None:return None
   a=mpoly_add(a,c)
  return a
 if t=='mul':
  a={():(1,1)}
  for f in e.factors:
   d=expr_to_mpoly(f)
   if d is None:return None
   a=mpoly_mul(a,d)
  return a
 if t=='pow' and e.exp.tag=='int' and 0<=e.exp.v<=20:
  g=expr_to_mpoly(e.base)
  if g is None:return None
  a,b,k={():(1,1)},g,e.exp.v
  while k:
   if k&1:a=mpoly_mul(a,b)
   k>>=1
   if k:b=mpoly_mul(b,b)
  return a
 return None
def mpoly_to_expr(mp):
 if not mp:return ZERO
 a=[]
 for m,d in sorted(mp.items(),key=lambda it:(-sum(e for _,e in it[0]),tuple((v,-e)for v,e in it[0]))):
  c=mk_rat(*d);b=[]if(is_one(c)and m)else[c]
  for v,e in m:b.append(Sym(v)if e==1 else Pow(Sym(v),Int(e)))
  a.append(b[0]if len(b)==1 else mk_mul(b))
 return a[0]if len(a)==1 else mk_add(a)
def eval_num_ast(expr_or_text,var_map=None,env=None,angle_mode="rad"):
 if isinstance(expr_or_text,(int,float)):v=float(expr_or_text);return None if(math.isnan(v)or math.isinf(v))else v
 if isinstance(expr_or_text,str):
  try:e=parse_expr(expr_or_text,angle_mode)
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
     c=eval_complex(parse_expr(a,angle_mode),b,angle_mode)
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

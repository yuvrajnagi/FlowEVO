import fecore as _fc;from fecore import(Int,Rat,Flt,Sym,Call,Rel,Mat,Lst,Str,ZERO,NEG_ONE,HALF,PI,E,OO,UNDEF,mk_rat,mk_neg,mk_pow,mk_mul,mk_add,eval_call_basic);_q=(' sin cos tan csc sec cot asin acos atan arcsin arccos arctan sinh cosh tanh asinh acosh atanh ln log logb log10 exp sqrt cbrt abs sign floor ceil fact factorial diff derive integrate int limit lim sum product taylor series maclaurin riemann factor expand simplify partfrac combine normal ratnormal solve csolve fsolve linsolve nsolve quo rem gcd lcm igcd ilcm ifactor complete_square csquare approx evalf exact det inv transpose trn rref trace dot cross norm proj angle grad div curl laplacian desolve dsolve ode ode2 ivp analyze area volume arclen surfarea avgval converges conv taylor_sigma series_test roc ioc seq line2p lines plane tanline curvature dblint mean median stdev variance five_num linreg quadreg expreg powreg lnreg normalpdf normalcdf invnorm tcdf invt ttest tint chi2cdf binompdf binomcdf poissonpdf poissoncdf nCr nPr comb perm O interval union min max re im conj arg ');_n=' ln log logb abs fact floor ceil sin cos tan csc sec cot asin acos atan arcsin arccos arctan sinh cosh tanh ';_p=(' pi oo inf infinity theta Ans ans undef nan true false left right mid midpoint trap trapezoid simpson lin quad exp pow ln rad deg and or diverges converges dne ')
def _d(w):return((' '+w+' ')in _q)or(w in _fc._EXTRA_FUNCS)
def _m(w):return(' '+w+' ')in _p
_i={'\u2212':'-','\u2013':'-','\u00d7':'*','\u00b7':'*','\u2217':'*','\u00f7':'/','\u03c0':' pi ','\u221e':' oo ','\u03b8':' theta ','\u221a':' sqrt ','\u2264':'<=','\u2265':'>=','\u2260':'!=','\u2192':'->','\u2032':"'",'\u2033':"''",'\u222b':' integrate ','\u2211':' sum ','\u00b2':'^2','\u00b3':'^3','\u2074':'^4','\u2075':'^5','\u2076':'^6','\u2077':'^7','\u2078':'^8','\u2079':'^9','\u2070':'^0','\u00b9':'^1'}
def register_func_name(name):_fc._EXTRA_FUNCS.add(name)
def _f(a):
 b=[];i,n=0,len(a)
 while i<n:
  c=a[i]
  if c=='\u207b' and i+1<n and a[i+1]=='\u00b9':b.append('^(-1)');i+=2;continue
  b.append(_i.get(c,c));i+=1
 return ''.join(b)
def _b(s):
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
def _j(h):
 s=_f(h);a,i,n,b=[],0,len(s),False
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
   o,l=_b(s[i:j])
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
   if(len(w)==1 or _d(w)or _d(m)or _m(w)or _m(m)or '_' in w or any(c.isdigit()for c in w)):a.append(('ID',w));i=j;continue
   if len(w)==2 and w[0]=='d' and len(a)>=2 and a[-1]==('OP','/')and a[-2]==('ID','d'):a.append(('ID',w));i=j;continue
   if f:
    g=False
    for p in range(1,len(w)):
     if _d(w[p:])or _d(w[p:].lower()):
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
def _c(a,b,d):
 if _d(a)or _d(a.lower()):return True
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
class _o:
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
   if a.peek()[0]=='(' and _c(b,a.toks,g):return a._build_call(b,a._parse_args())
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
  if a=='exp' and len(args)==1:return mk_pow(E,args[0])
  if a=='sqrt' and len(args)==1:return mk_pow(args[0],HALF)
  if a=='cbrt' and len(args)==1:return mk_pow(args[0],Rat(1,3))
  if name=='O':return Call('O',args)
  if a=='limit':args=_a(args)
  if name in('nCr','nPr'):return Call(name,args)
  if(' '+a+' ')not in _n:return Call(a,args)
  return eval_call_basic(a,args,b.angle_mode)
def _g(d):
 if d.tag=='str':return Str('+')if d.text in('+','right','1')else(Str('-')if d.text in('-','left','-1')else d)
 if d.tag=='sym':return Str('+')if d.name in('right','plus')else(Str('-')if d.name in('left','minus')else d)
 if d.tag=='int':return Str('+')if d.v>0 else(Str('-')if d.v<0 else d)
 return d
def _a(b):
 if len(b)==2 and b[1].tag=='rel' and b[1].op=='=':
  a=b[1]
  if a.rhs.tag=='call' and a.rhs.name=='sided':return(b[0],a.lhs,a.rhs.args[0],a.rhs.args[1])
  return(b[0],a.lhs,a.rhs)
 if len(b)==2 and b[1].tag=='call' and b[1].name=='lim_target':return(b[0],)+b[1].args
 if len(b)==3 and b[1].tag=='rel' and b[1].op=='=':return(b[0],b[1].lhs,b[1].rhs,_g(b[2]))
 if len(b)==3 and b[2].tag=='call' and b[2].name=='sided':return(b[0],b[1],b[2].args[0],b[2].args[1])
 if len(b)==4:return(b[0],b[1],b[2],_g(b[3]))
 return b
def parse_expr_info(text,angle_mode='rad'):
 if not text or not text.strip():raise ValueError('Empty expression')
 b,a=_j(text)
 if not b:raise ValueError('Empty expression')
 p=_o(b,angle_mode);e=p.parse_top()
 if p.pos<p.n:raise ValueError('Unexpected trailing token: '+str(p.peek()))
 return e,a
def parse_expr(text,angle_mode='rad'):e,_=parse_expr_info(text,angle_mode);return e
def to_str(e,plus_c=False):import fefmt;return fefmt.to_str(e,plus_c)
def approx_str(e,digits=6,angle_mode='rad'):import fefmt;return fefmt.approx_str(e,digits,angle_mode)
def to_2d(e,plus_c=False):import fefmt;return fefmt.to_2d(e,plus_c)
def exact_sci_parts(num,den=1):import fefmt;return fefmt.exact_sci_parts(num,den)
def eval_complex(e,var_map=None,angle_mode='rad'):import febase;return febase.eval_complex(e,var_map,angle_mode)
def eval_num_ast(expr_or_text,var_map=None,env=None,angle_mode='rad'):import febase;return febase.eval_num_ast(expr_or_text,var_map,env,angle_mode)
def expr_to_poly_1var(e,v):import fesimp;return fesimp.expr_to_poly_1var(e,v)
def poly1_deg(p):import fesimp;return fesimp.poly1_deg(p)
def poly1_divmod(a,b):import fesimp;return fesimp.poly1_divmod(a,b)
def poly1_gcd(a,b):import fesimp;return fesimp.poly1_gcd(a,b)
def poly1_to_expr(p,v):import fesimp;return fesimp.poly1_to_expr(p,v)

_j=("int|integrate(f, x) - Antiderivative  e.g. int(x*sin(x), x)\n" "defint|integrate(f, x, a, b) - Definite integral  e.g. int(x^2, x, 0, 3)\n" "integrate|integrate(f, x[, a, b]) - Integral  e.g. integrate(x*sin(x), x)\n" "deriv|diff(f, x) - Derivative w.r.t. x  e.g. diff(sin(x^2), x)\n" "diff|diff(f, x[, n]) - Derivative  e.g. diff(x^3, x)\n" "limit|limit(f, x, a) - Limit as x->a  e.g. limit(sin(x)/x, x, 0)\n" "lim|limit(f, x, a) - Limit as x->a  e.g. limit(sin(x)/x, x, 0)\n" "sum|sum(f, n, a, b) - Summation  e.g. sum(1/n^2, n, 1, oo)\n" "logb|log(x, b) - Log base b  e.g. log(8, 2) = 3\n" "log|log(x[, b]) - Base-10 or base-b log  e.g. log(100) = 2\n" "ln|ln(x) - Natural logarithm  e.g. ln(e^3) = 3\n" "sqrt|sqrt(x) - Square root  e.g. sqrt(x^2+1)\n" "nthroot|nth root of x  e.g. cube root of 8 = 2\n" "abs|abs(x) - Absolute value  e.g. abs(x-3)\n" "frac|a/b - Fraction  (up/down moves between num & den)\n" "pow|a^b - Power  (right exits exponent)\n" "mat2|2x2 Matrix  (arrows move between cells)\n" "factor|factor(expr) - Factor polynomial  e.g. factor(x^2-5x+6)\n" "expand|expand(expr) - Expand product  e.g. expand((x+1)^3)\n" "simplify|simplify(expr) - Simplify expression\n" "solve|solve(eq, x) - Solve equation  e.g. solve(x^2-4=0, x)\n" "csolve|csolve(eq, x) - Complex solutions  e.g. csolve(x^2+9=0, x)\n" "partfrac|partfrac(expr, x) - Partial fractions  e.g. partfrac(1/(x^2-1), x)\n" "quo|quo(p, q, x) - Polynomial quotient  e.g. quo(x^3-1, x-1, x)\n" "rem|rem(p, q, x) - Polynomial remainder  e.g. rem(x^3+2, x-1, x)\n" "taylor|taylor(f, x, a, n) - Taylor polynomial  e.g. taylor(sin(x), x, 0, 5)\n" "series|series(f, x, a, n) - Power series with O(x^n)\n" "riemann|riemann(f, x, a, b, n) - Riemann sum\n" "analyze|analyze(f) - Full curve analysis  e.g. analyze(x^3-3x)\n" "desolve|desolve(ode, x, y) - Diff. equation  e.g. desolve(y''+4y=0, x, y)\n" "sin|sin(x) - Sine  e.g. sin(pi/6) = 1/2\n" "cos|cos(x) - Cosine  e.g. cos(pi/3) = 1/2\n" "tan|tan(x) - Tangent  e.g. tan(pi/4) = 1\n" "arcsin|arcsin(x) - Inverse sine  e.g. arcsin(1/2) = pi/6\n" "arccos|arccos(x) - Inverse cosine  e.g. arccos(0.5)\n" "arctan|arctan(x) - Inverse tangent  e.g. arctan(1) = pi/4\n" "asin|asin(x) - Inverse sine\n" "acos|acos(x) - Inverse cosine\n" "atan|atan(x) - Inverse tangent\n" "csc|csc(x) - Cosecant 1/sin(x)\n" "sec|sec(x) - Secant 1/cos(x)\n" "cot|cot(x) - Cotangent 1/tan(x)\n" "exp|exp(x) - Exponential e^x\n" "grad|grad(f, [x,y]) - Gradient vector\n" "dot|dot(u, v) - Dot product\n" "cross|cross(u, v) - Cross product\n" "complete_square|complete_square(expr, x) - Complete the square\n")
def _J(key,prefix=False):
 if not key:return None
 k=str(key).lower();b=_j.find("\n"+k+"|")
 if b>=0:s=b+len(k)+2;e=_j.find("\n",s);return _j[s:e]if e>=0 else _j[s:]
 if _j.startswith(k+"|"):s=len(k)+1;e=_j.find("\n",s);return _j[s:e]if e>=0 else _j[s:]
 if prefix and len(k)>=2:
  p=0;n=len(_j)
  while p<n:
   e=_j.find("\n",p)
   if e<0:e=n
   a=_j.find("|",p,e)
   if a>p and _j[p:a].startswith(k):return _j[a+1:e]
   p=e+1
 return None
def lookup_hint(text):
 s=str(text or "").strip()
 if not s:return None
 d,a=0,None
 for j in range(len(s)-1,-1,-1):
  c=s[j]
  if c==")":d+=1
  elif c=="(":
   if d>0:d-=1
   else:
    k=j-1
    while k>=0 and(s[k].isalnum()or s[k]=="_"):k-=1
    a=s[k+1:j].lower();break
 if not a:
  k=len(s)-1
  while k>=0 and(s[k].isalnum()or s[k]=="_"):k-=1
  a=s[k+1:].lower()
 if not a or len(a)<2:return None
 return _J(a,prefix=True)
_O={'factor':(('expr',),None),'expand':(('expr',),None),'simplify':(('expr',),None),'analyze':(('f',),None),'solve':(('eq','var'),(None,'x')),'csolve':(('eq','var'),(None,'x')),'partfrac':(('expr','var'),(None,'x')),'quo':(('p','q','var'),(None,None,'x')),'rem':(('p','q','var'),(None,None,'x')),'taylor':(('f','var','a','deg'),(None,'x','0','5')),'riemann':(('f','var','a','b','n'),(None,'x','0','1','4')),'desolve':(('ode','x','y'),(None,'x','y')),'complete_square':(('expr','x'),(None,'x')),'dot':(('u','v'),None),'cross':(('u','v'),None),'grad':(('f','vars'),(None,'[x,y]'))};_Q=' sin cos tan csc sec cot arcsin arccos arctan asin acos atan sinh cosh tanh ln log exp '
def _D(a):
 if a in _O:b,c=_O[a];return(a,b,c)
 if a and(' '+a+' ')in _Q:return(a,('x',),None)
 return None
_q=('pi','oo','theta','Ans','inf');_L=('+','-','*','/','=','<','>','<=','>=','!=','->','=>',':=',',',';')
def _y(a):return len(a)==1 and(('a'<=a<='z')or('A'<=a<='Z'))
def _B(a):return len(a)==1 and('0'<=a<='9')
def _n(s):
 if not s:return True
 if s[0]=='-' and len(s)>1:return False
 d=0
 for i in range(len(s)):
  c=s[i]
  if c in '([{':d+=1
  elif c in ')]}':d-=1
  elif d==0 and c in '+-*/=<> ,;':return False
 return True
def _H(s):
 if not s:return True
 if not _n(s):return False
 d=0
 for c in s:
  if c in '([{':d+=1
  elif c in ')]}':d-=1
  elif d==0 and c=='^':return False
 return True
def _I(a,b):
 if not a or not b:return False
 if a in _q:
  c=b[0]
  if _y(c)or _B(c):return True
 return False
class Slot:
 __slots__=('label','items','parent','slot_idx','default_val')
 def __init__(a,label='',items=None,parent=None,slot_idx=0,default_val=''):
  a.label=label;a.items=list(items)if items else[];a.parent=parent;a.slot_idx=slot_idx;a.default_val=default_val
  for b in a.items:
   if isinstance(b,Node):b.parent_slot=a
 def is_empty(a):return len(a.items)==0
 def is_blank_or_default(a):
  if not a.items:return True
  if a.default_val and a.to_expr_str()==a.default_val:return True
  return False
 def to_expr_str(c):
  b=[];a=None
  for d in c.items:
   if isinstance(d,Node):
    s=d.to_expr_str()
    if a and _I(a,s):b.append('*')
    b.append(s);a=None
   else:
    if a and _I(a,d):b.append('*')
    b.append(d);a=d
  return ''.join(b)
 def to_2d_spec(a,active_slot,caret_pos,show_caret):
  c=(a is active_slot);b=[];n=len(a.items);i=0
  while i<=n:
   if c and show_caret and i==caret_pos:b.append(('caret',))
   if i==n:break
   d=a.items[i]
   if isinstance(d,Node):b.append(d.to_2d_spec(active_slot,caret_pos,show_caret));i+=1
   elif isinstance(d,str)and _B(d):
    j=i;e=[]
    while j<n and isinstance(a.items[j],str):
     if c and show_caret and j==caret_pos and j>i:break
     g=a.items[j]
     if _B(g)or g=='.':e.append(g);j+=1
     else:break
    b.append(('num',''.join(e)));i=j
   elif isinstance(d,str)and d in _L:b.append(('op',d));i+=1
   elif isinstance(d,str)and d in('(',')','[',']','{','}'):b.append(('op',d));i+=1
   elif isinstance(d,str)and d in _q:b.append(('sym',d));i+=1
   elif isinstance(d,str)and _y(d):
    j=i;e=[]
    while j<n and isinstance(a.items[j],str)and _y(a.items[j]):
     if c and show_caret and j==caret_pos and j>i:break
     e.append(a.items[j]);j+=1
    f=''.join(e)
    if len(f)>=2 and _J(f)is not None:b.append(('sym',f));i=j
    else:b.append(('sym',d));i+=1
   else:b.append(('sym',str(d)));i+=1
  if len(b)==1:return b[0]
  return('row',b)
class Node:
 __slots__=('kind','slots','meta','parent_slot')
 def __init__(a,kind,slots,meta=None,parent_slot=None):
  a.kind=kind;a.slots=slots;a.meta=meta if meta is not None else{};a.parent_slot=parent_slot
  for b in range(len(slots)):slots[b].parent=a;slots[b].slot_idx=b
 def all_blank_or_default(a):
  for s in a.slots:
   if not s.is_blank_or_default():return False
  return True
 def _slot_box(c,idx,active_slot,caret_pos,show_caret):
  d=c.slots[idx];a=d.to_2d_spec(active_slot,caret_pos,show_caret);b=(d is active_slot)and show_caret
  if d.is_empty():return('box',d.label,a,b)
  return a
 def to_expr_str(self):
  k=self.kind;a=[s.to_expr_str()for s in self.slots]
  if k=='frac':n=a[0]if _n(a[0])else '('+a[0]+')';d=a[1]if _n(a[1])else '('+a[1]+')';return n+'/'+d
  if k=='pow':b=a[0]if _H(a[0])else '('+a[0]+')';e=a[1]if _n(a[1])else '('+a[1]+')';return b+'^'+e
  if k=='sub':j=a[1]if _n(a[1])else '('+a[1]+')';return a[0]+'_'+j
  if k=='sqrt':return 'sqrt('+a[0]+')'
  if k=='nthroot':c=a[0]or '2';f=a[1];r=f if _H(f)else '('+f+')';i=c if _n(c)else '('+c+')';return r+'^(1/'+i+')'
  if k=='abs':return 'abs('+a[0]+')'
  if k=='int':v=a[1]or 'x';return 'integrate('+a[0]+','+v+')'
  if k=='defint':v=a[3]or 'x';return 'integrate('+a[2]+','+v+','+a[0]+','+a[1]+')'
  if k=='deriv':
   v=a[0]or 'x';g=self.meta.get('order',1)
   if g and g>1:return 'diff('+a[1]+','+v+','+str(g)+')'
   return 'diff('+a[1]+','+v+')'
  if k=='limit':
   v=a[0]or 'x';h=a[1]
   if len(h)>=2 and h[-1]in('+','-')and h[:-1]not in('','+','-'):return 'limit('+a[2]+','+v+','+h[:-1]+',"'+h[-1]+'")'
   return 'limit('+a[2]+','+v+','+h+')'
  if k=='sum':v=a[0]or 'n';return 'sum('+a[3]+','+v+','+a[1]+','+a[2]+')'
  if k=='logb':return 'log('+a[1]+','+a[0]+')'
  if k=='mat2':return '[['+a[0]+','+a[1]+'],['+a[2]+','+a[3]+']]'
  if k=='call':l=self.meta.get('name','f');return l+'('+','.join(a)+')'
  return ''.join(a)
 def to_2d_spec(self,active_slot,caret_pos,show_caret):
  k=self.kind;b=lambda idx:self._slot_box(idx,active_slot,caret_pos,show_caret)
  if k=='frac':return('frac',b(0),b(1))
  if k=='pow':return('pow',b(0),b(1))
  if k=='sub':return('sub',b(0),b(1))
  if k=='sqrt':return('sqrt',b(0),None)
  if k=='nthroot':return('sqrt',b(1),b(0))
  if k=='abs':return('abs',b(0))
  if k=='int':return('int',b(0),b(1),None,None)
  if k=='defint':return('int',b(2),b(3),b(0),b(1))
  if k=='deriv':return('deriv',b(1),b(0),self.meta.get('order',1))
  if k=='limit':return('lim',b(2),b(0),b(1),None)
  if k=='sum':return('sum',b(3),b(0),b(1),b(2))
  if k=='logb':return('logb',b(0),b(1))
  if k=='mat2':return('mat',[[b(0),b(1)],[b(2),b(3)]])
  if k=='call':
   d=self.meta.get('name','f');a=[]
   for i in range(len(self.slots)):
    if i>0:a.append(('op',','))
    a.append(b(i))
   c=a[0]if len(a)==1 else('row',a);return('row',[('sym',d),('paren',c)])
  return('row',[b(i)for i in range(len(self.slots))])
def _i(a):
 if a=='frac':return Node('frac',[Slot('num'),Slot('den')]),0
 if a=='pow':return Node('pow',[Slot('base'),Slot('exp')]),0
 if a=='sub':return Node('sub',[Slot('a'),Slot('n')]),0
 if a=='sqrt':return Node('sqrt',[Slot('x')]),0
 if a=='nthroot':return Node('nthroot',[Slot('n'),Slot('x')]),0
 if a=='abs':return Node('abs',[Slot('x')]),0
 if a=='int':return Node('int',[Slot('f'),Slot('x',['x'],default_val='x')]),0
 if a=='defint':return Node('defint',[Slot('a'),Slot('b'),Slot('f'),Slot('x',['x'],default_val='x')]),0
 if a=='deriv':return Node('deriv',[Slot('x',['x'],default_val='x'),Slot('f')],{'order':1}),1
 if a=='limit':return Node('limit',[Slot('x',['x'],default_val='x'),Slot('a'),Slot('f')]),2
 if a=='sum':return Node('sum',[Slot('n',['n'],default_val='n'),Slot('a'),Slot('b'),Slot('f')]),1
 if a=='logb':return Node('logb',[Slot('b'),Slot('x')]),0
 if a=='mat2':return Node('mat2',[Slot('a'),Slot('b'),Slot('c'),Slot('d')]),0
 g=_D(a)
 if g is not None:
  h,d,b=g;e=[]
  for i in range(len(d)):f=b[i]if(b and b[i]is not None)else '';c=list(f)if f else[];e.append(Slot(d[i],c,default_val=f))
  return Node('call',e,{'name':h}),0
 return Node('call',[Slot('x')],{'name':str(a)}),0
def _x(s):
 d=[];a=0;b=0
 for i in range(len(s)):
  c=s[i]
  if c in '([{':a+=1
  elif c in ')]}':
   if a>0:a-=1
  elif c==',' and a==0:d.append(s[b:i].strip());b=i+1
 d.append(s[b:].strip());return d
def _p(s,i):
 b=s[i];c=')' if b=='(' else(']' if b=='[' else '}');a=0
 for j in range(i,len(s)):
  if s[j]==b:a+=1
  elif s[j]==c:
   a-=1
   if a==0:return j
 return-1
def _K(s):
 s=s.strip()
 while len(s)>=2 and s[0]=='(' and _p(s,0)==len(s)-1:s=s[1:-1].strip()
 return s
def _f(a,o):
 s=o.strip()
 if not s:return
 n=len(s)
 if s.startswith('[[')and s.endswith(']]')and _p(s,0)==n-1:
  l=s[1:-1].strip();row_strs=_x(l)
  if len(row_strs)==2 and all(r.startswith('[')and r.endswith(']')for r in row_strs):
   q=_x(row_strs[0][1:-1]);t=_x(row_strs[1][1:-1])
   if len(q)==2 and len(t)==2:e,_=_i('mat2');_f(e.slots[0],q[0]);_f(e.slots[1],q[1]);_f(e.slots[2],t[0]);_f(e.slots[3],t[1]);e.parent_slot=a;a.items.append(e);return
 i=0
 while i<n:
  c=s[i]
  if c==' ':i+=1;continue
  if i+1<n and s[i:i+2]in('<=','>=','!=','->','=>',':='):a.items.append(s[i:i+2]);i+=2;continue
  if c=='\u2212':a.items.append('-');i+=1;continue
  if c=='\u03c0':a.items.append('pi');i+=1;continue
  if c=='\u221e':a.items.append('oo');i+=1;continue
  if c=='\u03b8':a.items.append('theta');i+=1;continue
  if c=='/':
   f,_=_G(a,len(a.items));j=i+1
   while j<n and s[j]==' ':j+=1
   h,b=_M(s,j);e=Node('frac',[Slot('num',f),Slot('den')],parent_slot=a);_f(e.slots[1],_K(h));a.items.append(e);i=b;continue
  if c=='^':
   d,_=_s(a,len(a.items));j=i+1
   while j<n and s[j]==' ':j+=1
   k,b=_M(s,j);e=Node('pow',[Slot('base',d),Slot('exp')],parent_slot=a);_f(e.slots[1],_K(k));a.items.append(e);i=b;continue
  if _y(c):
   j=i
   while j<n and(_y(s[j])or _B(s[j])or s[j]=='_'):j+=1
   g=s[i:j]
   if j<n and s[j]=='(':
    m=_p(s,j)
    if m>j:
     p=_x(s[j+1:m]);e=_N(g,p)
     if e is not None:e.parent_slot=a;a.items.append(e);i=m+1;continue
   if g in _q:a.items.append(g)
   else:
    for u in g:a.items.append(u)
   i=j;continue
  a.items.append(c);i+=1
def _M(s,i):
 n=len(s)
 if i>=n:return '',i
 if s[i]=='(':
  a=_p(s,i)
  if a>i:return s[i:a+1],a+1
 j=i
 if s[j]=='-':j+=1
 while j<n:
  c=s[j]
  if c in '([{':
   a=_p(s,j)
   if a>j:j=a+1;continue
   break
  if c in '+-*/=<> ,;)]}':break
  j+=1
 return s[i:j],j
def _N(f,args):
 c=f.lower()
 if c=='sqrt' and len(args)==1:a,_=_i('sqrt');_f(a.slots[0],args[0]);return a
 if c=='abs' and len(args)==1:a,_=_i('abs');_f(a.slots[0],args[0]);return a
 if c in('integrate','int'):
  if len(args)==2:a,_=_i('int');a.slots[1].items=[];_f(a.slots[0],args[0]);_f(a.slots[1],args[1]or 'x');return a
  if len(args)==4:a,_=_i('defint');a.slots[3].items=[];_f(a.slots[2],args[0]);_f(a.slots[3],args[1]or 'x');_f(a.slots[0],args[2]);_f(a.slots[1],args[3]);return a
 if c=='diff' and len(args)in(2,3):
  a,_=_i('deriv');a.slots[0].items=[];_f(a.slots[1],args[0]);_f(a.slots[0],args[1]or 'x')
  if len(args)==3 and args[2].isdigit():a.meta['order']=int(args[2])
  return a
 if c in('limit','lim')and len(args)>=3:
  a,_=_i('limit');a.slots[0].items=[];_f(a.slots[2],args[0]);_f(a.slots[0],args[1]or 'x');g=args[2]
  if len(args)>=4:
   d=args[3].strip().strip('"').strip("'")
   if d in('+','-'):g=g+d
  _f(a.slots[1],g);return a
 if c=='sum' and len(args)==4:a,_=_i('sum');a.slots[0].items=[];_f(a.slots[3],args[0]);_f(a.slots[0],args[1]or 'n');_f(a.slots[1],args[2]);_f(a.slots[2],args[3]);return a
 if c in('log','logb')and len(args)==2:a,_=_i('logb');_f(a.slots[1],args[0]);_f(a.slots[0],args[1]);return a
 j=_D(c);e=j[1]if j is not None else tuple('arg' for _ in args);b=[]
 for h in range(len(args)):i=e[h]if h<len(e)else 'arg';k=Slot(i);_f(k,args[h]);b.append(k)
 if not b:b.append(Slot('x'))
 return Node('call',b,{'name':f})
def _G(e,f):
 if f<=0:return[],0
 i=f-1
 while i>=0:
  h=e.items[i]
  if isinstance(h,Node):i-=1;continue
  if h in(')',']','}'):
   l='(' if h==')' else('[' if h==']' else '{');b=1;j=i-1
   while j>=0 and b>0:
    if e.items[j]==h:b+=1
    elif e.items[j]==l:b-=1
    j-=1
   if b==0:i=j;continue
   break
  if h in _L or h in('(','[','{'):break
  i-=1
 d=i+1
 if d>=f:return[],0
 a=e.items[d:f];g=f-d;del e.items[d:f]
 if len(a)>=2 and a[0]=='(' and a[-1]==')':
  b=0;c=True
  for k in range(len(a)-1):
   if a[k]=='(':b+=1
   elif a[k]==')':
    b-=1
    if b==0:c=False;break
  if c:a=a[1:-1]
 return a,g
def _s(a,c):
 if c<=0:return[],0
 b=a.items[c-1]
 if isinstance(b,Node):return[a.items.pop(c-1)],1
 if b in(')',']','}'):
  h='(' if b==')' else('[' if b==']' else '{');e=1;j=c-2
  while j>=0 and e>0:
   if a.items[j]==b:e+=1
   elif a.items[j]==h:e-=1
   j-=1
  if e==0:f=j+1;g=a.items[f:c];d=c-f;del a.items[f:c];return g,d
 if b in _q:return[a.items.pop(c-1)],1
 if isinstance(b,str)and(_B(b)or b=='.'):
  j=c-1
  while j>0 and isinstance(a.items[j-1],str)and(_B(a.items[j-1])or a.items[j-1]=='.'):j-=1
  g=a.items[j:c];d=c-j;del a.items[j:c];return g,d
 if isinstance(b,str)and _y(b):return[a.items.pop(c-1)],1
 return[],0
class MathEditor:
 def __init__(a):a.root=Slot('');a.slot=a.root;a.pos=0;a._entry_idx=-1;a._second=False
 @property
 def second_active(a):return a._second
 def reset(a):a.root=Slot('');a.slot=a.root;a.pos=0;a._entry_idx=-1;a._second=False
 def is_empty(a):return a.root.is_empty()
 def set_from_str(a,s):
  a.reset()
  if s:_f(a.root,str(s))
  a.slot=a.root;a.pos=len(a.root.items)
 def to_expr_str(a):return a.root.to_expr_str()
 def get_text(a):return a.to_expr_str()
 def to_2d_spec(a,show_caret=True):return a.root.to_2d_spec(a.slot,a.pos,show_caret)
 def _insert_item(a,item):
  if isinstance(item,Node):item.parent_slot=a.slot
  a.slot.items.insert(a.pos,item);a.pos+=1
 def insert_text(a,s):
  a._entry_idx=-1;s=str(s)
  if not s:return
  if s in _q or s in _L or s in("'","''"):a._insert_item(s)
  elif s.endswith('()')and _D(s[:-2])is not None:a.insert_template(s[:-2],wrap_existing=False)
  else:
   for b in s:a._insert_item(b)
 def insert_template(a,kind,wrap_existing=True):
  a._entry_idx=-1
  if kind=='frac':
   d,g=_G(a.slot,a.pos)if wrap_existing else([],0);a.pos-=g
   if a.pos<0:a.pos=0
   c=Node('frac',[Slot('num',d),Slot('den')],parent_slot=a.slot);a.slot.items.insert(a.pos,c)
   if d:a.slot=c.slots[1];a.pos=0
   else:a.slot=c.slots[0];a.pos=0
   return
  if kind=='pow':
   d,g=_s(a.slot,a.pos)if wrap_existing else([],0);a.pos-=g
   if a.pos<0:a.pos=0
   c=Node('pow',[Slot('base',d),Slot('exp')],parent_slot=a.slot);a.slot.items.insert(a.pos,c)
   if d:a.slot=c.slots[1];a.pos=0
   else:a.slot=c.slots[0];a.pos=0
   return
  c,f=_i(kind)
  if wrap_existing and a.slot is a.root and not a.root.is_empty():
   b={'sqrt':0,'nthroot':1,'abs':0,'int':0,'defint':2,'deriv':1,'limit':2,'sum':3,'logb':1,'call':0}.get(c.kind)
   if b is not None:
    e=a.root.items;a.root.items=[];c.slots[b].items=e
    for h in e:
     if isinstance(h,Node):h.parent_slot=c.slots[b]
    c.parent_slot=a.root;a.root.items.append(c)
    if c.kind=='defint':a.slot,a.pos=c.slots[0],0
    elif c.kind=='sum':a.slot,a.pos=c.slots[1],0
    elif c.kind=='limit':a.slot,a.pos=c.slots[1],0
    elif c.kind=='logb':a.slot,a.pos=c.slots[0],0
    elif c.kind=='nthroot':a.slot,a.pos=c.slots[0],0
    else:a.slot,a.pos=a.root,len(a.root.items)
    return
  c.parent_slot=a.slot;a.slot.items.insert(a.pos,c);a.slot=c.slots[f];a.pos=len(a.slot.items)
 def wrap_with_func(a,fn_name,fallback_ans=False):
  a._entry_idx=-1;e=str(fn_name).lower();b={'integrate':'int','int':'int','defint':'defint','diff':'deriv','deriv':'deriv','limit':'limit','lim':'limit','sum':'sum','sqrt':'sqrt','abs':'abs','logb':'logb'}
  if e in b:
   if a.is_empty():
    if fallback_ans:a._insert_item('Ans');a.insert_template(b[e],wrap_existing=True)
    else:a.insert_template(b[e],wrap_existing=False)
   else:a.insert_template(b[e],wrap_existing=True)
   return
  d,_=_i(e if _D(e)is not None else fn_name)
  if not a.is_empty():
   c=a.root.items;a.root.items=[];d.slots[0].items=c
   for f in c:
    if isinstance(f,Node):f.parent_slot=d.slots[0]
   d.parent_slot=a.root;a.root.items.append(d)
   if len(d.slots)>1 and d.slots[1].is_empty():a.slot,a.pos=d.slots[1],0
   else:a.slot,a.pos=a.root,len(a.root.items)
  elif fallback_ans:
   d.slots[0].items=['Ans'];d.parent_slot=a.root;a.root.items.append(d)
   if len(d.slots)>1 and d.slots[1].is_empty():a.slot,a.pos=d.slots[1],0
   else:a.slot,a.pos=a.root,len(a.root.items)
  else:d.parent_slot=a.slot;a.slot.items.insert(a.pos,d);a.slot,a.pos=d.slots[0],0
 def _move_right(a):
  if a.pos<len(a.slot.items):
   d=a.slot.items[a.pos]
   if isinstance(d,Node):a.slot=d.slots[0];a.pos=0
   else:a.pos+=1
   return True
  b=a.slot.parent
  if b is None:return False
  if a.slot.slot_idx+1<len(b.slots):a.slot=b.slots[a.slot.slot_idx+1];a.pos=0;return True
  e=b.parent_slot;c=e.items.index(b);a.slot=e;a.pos=c+1;return True
 def _move_left(a):
  if a.pos>0:
   d=a.slot.items[a.pos-1]
   if isinstance(d,Node):a.slot=d.slots[-1];a.pos=len(a.slot.items)
   else:a.pos-=1
   return True
  b=a.slot.parent
  if b is None:return False
  if a.slot.slot_idx>0:a.slot=b.slots[a.slot.slot_idx-1];a.pos=len(a.slot.items);return True
  e=b.parent_slot;c=e.items.index(b);a.slot=e;a.pos=c;return True
 def _move_vertical(c,direction):
  d=c.slot
  while d is not None and d.parent is not None:
   e=d.parent;b=d.slot_idx;k=e.kind;a=None
   if k=='frac':
    if direction=='down' and b==0:a=1
    elif direction=='up' and b==1:a=0
   elif k=='pow':
    if direction=='down' and b==1:a=0
    elif direction=='up' and b==0:a=1
   elif k=='sub':
    if direction=='up' and b==1:a=0
    elif direction=='down' and b==0:a=1
   elif k=='defint':
    if direction=='up' and b==0:a=1
    elif direction=='down' and b==1:a=0
   elif k=='sum':
    if direction=='up' and b in(0,1):a=2
    elif direction=='down' and b==2:a=1
   elif k=='limit':
    if direction=='down' and b==2:a=1
    elif direction=='up' and b in(0,1):a=2
   elif k=='logb':
    if direction=='up' and b==0:a=1
    elif direction=='down' and b==1:a=0
   elif k=='mat2':
    if direction=='down' and b in(0,1):a=b+2
    elif direction=='up' and b in(2,3):a=b-2
   if a is not None:c.slot=e.slots[a];c.pos=len(c.slot.items);return True
   d=e.parent_slot
  return False
 def _unwrap_node(b,nd,keep_slot_idx):
  d=nd.parent_slot;c=d.items.index(nd);a=list(nd.slots[keep_slot_idx].items)if keep_slot_idx is not None else[]
  for e in a:
   if isinstance(e,Node):e.parent_slot=d
  d.items[c:c+1]=a;b.slot=d;b.pos=c+len(a)
 def _backspace(a):
  if a.pos>0:
   c=a.slot.items[a.pos-1]
   if isinstance(c,Node):
    if c.all_blank_or_default():del a.slot.items[a.pos-1];a.pos-=1
    else:a.slot=c.slots[-1];a.pos=len(a.slot.items)
    return
   if(c=='(' and a.pos<len(a.slot.items)and a.slot.items[a.pos]==')'):del a.slot.items[a.pos-1:a.pos+1];a.pos-=1;return
   del a.slot.items[a.pos-1];a.pos-=1;return
  b=a.slot.parent
  if b is None:return
  d=a.slot.slot_idx;k=b.kind
  if b.all_blank_or_default():a._unwrap_node(b,None);return
  if k=='frac':
   if d==1:
    if b.slots[1].is_empty():a._unwrap_node(b,0)
    else:a.slot=b.slots[0];a.pos=len(a.slot.items)
   else:
    if b.slots[1].is_empty():a._unwrap_node(b,0);a.pos=max(0,a.pos-len(b.slots[0].items))
    else:e=b.parent_slot;a.pos=e.items.index(b);a.slot=e
   return
  if k=='pow':
   if d==1 and b.slots[1].is_empty():a._unwrap_node(b,0)
   else:a._move_left()
   return
  if k in('sqrt','abs','call')and d==0:a._unwrap_node(b,0);return
  if k in('int','deriv')and d==(0 if k=='int' else 1):a._unwrap_node(b,d);return
  a._move_left()
 def handle_key(a,key_token,last_ans_str=None,history_inputs=None):
  if not key_token:return None
  k=str(key_token)
  if k=='2nd':a._second=not a._second;return None
  if a._second:
   a._second=False;b={'neg':'ans','enter':'entry','sq':'sqrt','mode':'quit','^':'pi','sin':'arcsin','cos':'arccos','tan':'arctan','ln':'exp'}
   if k in b:k=b[k]
   elif k=='log':a._insert_item('1');a._insert_item('0');a.insert_template('pow',wrap_existing=True);return None
  if k=='entry':
   if history_inputs:
    f=len(history_inputs)
    if a._entry_idx<0:a._entry_idx=f-1
    else:a._entry_idx=(a._entry_idx-1)%f
    c=a._entry_idx;a.set_from_str(history_inputs[c]);a._entry_idx=c
   return None
  a._entry_idx=-1
  if k=='clear':
   if a.is_empty():return 'clear_ans'
   a.reset();return None
  if k=='enter':
   if a.is_empty():return 'enter_empty'
   return 'eval'
  if k=='del':a._backspace();return None
  if k=='left':a._move_left();return None
  if k=='right':
   if a.is_empty():return 'action_row'
   a._move_right();return None
  if k=='up':
   if a._move_vertical('up'):return None
   return 'open_history'
  if k=='down':
   if a._move_vertical('down'):return None
   return 'open_search'
  if a.is_empty()and last_ans_str and k in('+','-','*','/','^','sq'):a._insert_item('Ans')
  if k=='neg':a._insert_item('-');return None
  if k=='ans':a._insert_item('Ans');return None
  if k=='sto':a._insert_item('->');return None
  if k=='var_x':a._insert_item('x');return None
  if k=='/':a.insert_template('frac',wrap_existing=True);return None
  if k=='^':a.insert_template('pow',wrap_existing=True);return None
  if k=='sq':
   d,g=_s(a.slot,a.pos);a.pos-=g
   if a.pos<0:a.pos=0
   e=Node('pow',[Slot('base',d),Slot('exp',['2'])],parent_slot=a.slot);a.slot.items.insert(a.pos,e)
   if d:a.pos+=1
   else:a.slot=e.slots[0];a.pos=0
   return None
  if k=='sqrt':a.insert_template('sqrt',wrap_existing=False);return None
  if k in('sin','cos','tan','ln','log','arcsin','arccos','arctan','csc','sec','cot','exp'):a.insert_template(k,wrap_existing=False);return None
  if k=='lparen' or k=='(':a.slot.items.insert(a.pos,'(');a.slot.items.insert(a.pos+1,')');a.pos+=1;return None
  if k=='rparen' or k==')':
   if a.pos<len(a.slot.items)and a.slot.items[a.pos]==')':a.pos+=1
   else:
    if a.pos==len(a.slot.items)and a.slot.parent is not None:a._move_right()
    else:a._insert_item(')')
   return None
  if k=='comma' or k==',':
   e=a.slot.parent
   if e is not None and e.kind=='call' and a.slot.slot_idx+1<len(e.slots):a.slot=e.slots[a.slot.slot_idx+1];a.pos=0;return None
   a._insert_item(',');return None
  if k in _q:a._insert_item(k);return None
  if len(k)==1 and(_B(k)or _y(k)or k in '.+-*=<>[]{}!_\' '):a._insert_item(k);return None
  return None
 def active_hint(a):
  b=a.slot
  while b is not None and b.parent is not None:
   d=b.parent
   if d.kind=='call':
    h=_J(d.meta.get('name','').lower())
    if h is not None:return h
   else:
    h=_J(d.kind)
    if h is not None:return h
   b=d.parent_slot
  if a.pos>0:
   c=[];j=a.pos-1
   while j>=0 and isinstance(a.slot.items[j],str)and _y(a.slot.items[j]):c.append(a.slot.items[j]);j-=1
   if c:
    h=_J(''.join(reversed(c)).lower())
    if h is not None:return h
  return None

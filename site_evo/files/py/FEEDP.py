from feedit import(Slot,Node,_WORD_TOKENS,_is_alpha,_is_digit,_pop_preceding_term,_pop_preceding_atom,);_a=('int|integrate(f,x) - Antiderivative\ndefint|integrate(f,x,a,b) - Definite integral\nintegrate|integrate(f,x[,a,b]) - Integral\nderiv|diff(f,x) - Derivative\ndiff|diff(f,x[,n]) - Derivative\nlimit|limit(f,x,a) - Limit x->a\nlim|limit(f,x,a) - Limit x->a\nsum|sum(f,n,a,b) - Summation\nlogb|log(x,b) - Log base b\nlog|log(x[,b]) - Log base 10 or b\nln|ln(x) - Natural log\nsqrt|sqrt(x) - Square root\nnthroot|nth root of x\nabs|abs(x) - Absolute value\nfrac|a/b - Fraction (up/down)\npow|a^b - Power (right exits)\nmat2|2x2 Matrix\nfactor|factor(expr) - Factor poly\nexpand|expand(expr) - Expand\nsimplify|simplify(expr) - Simplify\nsolve|solve(eq,x) - Solve equation\ncsolve|csolve(eq,x) - Complex solve\npartfrac|partfrac(expr,x) - Partial fracs\nquo|quo(p,q,x) - Poly quotient\nrem|rem(p,q,x) - Poly remainder\ntaylor|taylor(f,x,a,n) - Taylor poly\nseries|series(f,x,a,n) - Power series\nriemann|riemann(f,x,a,b,n) - Riemann sum\nanalyze|analyze(f) - Curve study\ndesolve|desolve(ode,x,y) - Diff eq\nsin|sin(x) - Sine\ncos|cos(x) - Cosine\ntan|tan(x) - Tangent\narcsin|arcsin(x) - Inverse sine\narccos|arccos(x) - Inverse cosine\narctan|arctan(x) - Inverse tan\nasin|asin(x) - Inverse sine\nacos|acos(x) - Inverse cosine\natan|atan(x) - Inverse tan\ncsc|csc(x) - 1/sin(x)\nsec|sec(x) - 1/cos(x)\ncot|cot(x) - 1/tan(x)\nexp|exp(x) - e^x\ngrad|grad(f,[x,y]) - Gradient\ndot|dot(u,v) - Dot product\ncross|cross(u,v) - Cross product\ncomplete_square|complete_square(expr,x)\n')
def _get_hint(key,prefix=False):
 if not key:return None
 k=str(key).lower();b=_a.find("\n"+k+"|")
 if b>=0:s=b+len(k)+2;e=_a.find("\n",s);return _a[s:e]if e>=0 else _a[s:]
 if _a.startswith(k+"|"):s=len(k)+1;e=_a.find("\n",s);return _a[s:e]if e>=0 else _a[s:]
 if prefix and len(k)>=2:
  p,n=0,len(_a)
  while p<n:
   e=_a.find("\n",p)
   if e<0:e=n
   a=_a.find("|",p,e)
   if a>p and _a[p:a].startswith(k):return _a[a+1:e]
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
 return _get_hint(a,prefix=True)
_i={'factor':(('expr',),None),'expand':(('expr',),None),'simplify':(('expr',),None),'analyze':(('f',),None),'solve':(('eq','var'),(None,'x')),'csolve':(('eq','var'),(None,'x')),'partfrac':(('expr','var'),(None,'x')),'quo':(('p','q','var'),(None,None,'x')),'rem':(('p','q','var'),(None,None,'x')),'taylor':(('f','var','a','deg'),(None,'x','0','5')),'riemann':(('f','var','a','b','n'),(None,'x','0','1','4')),'desolve':(('ode','x','y'),(None,'x','y')),'complete_square':(('expr','x'),(None,'x')),'dot':(('u','v'),None),'cross':(('u','v'),None),'grad':(('f','vars'),(None,'[x,y]'))};_j=' sin cos tan csc sec cot arcsin arccos arctan asin acos atan sinh cosh tanh ln log exp '
def _get_func_tpl(name):
 if name in _i:a,b=_i[name];return(name,a,b)
 if name and(' '+name+' ')in _j:return(name,('x',),None)
 return None
def _make_template_node(kind):
 if kind=='frac':return Node('frac',[Slot('num'),Slot('den')]),0
 if kind=='pow':return Node('pow',[Slot('base'),Slot('exp')]),0
 if kind=='sub':return Node('sub',[Slot('a'),Slot('n')]),0
 if kind=='sqrt':return Node('sqrt',[Slot('x')]),0
 if kind=='nthroot':return Node('nthroot',[Slot('n'),Slot('x')]),0
 if kind=='abs':return Node('abs',[Slot('x')]),0
 if kind=='int':return Node('int',[Slot('f'),Slot('x',['x'],default_val='x')]),0
 if kind=='defint':return Node('defint',[Slot('a'),Slot('b'),Slot('f'),Slot('x',['x'],default_val='x')]),0
 if kind=='deriv':return Node('deriv',[Slot('x',['x'],default_val='x'),Slot('f')],{'order':1}),1
 if kind=='limit':return Node('limit',[Slot('x',['x'],default_val='x'),Slot('a'),Slot('f')]),2
 if kind=='sum':return Node('sum',[Slot('n',['n'],default_val='n'),Slot('a'),Slot('b'),Slot('f')]),1
 if kind=='logb':return Node('logb',[Slot('b'),Slot('x')]),0
 if kind=='mat2':return Node('mat2',[Slot('a'),Slot('b'),Slot('c'),Slot('d')]),0
 e=_get_func_tpl(kind)
 if e is not None:
  f,b,a=e;c=[]
  for i in range(len(b)):d=a[i]if(a and a[i]is not None)else '';c.append(Slot(b[i],list(d)if d else[],default_val=d))
  return Node('call',c,{'name':f}),0
 return Node('call',[Slot('x')],{'name':str(kind)}),0
def _c(s):
 d,a,b=[],0,0
 for i,c in enumerate(s):
  if c in '([{':a+=1
  elif c in ')]}':
   if a>0:a-=1
  elif c==',' and a==0:d.append(s[b:i].strip());b=i+1
 d.append(s[b:].strip());return d
def _b(s,i):
 b=s[i];c=')' if b=='(' else(']' if b=='[' else '}');a=0
 for j in range(i,len(s)):
  if s[j]==b:a+=1
  elif s[j]==c:
   a-=1
   if a==0:return j
 return-1
def _d(s):
 s=s.strip()
 while len(s)>=2 and s[0]=='(' and _b(s,0)==len(s)-1:s=s[1:-1].strip()
 return s
def _f(s,i):
 n=len(s)
 if i>=n:return '',i
 if s[i]=='(':
  a=_b(s,i)
  if a>i:return s[i:a+1],a+1
 j=i+(1 if s[i]=='-' else 0)
 while j<n:
  c=s[j]
  if c in '([{':
   a=_b(s,j)
   if a>j:j=a+1;continue
   break
  if c in '+-*/=<> ,;)]}':break
  j+=1
 return s[i:j],j
def _g(f,args):
 c=f.lower()
 if c in('sqrt','abs')and len(args)==1:a,_=_make_template_node(c);parse_into_slot(a.slots[0],args[0]);return a
 if c in('integrate','int'):
  if len(args)==2:a,_=_make_template_node('int');a.slots[1].items=[];parse_into_slot(a.slots[0],args[0]);parse_into_slot(a.slots[1],args[1]or 'x');return a
  if len(args)==4:a,_=_make_template_node('defint');a.slots[3].items=[];parse_into_slot(a.slots[2],args[0]);parse_into_slot(a.slots[3],args[1]or 'x');parse_into_slot(a.slots[0],args[2]);parse_into_slot(a.slots[1],args[3]);return a
 if c=='diff' and len(args)in(2,3):
  a,_=_make_template_node('deriv');a.slots[0].items=[];parse_into_slot(a.slots[1],args[0]);parse_into_slot(a.slots[0],args[1]or 'x')
  if len(args)==3 and args[2].isdigit():a.meta['order']=int(args[2])
  return a
 if c in('limit','lim')and len(args)>=3:
  a,_=_make_template_node('limit');a.slots[0].items=[];parse_into_slot(a.slots[2],args[0]);parse_into_slot(a.slots[0],args[1]or 'x');g=args[2]
  if len(args)>=4:
   d=args[3].strip().strip('"').strip("'")
   if d in('+','-'):g=g+d
  parse_into_slot(a.slots[1],g);return a
 if c=='sum' and len(args)==4:a,_=_make_template_node('sum');a.slots[0].items=[];parse_into_slot(a.slots[3],args[0]);parse_into_slot(a.slots[0],args[1]or 'n');parse_into_slot(a.slots[1],args[2]);parse_into_slot(a.slots[2],args[3]);return a
 if c in('log','logb')and len(args)==2:a,_=_make_template_node('logb');parse_into_slot(a.slots[1],args[0]);parse_into_slot(a.slots[0],args[1]);return a
 i=_get_func_tpl(c);e=i[1]if i is not None else tuple('arg' for _ in args);b=[]
 for h in range(len(args)):j=Slot(e[h]if h<len(e)else 'arg');parse_into_slot(j,args[h]);b.append(j)
 if not b:b.append(Slot('x'))
 return Node('call',b,{'name':f})
def parse_into_slot(slot,text):
 s=text.strip()
 if not s:return
 n=len(s)
 if s.startswith('[[')and s.endswith(']]')and _b(s,0)==n-1:
  rows=_c(s[1:-1].strip())
  if len(rows)==2 and all(r.startswith('[')and r.endswith(']')for r in rows):
   m,o=_c(rows[0][1:-1]),_c(rows[1][1:-1])
   if len(m)==2 and len(o)==2:
    f,_=_make_template_node('mat2')
    for k,v in enumerate((m[0],m[1],o[0],o[1])):parse_into_slot(f.slots[k],v)
    f.parent_slot=slot;slot.items.append(f);return
 i=0
 while i<n:
  c=s[i]
  if c==' ':i+=1;continue
  if i+1<n and s[i:i+2]in('<=','>=','!=','->','=>',':='):slot.items.append(s[i:i+2]);i+=2;continue
  p={'\u2212':'-','\u03c0':'pi','\u221e':'oo','\u03b8':'theta'}.get(c)
  if p is not None:slot.items.append(p);i+=1;continue
  if c=='/':
   d,_=_pop_preceding_term(slot,len(slot.items));j=i+1
   while j<n and s[j]==' ':j+=1
   g,a=_f(s,j);f=Node('frac',[Slot('num',d),Slot('den')],parent_slot=slot);parse_into_slot(f.slots[1],_d(g));slot.items.append(f);i=a;continue
  if c=='^':
   b,_=_pop_preceding_atom(slot,len(slot.items));j=i+1
   while j<n and s[j]==' ':j+=1
   h,a=_f(s,j);f=Node('pow',[Slot('base',b),Slot('exp')],parent_slot=slot);parse_into_slot(f.slots[1],_d(h));slot.items.append(f);i=a;continue
  if _is_alpha(c):
   j=i
   while j<n and(_is_alpha(s[j])or _is_digit(s[j])or s[j]=='_'):j+=1
   e=s[i:j]
   if j<n and s[j]=='(':
    l=_b(s,j)
    if l>j:
     f=_g(e,_c(s[j+1:l]))
     if f is not None:f.parent_slot=slot;slot.items.append(f);i=l+1;continue
   if e in _WORD_TOKENS:slot.items.append(e)
   else:
    for q in e:slot.items.append(q)
   i=j;continue
  slot.items.append(c);i+=1

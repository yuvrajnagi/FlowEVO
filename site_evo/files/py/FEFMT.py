import math;from fecore import(Int,Flt,Pow,HALF,UNDEF,igcd,is_num,is_exact_num,is_one,is_neg_num,is_inf,num_as_rat,mk_neg,_format_float,_num_neg,)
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
def _f(e):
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
def _g(e):return is_neg_num(e)if is_num(e)else(e.tag=='mul' and is_num(e.factors[0])and is_neg_num(e.factors[0]))
def _c(a):
 if not a:return '1'
 b=[]
 for i,f in enumerate(a):
  s=('('+to_str(f)+')')if f.tag in('add','rel','rat')else to_str(f)
  if i>0:d=a[i-1];c=((d.tag=='int' and((f.tag=='sym' and len(f.name)==1)or(f.tag=='pow' and f.base.tag=='sym' and len(f.base.name)==1)))or(d.tag in('add','rel')and f.tag in('add','rel'))or(d.tag=='pow' and d.base.tag=='add' and(f.tag=='add' or(f.tag=='pow' and f.base.tag=='add'))));b.append(s if c else '*'+s)
  else:b.append(s)
 return ''.join(b)
def to_str(e,plus_c=False):s=_b(e);return s+' + C' if plus_c else s
def _b(e):
 t=e.tag
 if t=='int':return str(e.v)
 if t=='rat':return str(e.p)+'/'+str(e.q)
 if t=='flt':return _format_float(e.v,6)or str(e.v)
 if t=='sym':return e.name
 if t=='str':return e.text
 if t=='add':
  h=[_b(e.terms[0])]
  for x in e.terms[1:]:h.append((' - '+_b(mk_neg(x)))if _g(x)else(' + '+_b(x)))
  return ''.join(h)
 if t=='mul':
  k,b,f=_f(e);i='-' if k<0 else ''
  if not f:return i+_c(b)
  p=('('+_b(b[0])+')')if(len(b)==1 and b[0].tag=='add')else(_c(b)if b else '1')
  if len(f)==1:l=f[0];j=('('+_b(l)+')')if l.tag in('add','mul','rat')else _b(l)
  else:j='('+_c(f)+')'
  return i+p+'/'+j
 if t=='pow':
  if e.exp==HALF:return 'sqrt('+_b(e.base)+')'
  if is_exact_num(e.exp)and is_neg_num(e.exp):o=_num_neg(e.exp);d=e.base if is_one(o)else Pow(e.base,o);j=_b(d);return '1/'+(('('+j+')')if d.tag in('add','mul','rat')else j)
  m=_b(e.base)
  if e.base.tag in('add','mul','pow','rat')or is_neg_num(e.base):m='('+m+')'
  n=_b(e.exp)
  if e.exp.tag in('add','mul','pow','rat')or is_neg_num(e.exp):n='('+n+')'
  return m+'^'+n
 if t=='call':
  g,a=e.name,e.args
  if g=='logb' and len(a)==2:return 'log('+_b(a[0])+', '+_b(a[1])+')'
  if g=='abs' and len(a)==1:return '|'+_b(a[0])+'|'
  if g=='fact' and len(a)==1:s=_b(a[0]);return('('+s+')!')if a[0].tag in('add','mul','pow','rat')else s+'!'
  if g=='and':return ' and '.join(_b(x)for x in a)
  if g=='union':return ' U '.join(_b(x)for x in a)
  if g=='interval' and len(a)==4:q='[' if(a[2].tag=='int' and a[2].v==1)else '(';u=']' if(a[3].tag=='int' and a[3].v==1)else ')';return q+_b(a[0])+', '+_b(a[1])+u
  if g=='assign' and len(a)==2:return _b(a[0])+' := '+_b(a[1])
  return g+'('+', '.join(_b(x)for x in a)+')'
 if t=='rel':return _b(e.lhs)+' '+e.op+' '+_b(e.rhs)
 if t in('lst','vec'):return '['+', '.join(_b(x)for x in e.items)+']'
 if t=='set':return '{'+', '.join(_b(x)for x in e.items)+'}'
 if t=='mat':return '['+', '.join('['+', '.join(_b(c)for c in r)+']' for r in e.rows)+']'
 return str(e)
def approx_str(e,digits=6,angle_mode='rad'):
 if e.tag in('rel','lst','vec','set','mat','str')or e==UNDEF or is_inf(e):return None
 if e.tag=='int' and abs(e.v)>=10**300:
  f=exact_sci_parts(e.v,1)
  if f is not None:return f[0]+'e'+str(f[1])
  s=str(abs(e.v));m=(s[0]+'.'+s[1:digits]).rstrip('0').rstrip('.');return('-' if e.v<0 else '')+m+'e'+str(len(s)-1)
 if e.tag=='int':return _format_float(float(e.v),digits)
 if e.tag=='rat':return _format_float(e.p/e.q,digits)
 if e.tag=='flt':return _format_float(e.v,digits)
 import febase;v=febase.eval_complex(e,None,angle_mode)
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
_i={'pi':'\u03c0','theta':'\u03b8','oo':'\u221e'};_j={'=':'=','<':'<','>':'>','<=':'\u2264','>=':'\u2265','!=':'\u2260'}
def _m(a):
 if a in _i:return('sym',_i[a])
 if a.endswith("'"):b=a.rstrip("'");return('row',[('sym',b),('sym','\u2032'*(len(a)-len(b)))])
 if '_' in a:
  p=a.split('_',1)
  if p[0]and p[1]:return('sub',('sym',p[0]),('num',p[1])if p[1].isdigit()else('sym',p[1]))
 return('sym',a)
def _d(a):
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
 a=_a(e)
 if plus_c:return('row',(list(a[1])if a[0]=='row' else[a])+[('op','+'),('sym','C')])
 return a
def _a(e):
 t=e.tag
 if t=='int':return('row',[('op','\u2212'),('num',str(-e.v))])if e.v<0 else('num',str(e.v))
 if t=='rat':j=('frac',('num',str(abs(e.p))),('num',str(e.q)));return('row',[('op','\u2212'),j])if e.p<0 else j
 if t=='flt':s=_format_float(e.v,6)or str(e.v);return('row',[('op','\u2212'),('num',s[1:])])if s.startswith('-')else('num',s)
 if t=='sym':return _m(e.name)
 if t=='str':return('sym',e.text)
 if t=='add':
  b=[_a(e.terms[0])]
  for x in e.terms[1:]:
   if _g(x):b.extend([('op','\u2212'),_a(mk_neg(x))])
   else:b.extend([('op','+'),_a(x)])
  return('row',b)
 if t=='mul':
  k,f,h=_f(e)
  if not h:
   d=_d(f)
   if k<0:return('row',[('op','\u2212')]+(list(d[1])if d[0]=='row' else[d]))
   return d
  m=('num','1')if not f else(_a(f[0])if(len(f)==1 and f[0].tag=='add')else _d(f));n=_a(h[0])if(len(h)==1 and h[0].tag=='add')else _d(h);j=('frac',m,n);return('row',[('op','\u2212'),j])if k<0 else j
 if t=='pow':
  if e.exp==HALF:return('sqrt',_a(e.base),None)
  if e.exp.tag=='rat' and e.exp.p==1 and e.exp.q>=3:return('sqrt',_a(e.base),('num',str(e.exp.q)))
  if is_exact_num(e.exp)and is_neg_num(e.exp):w=_num_neg(e.exp);return('frac',('num','1'),_a(e.base if is_one(w)else Pow(e.base,w)))
  o=_a(e.base)
  if e.base.tag in('add','mul','pow','rat')or is_neg_num(e.base):o=('paren',o)
  return('pow',o,_a(e.exp))
 if t=='call':
  g,a=e.name,e.args
  if g=='abs' and len(a)==1:return('abs',_a(a[0]))
  if g=='logb' and len(a)==2:return('logb',_a(a[1]),_a(a[0]))
  if g=='integrate' and len(a)>=2:return('int',_a(a[0]),_a(a[1]),_a(a[2])if len(a)>=4 else None,_a(a[3])if len(a)>=4 else None)
  if g=='sum' and len(a)==4:return('sum',_a(a[0]),_a(a[1]),_a(a[2]),_a(a[3]))
  if g=='limit' and len(a)>=3:return('lim',_a(a[0]),_a(a[1]),_a(a[2]),a[3].text if(len(a)>=4 and a[3].tag=='str')else None)
  if g=='diff' and len(a)>=2:return('deriv',_a(a[0]),_a(a[1]),a[2].v if(len(a)>=3 and a[2].tag=='int')else 1)
  if g=='fact' and len(a)==1:p=('paren',_a(a[0]))if a[0].tag in('add','mul','pow','rat')else _a(a[0]);return('row',[p,('op','!')])
  if g in('and','union'):
   q=('op',' and ')if g=='and' else('op',' \u222a ');b=[]
   for i,x in enumerate(a):
    if i:b.append(q)
    b.append(_a(x))
   return('row',b)
  if g=='interval' and len(a)==4:u='[' if(a[2].tag=='int' and a[2].v==1)else '(';v=']' if(a[3].tag=='int' and a[3].v==1)else ')';return('row',[('op',u),_a(a[0]),('op',', '),_a(a[1]),('op',v)])
  if g=='assign' and len(a)==2:return('row',[_a(a[0]),('op',' := '),_a(a[1])])
  l=[]
  for i,x in enumerate(a):
   if i:l.append(('op',', '))
   l.append(_a(x))
  return('row',[('sym',g),('paren',l[0]if len(l)==1 else('row',l))])
 if t=='rel':return('row',[_a(e.lhs),('op',_j.get(e.op,e.op)),_a(e.rhs)])
 if t in('lst','vec','set'):
  u,v=('{','}')if t=='set' else('[',']');b=[('op',u)]
  for i,x in enumerate(e.items):
   if i:b.append(('op',', '))
   b.append(_a(x))
  b.append(('op',v));return('row',b)
 if t=='mat':return('mat',[[_a(c)for c in r]for r in e.rows])
 return('sym',str(e))
def fsci(e,us):
 if not us or not is_exact_num(e):return None
 b=exact_sci_parts(*num_as_rat(e))
 if b is None or abs(b[1])<15:return None
 m,a=b;c=str(a)if a>=0 else '('+str(a)+')'
 if m=='1':return('10^'+c,('pow',('num','10'),('num',str(a))))
 if m=='-1':return('-10^'+c,('row',[('op','\u2212'),('pow',('num','10'),('num',str(a)))]))
 d=('row',[('op','\u2212'),('num',m[1:])])if m.startswith('-')else('num',m);return(m+'*10^'+c,('row',[d,('op','\u00d7'),('pow',('num','10'),('num',str(a)))]))

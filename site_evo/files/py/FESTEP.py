import math;import sys;_PI=math.pi;_E=math.e;_CAS_MISS=False
def _get_cas():
 global _CAS_MISS
 if 'fecas' in sys.modules:return sys.modules.get('fecore'),sys.modules.get('fecas')
 if _CAS_MISS:return sys.modules.get('fecore'),None
 try:import fecore
 except ImportError:fecore=None
 try:import fecas
 except Exception:fecas=None;_CAS_MISS=True
 return fecore,fecas
def _j(t):
 try:import fecore;return fecore.to_2d(fecore.parse_expr(str(t)))
 except Exception:return('sym',str(t))
def _ceval(s,am='rad'):
 _,a=_get_cas()
 if a is not None:
  try:
   r=a.eval_cas(s,simplify=True,angle_mode=am)
   if r.get('ok')and r.get('exact'):return r['exact']
  except Exception:pass
 return None
def _st(rule,text,bef,aft,sub=None):return{'rule':rule,'text':text,'before_2d':_j(bef)if bef is not None else None,'after_2d':_j(aft),'expr_str':str(aft),'substeps':sub if sub else[]}
def _no(title='',prob='',msg='No steps for this one'):return{'has_steps':False,'title':title,'problem_2d':_j(prob)if prob else('sym',''),'answer_2d':('sym',msg),'answer_str':'','steps':[],'methods':[],'method_idx':0}
def _ok(title,prob,ans,steps,methods=None,mi=0):return{'has_steps':True,'title':title,'problem_2d':_j(prob),'answer_2d':_j(ans),'answer_str':str(ans),'steps':steps,'methods':methods if methods else[title],'method_idx':mi}
def _gcd(a,b):
 a,b=abs(int(a)),abs(int(b))
 while b:a,b=b,a%b
 return a
def _lcm(a,b):a,b=abs(int(a)),abs(int(b));return 0 if(a==0 or b==0)else(a//_gcd(a,b))*b
def _isqrt(n):
 if n<0:return-1
 if n<2:return n
 x=1<<((n.bit_length()+1)>>1)
 while True:
  y=(x+n//x)>>1
  if y>=x:return x if x*x==n else-1
  x=y
def _icbrt(n):
 if n==0:return 0
 b=n<0;a=-n if b else n;d,e=1,a
 while d<=e:
  m=(d+e)>>1;c=m*m*m
  if c==a:return-m if b else m
  if c<a:d=m+1
  else:e=m-1
 return None
def _srad(n):
 b,a,d=1,abs(int(n)),2
 while d*d<=a and d<=2000:
  while a%(d*d)==0:b*=d;a//=d*d
  d+=1
 return b,a
def _qn(n,d=1):
 if d==0:raise ZeroDivisionError()
 if d<0:n,d=-n,-d
 if n==0:return(0,1)
 g=_gcd(n,d);return(n//g,d//g)
def _qa(a,b):return _qn(a[0]*b[1]+b[0]*a[1],a[1]*b[1])
def _qs(a,b):return _qn(a[0]*b[1]-b[0]*a[1],a[1]*b[1])
def _qm(a,b):return _qn(a[0]*b[0],a[1]*b[1])
def _qd(a,b):return _qn(a[0]*b[1],a[1]*b[0])
def _qneg(a):return(-a[0],a[1])
def _qstr(q):return str(q[0])if q[1]==1 else '%d/%d'%q
def _fnum(v,sig=6):
 if v is None:return 'undef'
 if isinstance(v,int):return str(v)
 if math.isnan(v):return 'undef'
 if math.isinf(v):return 'oo' if v>0 else '-oo'
 if abs(v)<1e-11:return '0'
 a=round(v)
 if abs(v-a)<1e-9 and abs(a)<1000000000:return str(int(a))
 for q in range(2,37):
  p=round(v*q)
  if abs(v-p/q)<1e-8:g=_gcd(abs(int(p)),q);b,c=int(p)//g,q//g;return str(b)if c==1 else '%d/%d'%(b,c)
 s=('%.'+str(sig)+'g')%v
 if 'e' not in s and 'E' not in s and '.' in s:s=s.rstrip('0').rstrip('.')
 return '0' if s=='-0' else s
def _split(s,sep=','):
 b,d,a,n=[],0,0,len(s)
 for i,c in enumerate(s):
  if c in '([{':d+=1
  elif c in ')]}':d-=1
  elif d==0 and c==sep:
   if sep=='=' and((i>0 and s[i-1]in '<>!=:')or(i+1<n and s[i+1]=='=')):continue
   b.append(s[a:i].strip());a=i+1
 b.append(s[a:].strip());return b
def _unpar(s):
 s=s.strip()
 while s.startswith('(')and s.endswith(')'):
  d,a=0,True
  for i,c in enumerate(s):
   d+=(c=='(')-(c==')')
   if d==0 and i<len(s)-1:a=False;break
  if a:s=s[1:-1].strip()
  else:break
 return s
def _norm(t):
 s=str(t).strip()
 for a,b in(('\u2212','-'),('\u00d7','*'),('\u00b7','*'),('\u03c0','pi'),('\u221e','oo'),('\u221a','sqrt'),('\u2264','<='),('\u2265','>='),('\u2260','!='),('\u2033',"''"),('\u2032',"'"),('\u00b2','^2'),('\u00b3','^3')):s=s.replace(a,b)
 return s
def _pcall(s):
 s=_unpar(s);i=s.find('(')
 if i<=0 or not s.endswith(')'):return None,None
 nm=s[:i].strip()
 if not all(c.isalnum()or c in '_/' for c in nm):return None,None
 d=0
 for k in range(i,len(s)):
  d+=(s[k]=='(')-(s[k]==')')
  if d==0 and k<len(s)-1:return None,None
 return(nm.lower(),_split(s[i+1:-1],','))if d==0 else(None,None)
def _eval_num_str(expr,vm=None,am='rad'):
 vm=vm or{};_,fc=_get_cas()
 if fc is not None:
  try:
   v=fc.eval_num(expr,vm,angle_mode=am)
   if v is not None and not(math.isnan(v)or math.isinf(v)):return float(v)
  except Exception:pass
 s=_norm(expr);out,n=[],len(s)
 for i,c in enumerate(s):
  out.append(c)
  if i+1<n:
   nx=s[i+1]
   if(c.isdigit()or c==')')and(nx.isalpha()or nx=='('):
    if not(c.isdigit()and nx in 'eE' and i+2<n and(s[i+2].isdigit()or s[i+2]in '+-')):out.append('*')
   elif c==')' and nx.isdigit():out.append('*')
 sc=(_PI/180.0)if am=='deg' else 1.0;isc=(180.0/_PI)if am=='deg' else 1.0;ns={'__builtins__':{},'pi':_PI,'e':_E,'sqrt':math.sqrt,'abs':abs,'exp':math.exp,'ln':math.log,'log':lambda u,b=10.0:math.log(u)/math.log(b),'sin':lambda u:math.sin(u*sc),'cos':lambda u:math.cos(u*sc),'tan':lambda u:math.tan(u*sc),'sec':lambda u:1.0/math.cos(u*sc),'csc':lambda u:1.0/math.sin(u*sc),'cot':lambda u:math.cos(u*sc)/math.sin(u*sc),'asin':lambda u:math.asin(u)*isc,'acos':lambda u:math.acos(u)*isc,'atan':lambda u:math.atan(u)*isc,'arcsin':lambda u:math.asin(u)*isc,'arccos':lambda u:math.acos(u)*isc,'arctan':lambda u:math.atan(u)*isc}
 for k,v in vm.items():ns[k]=float(v)
 try:
  r=eval(''.join(out).replace('^','**'),ns,{})
  if isinstance(r,complex):
   if abs(r.imag)>=1e-9:return None
   r=r.real
  r=float(r);return None if(math.isnan(r)or math.isinf(r))else r
 except Exception:return None
def _subv(s,var,repl):
 s=str(s);a,i,n,d=[],0,len(s),len(var)
 while i<n:
  if s.startswith(var,i):
   b=(i==0)or not(s[i-1].isalnum()or s[i-1]=='_');c=(i+d==n)or not(s[i+d].isalnum()or s[i+d]=='_')
   if b and c:a.append('('+str(repl)+')');i+=d;continue
  a.append(s[i]);i+=1
 return ''.join(a)
_FUNCS=('sin','cos','tan','csc','sec','cot','asin','acos','atan','arcsin','arccos','arctan','sqrt','abs','ln','log','exp','pi','e','i','oo','inf','factor','solve','diff','int','integrate','lim','limit','sum','quo','rem')
def _find_vars(s):
 s=_norm(s);a,i,n=[],0,len(s)
 while i<n:
  if s[i].isalpha():
   j=i+1
   while j<n and(s[j].isalnum()or s[j]=='_'):j+=1
   w=s[i:j]
   if w not in _FUNCS and not(j<n and s[j]=='(')and w not in a:a.append(w)
   i=j
  else:i+=1
 return a
def _mmul(m1,m2):
 d={}
 for v,e in m1:d[v]=d.get(v,0)+e
 for v,e in m2:d[v]=d.get(v,0)+e
 return tuple((v,d[v])for v in sorted(d)if d[v]>0)
def _n(a,b):
 d=dict(a)
 for v,e in b:
  if d.get(v,0)<e:return None
  d[v]-=e
 return tuple((v,d[v])for v in sorted(d)if d[v]>0)
def _mgcd(ms):
 if not ms:return()
 c=dict(ms[0])
 for m in ms[1:]:
  a=dict(m)
  for v in list(c):
   if v not in a:del c[v]
   elif a[v]<c[v]:c[v]=a[v]
 return tuple((v,c[v])for v in sorted(c)if c[v]>0)
def _mstr(m):return '*'.join(v if e==1 else '%s^%d'%(v,e)for v,e in m)
class _MPoly:
 __slots__=('terms','order')
 def __init__(a,terms=None,order=None):
  a.terms={};a.order=[]
  if terms:
   b=order if order is not None else list(terms)
   for m in b:
    if m in terms and terms[m][0]!=0:
     q=_qn(terms[m][0],terms[m][1])
     if q[0]!=0:
      a.terms[m]=q
      if m not in a.order:a.order.append(m)
   for m,q in terms.items():
    if m not in a.terms and q[0]!=0:
     c=_qn(q[0],q[1])
     if c[0]!=0:a.terms[m]=c;a.order.append(m)
 def is_zero(a):return not a.terms
 def is_const(a):return not a.terms or(len(a.terms)==1 and()in a.terms)
 def cval(a):return a.terms.get((),(0,1))
 def vars(a):
  s=set()
  for m in a.terms:
   for v,_ in m:s.add(v)
  return sorted(s)
 def tdeg(self):return-1 if not self.terms else max(sum(e for _,e in m)for m in self.terms)
 def deg(a,v):
  d=0
  for m in a.terms:
   for b,e in m:
    if b==v and e>d:d=e
  return d
 def ckeys(a):return sorted(a.terms,key=lambda m:(-sum(e for _,e in m),tuple((v,-e)for v,e in m)))
 def lc(a):b=a.ckeys();return a.terms[b[0]]if b else(0,1)
 def add(a,o):
  t,ol=dict(a.terms),list(a.order)
  for m in o.order:
   q=o.terms[m]
   if m in t:
    s=_qa(t[m],q)
    if s[0]==0:del t[m]
    else:t[m]=s
   else:t[m]=q;ol.append(m)
  return _MPoly(t,[m for m in ol if m in t])
 def neg(self):return _MPoly({m:_qneg(q)for m,q in self.terms.items()},list(self.order))
 def sub(a,o):return a.add(o.neg())
 def scale(self,q):return _MPoly()if q[0]==0 else _MPoly({m:_qm(c,q)for m,c in self.terms.items()},list(self.order))
 def mul(a,o):
  t={}
  for b,c in a.terms.items():
   for d,e in o.terms.items():
    m,p=_mmul(b,d),_qm(c,e)
    if m in t:
     s=_qa(t[m],p)
     if s[0]==0:del t[m]
     else:t[m]=s
    else:t[m]=p
  return _MPoly(t)
 def pow(a,n):
  r,b,k=_MPoly({():(1,1)}),a,int(n)
  while k>0:
   if k&1:r=r.mul(b)
   b=b.mul(b);k>>=1
  return r
 def eq(a,o):return a.terms==o.terms
 def dmon(a,q,mon):
  t,c={},[]
  for m in a.order:
   b=_n(m,mon)
   if b is None:return None
   t[b]=_qd(a.terms[m],q);c.append(b)
  return _MPoly(t,c)
 def to_str(self,keep_ord=False):
  if not self.terms:return '0'
  f=[m for m in self.order if m in self.terms]if keep_ord else self.ckeys();a=[]
  for m in f:
   c=self.terms[m];b=c[0]<0;e=(-c[0],c[1])if b else c;g=_mstr(m)
   if not g:d=_qstr(e)
   elif e==(1,1):d=g
   elif e[1]==1:d='%d*%s'%(e[0],g)
   else:d='(%d/%d)*%s'%(e[0],e[1],g)
   if not a:a.append(('-'+d)if b else d)
   else:a.append((' - '+d)if b else(' + '+d))
  return ''.join(a)
def _ppoly(text):
 s=_norm(text).strip()
 if not s:return None
 d,i,n=[],0,len(s)
 while i<n:
  c=s[i]
  if c.isspace():i+=1
  elif c.isdigit():
   j=i+1
   while j<n and s[j].isdigit():j+=1
   if j<n and s[j]=='.':return None
   d.append(('N',int(s[i:j])));i=j
  elif c.isalpha():
   j=i+1
   while j<n and(s[j].isalnum()or s[j]=='_'):j+=1
   if j<n and s[j]=='(':return None
   d.append(('V',s[i:j]));i=j
  elif c in '+-*/^()':d.append((c,c));i+=1
  else:return None
 ft=[]
 for k,tk in enumerate(d):
  ft.append(tk)
  if k+1<len(d):
   a,b=tk[0],d[k+1][0]
   if(a in('N','V',')')and b in('V','('))or(a==')' and b=='N'):ft.append(('*','*'))
 pos,L=[0],len(ft);pk=lambda:ft[pos[0]]if pos[0]<L else('EOF',None)
 def eat(t=None):
  a=pk()
  if t is not None and a[0]!=t:raise ValueError()
  pos[0]+=1;return a
 def pe():
  p=pt()
  while pk()[0]in '+-':a=eat()[0];r=pt();p=p.add(r)if a=='+' else p.sub(r)
  return p
 def pt():
  p=pu()
  while pk()[0]in '*/':
   a=eat()[0];r=pu()
   if a=='*':p=p.mul(r)
   else:
    if not r.is_const()or r.cval()[0]==0:raise ValueError()
    p=p.scale(_qd((1,1),r.cval()))
  return p
 def pu():
  if pk()[0]=='-':eat('-');return pu().neg()
  if pk()[0]=='+':eat('+');return pu()
  return pp()
 def pp():
  b=pa()
  if pk()[0]=='^':
   eat('^');c=pu()
   if not c.is_const():raise ValueError()
   a=c.cval()
   if a[1]!=1 or a[0]<0 or a[0]>16:raise ValueError()
   return b.pow(a[0])
  return b
 def pa():
  a=pk()
  if a[0]=='N':eat('N');return _MPoly({():(a[1],1)})
  if a[0]=='V':eat('V');return _MPoly({((a[1],1),):(1,1)})
  if a[0]=='(':eat('(');p=pe();eat(')');return p
  raise ValueError()
 try:r=pe();return r if pos[0]==L else None
 except Exception:return None
def _alg():import festalg;return festalg
def _i():import festcal;return festcal
def factor_steps(expr_str):return _alg().factor_steps(expr_str)
def poly_div_steps(ns,ds,var=None,mi=0):return _alg().poly_div_steps(ns,ds,var,mi)
def _eq_steps(eq_s,var=None,mi=0,am="rad"):return _alg()._eq_steps(eq_s,var,mi,am)
def _ineq_steps(is_,am="rad"):return _alg()._ineq_steps(is_,am)
def _sys2_steps(e1,e2,mi=0):return _alg()._sys2_steps(e1,e2,mi)
def deriv_steps(ex,v="x",order=1,am="rad"):return _i().deriv_steps(ex,v,order,am)
def integral_steps(ex,v="x",lo=None,hi=None,am="rad"):return _i().integral_steps(ex,v,lo,hi,am)
def limit_steps(ex,v="x",tgt="0",direc=None,am="rad"):return _i().limit_steps(ex,v,tgt,direc,am)
def _fb_sum(ts,v,lo,hi):return _i()._fb_sum(ts,v,lo,hi)
def _fb_taylor(ex,v="x",ctr="0",ord_s="4",am="rad"):return _i()._fb_taylor(ex,v,ctr,ord_s,am)
def _f(a):
 if a in sys.modules:return sys.modules[a]
 try:return __import__(a)
 except ImportError:return None
def explain_steps(text,env=None,method_idx=0,angle_mode='rad'):
 s=_norm(text).strip()
 if not s:return _no()
 a,args=_pcall(s)
 if a=='factor' and args:return factor_steps(args[0])
 if a in('quo','rem','div','polydiv')and args and len(args)>=2:return poly_div_steps(args[0],args[1],args[2]if len(args)>=3 else None,method_idx)
 if a in('diff','deriv','d/dx')and args:return deriv_steps(args[0],args[1]if len(args)>=2 else 'x',int(float(args[2]))if len(args)>=3 else 1,angle_mode)
 if a in('integrate','int')and args:v=args[1]if len(args)>=2 else 'x';return integral_steps(args[0],v,args[2]if len(args)>=4 else None,args[3]if len(args)>=4 else None,angle_mode)
 if a in('limit','lim')and args and len(args)>=3:return limit_steps(args[0],args[1],args[2],args[3]if len(args)>=4 else None,angle_mode)
 if a in('sum','sigma','conv','ioc','taylor','series','taylor_sigma','seq'):
  b=_f('fepksr')
  if b is not None and hasattr(b,'series_steps'):
   r=b.series_steps(s,env=env,angle_mode=angle_mode)
   if r and r.get('has_steps'):return r
  if a in('sum','sigma')and args and len(args)==4:return _fb_sum(args[0],args[1],args[2],args[3])
  if a in('taylor','series')and args:return _fb_taylor(args[0],args[1]if len(args)>=2 else 'x',args[2]if len(args)>=3 else '0',args[3]if len(args)>=4 else '4',angle_mode)
  return _no('Series',s)
 if a in('dot','cross','norm','proj','angle','line2p','lines','plane','vel','utangent','tanline','arclen','curvature','grad','gradient','partial','dblint'):
  b=_f('fepkvc')
  if b is not None and hasattr(b,'vector_steps'):
   r=b.vector_steps(s,env=env,angle_mode=angle_mode)
   if r and r.get('has_steps'):return r
  return _no('Vectors',s)
 if a in('dsolve','desolve','ode')or "y'" in s or 'dy/dx' in s:
  b=_f('fepkde')
  if b is not None and hasattr(b,'ode_steps'):
   r=b.ode_steps(s,env=env,angle_mode=angle_mode)
   if r and r.get('has_steps'):return r
  return _no('Differential Equation',s)
 if a=='analyze' and args:
  b=_f('fepkst')
  if b is not None and hasattr(b,'analyze_func'):
   an=b.analyze_func(args[0],angle_mode=angle_mode)
   if an and an.get('ok'):return _ok('Function Analysis',s,'Domain: '+an['domain'],[_st(l,vs,None,vs)for l,vs,_ in an['rows']],['Function Analysis'])
  return _no('Analyze',s)
 if a in('solve','csolve')and args:
  a0=args[0].strip()
  if a0.startswith('[')and a0.endswith(']'):
   e=_split(a0[1:-1],',')
   if len(e)==2:
    r=_sys2_steps(e[0],e[1],method_idx)
    if r:return r
  if len(args)>=2 and '=' in args[0]and '=' in args[1]:
   r=_sys2_steps(args[0],args[1],method_idx)
   if r:return r
  v=args[1].strip()if len(args)>=2 and not any(c in args[1]for c in '=<>')else None
  if any(o in a0 for o in('<=','>=','<','>')):
   r=_ineq_steps(a0,angle_mode)
   if r:return r
  r=_eq_steps(a0 if '=' in a0 else a0+' = 0',v,method_idx,angle_mode)
  if r:return r
 for f in(';',','):
  if f in s:
   d=_split(s,f)
   if len(d)==2 and '=' in d[0]and '=' in d[1]:
    r=_sys2_steps(d[0],d[1],method_idx)
    if r:return r
 if any(o in s for o in('<=','>=','<','>')):
  r=_ineq_steps(s,angle_mode)
  if r:return r
 if '=' in s:
  r=_eq_steps(s,None,method_idx,angle_mode)
  if r:return r
 d=_split(s,'/')
 if len(d)==2:
  r=poly_div_steps(d[0],d[1],None,method_idx)
  if r and r.get('has_steps'):return r
 return _no('',s)

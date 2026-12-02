import gc;import math;import sys;_PI=math.pi;_E=math.e;_m=False;_g=False;_d=0;_b=None;_c=None
def _a(b):
 a=False
 for m in b:
  if sys.modules.get(m)is not None:del sys.modules[m];a=True
 if a:gc.collect()
def _n():
 global _m
 if 'fecas' in sys.modules:return sys.modules.get('fecore'),sys.modules.get('fecas')
 if _m:return sys.modules.get('fecore'),None
 try:import fecore
 except ImportError:fecore=None
 try:import fecas
 except Exception:fecas=None;_m=True
 return fecore,fecas
def _s2d(t):
 if _g:return('__s2d__',str(t))
 try:import feparse;import fefmt;return fefmt.to_2d(feparse.parse_expr(str(t)))
 except Exception:return('sym',str(t))
def _ceval(s,am='rad'):
 if _c and _b and _norm(s).replace(' ','')==_b:return _c
 b=getattr(gc,'mem_free',None)is not None
 if b:_a(('festfac','festalg','festcal','festlim','fenum'))
 _,c=_n();a=None
 if c is not None:
  try:
   r=c.eval_cas(s,simplify=True,angle_mode=am,want_forms=False)
   if r.get('ok')and r.get('exact'):a=r['exact']
  except Exception:pass
 if b:_a(('fecas','fesimp','fefac','fealg','fediff','fecalc','felim','fefmt','feparse','febase','fecore'))
 return a
def _st(rule,text,bef,aft,sub=None):return{'rule':rule,'text':text,'before_2d':_s2d(bef)if bef is not None else None,'after_2d':_s2d(aft),'expr_str':str(aft),'substeps':sub if sub else[]}
def _no(title='',prob='',msg='No steps for this one'):return{'has_steps':False,'title':title,'problem_2d':_s2d(prob)if prob else('sym',''),'answer_2d':('sym',msg),'answer_str':'','steps':[],'methods':[],'method_idx':0}
def _ok(title,prob,ans,steps,methods=None,mi=0):return{'has_steps':True,'title':title,'problem_2d':_s2d(prob),'answer_2d':_s2d(ans),'answer_str':str(ans),'steps':steps,'methods':methods if methods else[title],'method_idx':mi}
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
 import fenum;v=fenum.eval_float(str(expr),vm,angle_mode=am)
 if v is not None:return v
 a=sys.modules.get('fecas')
 if a is not None:
  try:
   r=a.eval_num(expr,vm or{},angle_mode=am)
   if r is not None and not(math.isnan(r)or math.isinf(r)):return float(r)
  except Exception:pass
 return None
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
def _w(a,b):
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
   b=_w(m,mon)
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
def _s():import festfac;return festfac
def _p():import festalg;return festalg
def _q():import festcal;return festcal
def _o():import festlim;return festlim
def factor_steps(expr_str):return _s().factor_steps(expr_str)
def poly_div_steps(ns,ds,var=None,mi=0):return _s().poly_div_steps(ns,ds,var,mi)
def _eq_steps(eq_s,var=None,mi=0,am="rad"):return _p()._eq_steps(eq_s,var,mi,am)
def _ineq_steps(is_,am="rad"):return _p()._ineq_steps(is_,am)
def _sys2_steps(e1,e2,mi=0):return _p()._sys2_steps(e1,e2,mi)
def deriv_steps(ex,v="x",order=1,am="rad"):return _q().deriv_steps(ex,v,order,am)
def integral_steps(ex,v="x",lo=None,hi=None,am="rad"):return _q().integral_steps(ex,v,lo,hi,am)
def limit_steps(ex,v="x",tgt="0",direc=None,am="rad"):return _o().limit_steps(ex,v,tgt,direc,am)
def _fb_sum(ts,v,lo,hi):return _o()._fb_sum(ts,v,lo,hi)
def _fb_taylor(ex,v="x",ctr="0",ord_s="4",am="rad"):return _o()._fb_taylor(ex,v,ctr,ord_s,am)
def _i(a):
 if a in sys.modules:return sys.modules[a]
 try:return __import__(a)
 except ImportError:return None
def _f(d,e):
 if not isinstance(d,dict):return d
 uniq={}
 def collect(obj):
  if isinstance(obj,tuple)and len(obj)==2 and obj[0]=='__s2d__':uniq[obj[1]]=None;return
  if isinstance(obj,dict):
   for k in('problem_2d','answer_2d','before_2d','after_2d'):
    v=obj.get(k)
    if isinstance(v,tuple)and len(v)==2 and v[0]=='__s2d__':uniq[v[1]]=None
   for k in('steps','substeps'):
    a=obj.get(k)
    if a:
     for b in a:collect(b)
 collect(d)
 if not uniq:return d
 c={}
 try:
  import feparse
  for b in uniq:
   try:c[b]=feparse.parse_expr(b)
   except Exception:c[b]=None
 except Exception:pass
 if e:_a(('feparse','febase'))
 specs={}
 try:
  import fefmt
  for b in uniq:
   a=c.get(b)
   try:specs[b]=fefmt.to_2d(a)if a is not None else('sym',b)
   except Exception:specs[b]=('sym',b)
 except Exception:
  for b in uniq:specs[b]=('sym',b)
 c=None
 if e:_a(('fefmt','febase','fecore'))
 def replace(obj):
  if isinstance(obj,dict):
   for k in('problem_2d','answer_2d','before_2d','after_2d'):
    v=obj.get(k)
    if isinstance(v,tuple)and len(v)==2 and v[0]=='__s2d__':obj[k]=specs.get(v[1],('sym',v[1]))
   for k in('steps','substeps'):
    a=obj.get(k)
    if a:
     for b in a:replace(b)
 replace(d);return d
def _j(i,g,b,a):
 s=_norm(i).strip()
 if not s:return _no()
 d,args=_pcall(s)
 if d=='factor' and args:return factor_steps(args[0])
 if d in('quo','rem','div','polydiv')and args and len(args)>=2:return poly_div_steps(args[0],args[1],args[2]if len(args)>=3 else None,b)
 if d in('diff','deriv','d/dx')and args:return deriv_steps(args[0],args[1]if len(args)>=2 else 'x',int(float(args[2]))if len(args)>=3 else 1,a)
 if d in('integrate','int')and args:v=args[1]if len(args)>=2 else 'x';return integral_steps(args[0],v,args[2]if len(args)>=4 else None,args[3]if len(args)>=4 else None,a)
 if d in('limit','lim')and args and len(args)>=3:return limit_steps(args[0],args[1],args[2],args[3]if len(args)>=4 else None,a)
 if d in('sum','sigma','conv','ioc','taylor','series','taylor_sigma','seq'):
  e=_i('fepksr')
  if e is not None and hasattr(e,'series_steps'):
   r=e.series_steps(s,env=g,angle_mode=a)
   if r and r.get('has_steps'):return r
  if d in('sum','sigma')and args and len(args)==4:return _fb_sum(args[0],args[1],args[2],args[3])
  if d in('taylor','series')and args:return _fb_taylor(args[0],args[1]if len(args)>=2 else 'x',args[2]if len(args)>=3 else '0',args[3]if len(args)>=4 else '4',a)
  return _no('Series',s)
 if d in('dot','cross','norm','proj','angle','line2p','lines','plane','vel','utangent','tanline','arclen','curvature','grad','gradient','partial','dblint'):
  e=_i('fepkvc')
  if e is not None and hasattr(e,'vector_steps'):
   r=e.vector_steps(s,env=g,angle_mode=a)
   if r and r.get('has_steps'):return r
  return _no('Vectors',s)
 if d in('dsolve','desolve','ode')or "y'" in s or 'dy/dx' in s:
  e=_i('fepkde')
  if e is not None and hasattr(e,'ode_steps'):
   r=e.ode_steps(s,env=g,angle_mode=a)
   if r and r.get('has_steps'):return r
  return _no('Differential Equation',s)
 if d=='analyze' and args:
  e=_i('fepkst')
  if e is not None and hasattr(e,'analyze_func'):
   an=e.analyze_func(args[0],angle_mode=a)
   if an and an.get('ok'):return _ok('Function Analysis',s,'Domain: '+an['domain'],[_st(l,vs,None,vs)for l,vs,_ in an['rows']],['Function Analysis'])
  return _no('Analyze',s)
 if d in('solve','csolve')and args:
  a0=args[0].strip()
  if a0.startswith('[')and a0.endswith(']'):
   h=_split(a0[1:-1],',')
   if len(h)==2:
    r=_sys2_steps(h[0],h[1],b)
    if r:return r
  if len(args)>=2 and '=' in args[0]and '=' in args[1]:
   r=_sys2_steps(args[0],args[1],b)
   if r:return r
  v=args[1].strip()if len(args)>=2 and not any(c in args[1]for c in '=<>')else None
  if any(o in a0 for o in('<=','>=','<','>')):
   r=_ineq_steps(a0,a)
   if r:return r
  r=_eq_steps(a0 if '=' in a0 else a0+' = 0',v,b,a)
  if r:return r
 for j in(';',','):
  if j in s:
   f=_split(s,j)
   if len(f)==2 and '=' in f[0]and '=' in f[1]:
    r=_sys2_steps(f[0],f[1],b)
    if r:return r
 if any(o in s for o in('<=','>=','<','>')):
  r=_ineq_steps(s,a)
  if r:return r
 if '=' in s:
  r=_eq_steps(s,None,b,a)
  if r:return r
 f=_split(s,'/')
 if len(f)==2:
  r=poly_div_steps(f[0],f[1],None,b)
  if r and r.get('has_steps'):return r
 return _no('',s)
def explain_steps(text,env=None,method_idx=0,angle_mode='rad',known_ans=None):
 global _g,_d,_b,_c;_d+=1;a=(_d==1);c=a and(getattr(gc,'mem_free',None)is not None)
 if a:_g=True;_b=_norm(text).replace(' ','')if known_ans else None;_c=str(known_ans)if known_ans else None
 try:b=_j(text,env,method_idx,angle_mode)
 finally:
  _d-=1
  if a:_g=False;_b=None;_c=None
 if a:
  if c:_a(('festfac','festalg','festcal','festlim','fepksr','fepkvc','fepkde','fepkst','fenum'))
  b=_f(b,c)
 return b

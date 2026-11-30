import math;import sys;_PI=math.pi;_E=math.e;_s={};_CAS_MISS=False
def _get_cas():
 global _CAS_MISS
 if 'fecas' in sys.modules:return sys.modules.get('fecore'),sys.modules.get('fecas')
 if _CAS_MISS:return sys.modules.get('fecore'),None
 try:import fecore
 except ImportError:fecore=None
 try:import fecas
 except ImportError:fecas=None;_CAS_MISS=True
 return fecore,fecas
def _spec2d(text):
 a,_=_get_cas()
 if a is not None:
  try:return a.to_2d(a.parse_expr(text))
  except Exception:pass
 return('sym',str(text))
def _gcd(a,b):
 a,b=abs(int(a)),abs(int(b))
 while b:a,b=b,a%b
 return a if a else 1
def _fmt_num(v,sig=6):
 if v is None:return '0'
 if isinstance(v,int):return str(v)
 if abs(v)<1e-11:return '0'
 a=round(v)
 if abs(v-a)<1e-9 and abs(a)<1000000000:return str(int(a))
 for q in range(2,25):
  p=round(v*q)
  if abs(v-p/q)<1e-8:
   g=_gcd(abs(int(p)),q);b,c=int(p)//g,q//g
   if c==1:return str(b)
   return '%d/%d'%(b,c)
 s=('%.'+str(sig)+'g')%v
 if 'e' not in s and 'E' not in s and '.' in s:s=s.rstrip('0').rstrip('.')
 return '0' if s=='-0' else s
def _f(c,term,first=False):
 if abs(c)<1e-10:return ''
 b=c<0;e=abs(c);d=_fmt_num(e)
 if not term:a=d
 else:a=term if d=='1' else(d+'*'+term)
 if first:return('-'+a)if b else a
 return(' - '+a)if b else(' + '+a)
def _q(s):s=str(s).strip();s=s.replace('\u2212','-').replace('\u2033',"''").replace('\u2032',"'");s=s.replace('\u00b7','*').replace('\u00d7','*').replace('\u03c0','pi');s=s.replace('d^2y/dx^2',"y''").replace('d2y/dx2',"y''");s=s.replace('dy/dx',"y'").replace('y(x)','y');return s
def _Q(s):
 a=[];n=len(s);i=0
 while i<n:
  c=s[i];a.append(c)
  if i+1<n:
   b=s[i+1]
   if(c.isdigit()or c==')')and(b.isalpha()or b=='('):
    if not(c.isdigit()and b in('e','E')and i+2<n and(s[i+2].isdigit()or s[i+2]in '+-')):a.append('*')
   elif c==')' and b.isdigit():a.append('*')
   elif c in('x','y')and b=='(':
    if i==0 or not s[i-1].isalpha():a.append('*')
   elif c=='x' and b=='y':
    if i==0 or not s[i-1].isalpha():a.append('*')
   elif c=='y' and b=='x':
    if i==0 or not s[i-1].isalpha():a.append('*')
  i+=1
 return ''.join(a)
def _T(a):s=_q(a);s=s.replace("y''",'_Y2_').replace("y'",'_Y1_');s=_Q(s);s=s.replace('^','**');return s
def _i(c,a='rad'):
 d=_T(c)
 try:code_obj=compile(d,'<ode>','eval')
 except Exception:return None
 scale=(_PI/180.0)if a=='deg' else 1.0;ns={'__builtins__':{},'pi':_PI,'e':_E,'sin':lambda u:math.sin(u*scale),'cos':lambda u:math.cos(u*scale),'tan':lambda u:math.tan(u*scale),'sec':lambda u:1.0/math.cos(u*scale),'csc':lambda u:1.0/math.sin(u*scale),'cot':lambda u:math.cos(u*scale)/math.sin(u*scale),'asin':math.asin,'acos':math.acos,'atan':math.atan,'arcsin':math.asin,'arccos':math.acos,'arctan':math.atan,'sqrt':math.sqrt,'abs':abs,'exp':math.exp,'ln':math.log,'log':lambda u,b=10.0:math.log(u)/math.log(b)}
 def ev(xv,yv=0.0,y1=0.0,y2=0.0):
  ns['x']=float(xv);ns['y']=float(yv);ns['_Y1_']=float(y1);ns['_Y2_']=float(y2)
  try:
   v=eval(code_obj,ns,{})
   if isinstance(v,complex):
    if abs(v.imag)<1e-9:v=v.real
    else:return None
   v=float(v)
   if math.isnan(v)or math.isinf(v):return None
   return v
  except Exception:return None
 return ev
def _split_top(s,sep):
 a=[];b=0;c=0
 for i,d in enumerate(s):
  if d in '([{':b+=1
  elif d in ')]}':b-=1
  elif b==0 and d==sep:a.append(s[c:i].strip());c=i+1
 a.append(s[c:].strip());return a
def slope_at(ode_str,x,y,angle_mode='rad'):
 g=(str(ode_str),angle_mode);a=_s.get(g)
 if a is None:
  if len(_s)>24:_s.clear()
  s=_q(ode_str);d=_split_top(s,'=')
  if len(d)==2:
   e,f=d[0],d[1]
   if e.replace(' ','')=="y'":b=_i(f,angle_mode);a=('direct',b)
   elif f.replace(' ','')=="y'":b=_i(e,angle_mode);a=('direct',b)
   else:b=_i('('+e+')-('+f+')',angle_mode);a=('implicit',b)
  else:b=_i(s,angle_mode);a=('direct',b)
  _s[g]=a
 h,b=a
 if b is None:return None
 if h=='direct':return b(x,y,0.0,0.0)
 i=b(x,y,0.0,0.0);j=b(x,y,1.0,0.0)
 if i is None or j is None:return None
 c=j-i
 if abs(c)<1e-12:return None
 return-i/c
def _cas_eval(expr_str,angle_mode='rad'):
 _,a=_get_cas()
 if a is not None:
  try:
   r=a.eval_cas(expr_str,simplify=True,angle_mode=angle_mode)
   if r.get('ok')and r.get('exact'):return r['exact']
  except Exception:pass
 return None
def _y(a,c='x',b='rad'):
 d=_cas_eval('integrate(%s, %s)'%(a,c),b)
 if d is not None:
  r=d.strip()
  if r.endswith('+ C'):r=r[:-3].strip()
  elif r.endswith('+C'):r=r[:-2].strip()
  if 'integrate(' not in r and 'int(' not in r:return r
 return _N(a,c)
def _N(b,a='x'):
 s=b.replace(' ','').replace('\u2212','-')
 try:
  c=float(s)
  if abs(c)<1e-12:return '0'
  f=_fmt_num(c);return a if f=='1' else('-'+a if f=='-1' else f+'*'+a)
 except Exception:pass
 if s==a:return '%s^2/2'%a
 if s=='-'+a:return '-%s^2/2'%a
 if s=='1/'+a:return 'ln(abs(%s))'%a
 if s=='-1/'+a:return '-ln(abs(%s))'%a
 if s=='1/'+a+'^2':return '-1/'+a
 if s=='-1/'+a+'^2':return '1/'+a
 if s=='1/(1+'+a+'^2)' or s=='1/('+a+'^2+1)':return 'arctan(%s)'%a
 if s=='sin('+a+')':return '-cos(%s)'%a
 if s=='cos('+a+')':return 'sin(%s)'%a
 if s=='e^'+a or s=='exp('+a+')':return 'e^'+a
 if s=='e^(-'+a+')' or s=='exp(-'+a+')':return '-e^(-%s)'%a
 if s.startswith(a+'^'):
  try:
   n=float(s[len(a)+1:])
   if abs(n+1.0)<1e-9:return 'ln(abs(%s))'%a
   e=_fmt_num(n+1.0);return '%s^%s/%s'%(a,e,e)
  except Exception:pass
 if s.endswith('*'+a):
  try:c=float(s[:-len(a)-1]);return _f(c/2.0,a+'^2',first=True)
  except Exception:pass
 if s.endswith('/'+a):
  try:c=float(s[:-len(a)-1]);return _f(c,'ln(abs(%s))'%a,first=True)
  except Exception:pass
 if s.startswith('e^(')and s.endswith(')'):
  d=s[3:-1]
  if d.endswith('*'+a):
   try:
    k=float(d[:-len(a)-1])
    if abs(k)>1e-12:return _f(1.0/k,'e^(%s*%s)'%(_fmt_num(k),a),first=True)
   except Exception:pass
 return None
def _I(a,b='rad'):r=_cas_eval('simplify(%s)'%a,b);return r if r is not None else a
def _step(rule,text,before_str,after_str,substeps=None):return{'rule':rule,'text':text,'before_2d':_spec2d(before_str)if before_str is not None else None,'after_2d':_spec2d(after_str),'expr_str':after_str,'substeps':substeps if substeps else[]}
def _K(m):
 s=_q(m)
 for j in('dsolve(','desolve(','ode('):
  if s.lower().startswith(j)and s.endswith(')'):s=s[len(j):-1].strip();break
 d=[]
 for l in _split_top(s,';'):d.extend(_split_top(l,','))
 e=None;k={}
 for p in d:
  q=p.strip()
  if not q:continue
  if q in('x','y','t'):continue
  a=q.replace(' ','')
  if a.startswith("y'(")and '=' in a:
   b=a.find(')');c=a.find('=')
   if 0<b<c:
    f=a[3:b];g=a[c+1:];h=_i(f);i=_i(g)
    if h and i:
     n,o=h(0),i(0)
     if n is not None and o is not None:k['yp']=(n,o,f,g);continue
  if a.startswith('y(')and '=' in a:
   b=a.find(')');c=a.find('=')
   if 0<b<c:
    f=a[2:b];g=a[c+1:];h=_i(f);i=_i(g)
    if h and i:
     n,o=h(0),i(0)
     if n is not None and o is not None:k['y']=(n,o,f,g);continue
  if e is None:e=q
 return e,k
def _H(F):
 n=(0.3,1.1,-0.7,2.0);d,e,f=[],[],[]
 for xv in n:
  k=F(xv,0.0,0.0,0.0);o=F(xv,1.0,0.0,0.0);l=F(xv,0.0,1.0,0.0);m=F(xv,0.0,0.0,1.0);g=F(xv,2.0,-1.5,0.5)
  if None in(k,o,l,m,g):return None
  p=o-k;q=l-k;r=m-k;h=k+2.0*p-1.5*q+0.5*r
  if abs(g-h)>1e-6*(1.0+abs(h)):return None
  d.append(r);e.append(q);f.append(p)
 if abs(d[0])<1e-10:return None
 for i in(d,e,f):
  s=i[0]
  for v in i[1:]:
   if abs(v-s)>1e-6*(1.0+abs(s)):return None
 a,b,c=d[0],e[0],f[0]
 if a<0:a,b,c=-a,-b,-c;j=lambda xv:F(xv,0.0,0.0,0.0)
 else:j=lambda xv:-F(xv,0.0,0.0,0.0)
 return(a,b,c,j)
def _j(g_fn):
 xs=(0.0,0.5,1.0,-0.5,1.7,2.3);ys=[g_fn(x)for x in xs]
 if any(y is None for y in ys):return None
 if all(abs(y)<1e-9 for y in ys):return('zero',)
 c=g_fn(0.0);e=g_fn(1.0);d=g_fn(-1.0)
 if None not in(c,e,d):
  i=c;f=0.5*(e+d)-c;g=0.5*(e-d);b=True
  for x,y in zip(xs,ys):
   if abs((i+g*x+f*x*x)-y)>1e-6*(1.0+abs(y)):b=False;break
  if b:h=2 if abs(f)>1e-8 else(1 if abs(g)>1e-8 else 0);return('poly',[i,g,f][:h+1])
 if abs(c)>1e-9 and c*e>0:
  m=math.log(e/c);k=c;b=True
  for x,y in zip(xs,ys):
   a=k*math.exp(m*x)
   if abs(a-y)>1e-5*(1.0+abs(y)):b=False;break
  if b:return('exp',k,m)
 for w in(1.0,2.0,3.0,4.0,0.5,_PI,2.0*_PI):
  A=g_fn(0.0);B=g_fn(_PI/(2.0*w))
  if A is None or B is None:continue
  b=True
  for x,y in zip(xs,ys):
   a=A*math.cos(w*x)+B*math.sin(w*x)
   if abs(a-y)>1e-5*(1.0+abs(y)):b=False;break
  if b:return('trig',A,B,w)
 return None
def _B(a,x):
 b=a[0]
 if b=='exp':r=a[1];v=math.exp(r*x);return(v,r*v)
 if b=='xexp':r=a[1];e=math.exp(r*x);return(x*e,(1.0+r*x)*e)
 if b=='ecos':f,d=a[1],a[2];e=math.exp(f*x);c,s=math.cos(d*x),math.sin(d*x);return(e*c,e*(f*c-d*s))
 if b=='esin':f,d=a[1],a[2];e=math.exp(f*x);c,s=math.cos(d*x),math.sin(d*x);return(e*s,e*(f*s+d*c))
 return(0.0,0.0)
def _J(a):
 b=a[0]
 if b=='exp':
  r=a[1]
  if abs(r)<1e-10:return '1'
  d=_fmt_num(r)
  if d=='1':return 'e^x'
  if d=='-1':return 'e^(-x)'
  return 'e^(%s*x)'%d
 if b=='xexp':
  r=a[1]
  if abs(r)<1e-10:return 'x'
  d=_fmt_num(r)
  if d=='1':return 'x*e^x'
  if d=='-1':return 'x*e^(-x)'
  return 'x*e^(%s*x)'%d
 if b in('ecos','esin'):
  g,i=a[1],a[2];j='cos' if b=='ecos' else 'sin';h=_fmt_num(i);f='x' if h=='1' else(h+'*x');c='%s(%s)'%(j,f)
  if abs(g)<1e-10:return c
  e=_fmt_num(g);k='e^x' if e=='1' else('e^(-x)' if e=='-1' else 'e^(%s*x)'%e);return k+'*'+c
 return '0'
def _M(u,a,b,c,V,y,N='rad'):
 g=_j(V)
 if g is None:return None
 h=[];D=_f(a,'r^2',True)+_f(b,'r',False)+_f(c,'',False);n=D+' = 0';h.append(_step('Characteristic equation','Replace y\'\', y\', y with r^2, r, 1',u,n));s=b*b-4.0*a*c;z=_fmt_num(s)
 if s>1e-9:sd=math.sqrt(s);r1=(-b+sd)/(2.0*a);r2=(-b-sd)/(2.0*a);am,an=_fmt_num(r1),_fmt_num(r2);h.append(_step('Solve characteristic equation','Discriminant = %s > 0 (two distinct real roots)'%z,n,'r = %s, %s'%(am,an)));W,X=('exp',r1),('exp',r2);F=[r1,r2]
 elif abs(s)<=1e-9:r=-b/(2.0*a);Y=_fmt_num(r);h.append(_step('Solve characteristic equation','Discriminant = 0 (repeated real root)',n,'r = %s'%Y));W,X=('exp',r),('xexp',r);F=[r,r]
 else:
  T=-b/(2.0*a);Z=math.sqrt(-s)/(2.0*a);G,H=_fmt_num(T),_fmt_num(Z)
  if abs(T)<1e-10:B='r = +-%s*i'%H
  else:B='r = %s +- %s*i'%(G,H)
  h.append(_step('Solve characteristic equation','Discriminant = %s < 0 (complex conjugate roots)'%z,n,B));W,X=('ecos',T,Z),('esin',T,Z);F=[]
 R,S=_J(W),_J(X);l=('C1' if R=='1' else 'C1*'+R)+' + '+('C2' if S=='1' else 'C2*'+S)
 if s<-1e-9 and abs(-b/(2.0*a))>1e-10:T=-b/(2.0*a);Z=math.sqrt(-s)/(2.0*a);G,H=_fmt_num(T),_fmt_num(Z);U='e^x' if G=='1' else('e^(-x)' if G=='-1' else 'e^(%s*x)'%G);t='x' if H=='1' else H+'*x';l='%s*(C1*cos(%s) + C2*sin(%s))'%(U,t,t)
 elif abs(s)<=1e-9 and abs(-b/(2.0*a))>1e-10:r=-b/(2.0*a);Y=_fmt_num(r);U='e^x' if Y=='1' else('e^(-x)' if Y=='-1' else 'e^(%s*x)'%Y);l='(C1 + C2*x)*'+U
 h.append(_step('Homogeneous solution','Write the complementary solution y_h',None,'y_h = '+l));q=lambda x:(0.0,0.0);f=''
 if g[0]=='poly':
  C=g[1];L=len(C)-1;mult=0
  if abs(c)<1e-10:mult=2 if abs(b)<1e-10 else 1
  sz=L+1;M=[[0.0]*(sz+1)for _ in range(sz)]
  for k in range(sz):M[k][sz]=C[k]
  for j in range(sz):
   p=j+mult
   if p<=L:M[p][j]+=c
   if p-1>=0 and p-1<=L:M[p-1][j]+=b*p
   if p-2>=0 and p-2<=L:M[p-2][j]+=a*p*(p-1)
  sol=_L(M,sz)
  if sol is None:return None
  d=[]
  for j in range(sz-1,-1,-1):
   p=j+mult;tm='' if p==0 else('x' if p==1 else 'x^%d'%p);I=_f(sol[j],tm,first=(len(d)==0))
   if I:d.append(I)
  f=''.join(d)if d else '0';h.append(_step('Particular solution (undetermined coefficients)','Match polynomial coefficients in a*y_p\'\' + b*y_p\' + c*y_p = g(x)',None,'y_p = '+f))
  def _yp_poly(x,_sol=sol,_m=mult):
   v,a=0.0,0.0
   for j,b in enumerate(_sol):
    p=j+_m;v+=b*(x**p)
    if p>0:a+=b*p*(x**(p-1))
   return(v,a)
  q=_yp_poly
 elif g[0]=='exp':
  k,m=g[1],g[2];aa=a*m*m+b*m+c;O=2.0*a*m+b
  if abs(aa)>1e-8:A=k/aa;s_pow=0
  elif abs(O)>1e-8:A=k/O;s_pow=1
  else:A=k/(2.0*a);s_pow=2
  ms=_fmt_num(m);U='e^x' if ms=='1' else('e^(-x)' if ms=='-1' else 'e^(%s*x)'%ms);xp='' if s_pow==0 else('x*' if s_pow==1 else 'x^2*');f=_f(A,xp+U,first=True);ab='Try y_p = A*%s%s'%(xp,U)+(' (resonance)' if s_pow>0 else '');h.append(_step('Particular solution (undetermined coefficients)',ab,None,'y_p = '+f))
  def _yp_exp(x,_A=A,_m=m,_sp=s_pow):
   e=math.exp(_m*x)
   if _sp==0:return(_A*e,_A*_m*e)
   if _sp==1:return(_A*x*e,_A*(1.0+_m*x)*e)
   return(_A*x*x*e,_A*(2.0*x+_m*x*x)*e)
  q=_yp_exp
 elif g[0]=='trig':
  A0,B0,w=g[1],g[2],g[3];d1=c-a*w*w;d2=b*w;ws=_fmt_num(w);t='x' if ws=='1' else(ws+'*x')
  if abs(d1)>1e-8 or abs(d2)>1e-8:
   E=d1*d1+d2*d2;C_c=(d1*A0-d2*B0)/E;S_c=(d2*A0+d1*B0)/E;d=[];pc=_f(C_c,'cos(%s)'%t,True)
   if pc:d.append(pc)
   ps=_f(S_c,'sin(%s)'%t,first=(len(d)==0))
   if ps:d.append(ps)
   f=''.join(d)if d else '0';h.append(_step('Particular solution (undetermined coefficients)','Try y_p = A*cos(%s) + B*sin(%s)'%(t,t),None,'y_p = '+f))
   def _yp_trig(x,_C=C_c,_S=S_c,_w=w):a,b=math.cos(_w*x),math.sin(_w*x);return(_C*a+_S*b,-_C*_w*b+_S*_w*a)
   q=_yp_trig
  else:
   S_c=A0/(2.0*a*w);C_c=-B0/(2.0*a*w);d=[];pc=_f(C_c,'x*cos(%s)'%t,True)
   if pc:d.append(pc)
   ps=_f(S_c,'x*sin(%s)'%t,first=(len(d)==0))
   if ps:d.append(ps)
   f=''.join(d)if d else '0';h.append(_step('Particular solution (resonance)','Try y_p = x*(A*cos(%s) + B*sin(%s))'%(t,t),None,'y_p = '+f))
   def _yp_res(x,_C=C_c,_S=S_c,_w=w):a,b=math.cos(_w*x),math.sin(_w*x);v=x*(_C*a+_S*b);c=(_C*a+_S*b)+x*(-_C*_w*b+_S*_w*a);return(v,c)
   q=_yp_res
 if f and f!='0':
  if f.startswith('-'):i='y = '+l+' - '+f[1:].lstrip()
  else:i='y = '+l+' + '+f
  h.append(_step('General solution','Combine y = y_h + y_p',None,i))
 else:i='y = '+l
 o=i
 if 'y' in y and 'yp' in y:
  x0,y0,at,au=y['y'];x1,aw,ax,ag=y['yp'];v1,aK=_B(W,x0);v2,aL=_B(X,x0);ay,_=q(x0);_,J=_B(W,x1);_,K=_B(X,x1);_,ah=q(x1);E=v1*K-v2*J
  if abs(E)>1e-10:
   P=y0-ay;Q=aw-ah;C1=(P*K-v2*Q)/E;C2=(v1*Q-P*J)/E;h.append(_step('Apply initial conditions','Substitute y(%s) = %s and y\'(%s) = %s to find C1, C2'%(at,au,ax,ag),i,'C1 = %s, C2 = %s'%(_fmt_num(C1),_fmt_num(C2)),));d=[];p1=_f(C1,R,True)
   if p1:d.append(p1)
   p2=_f(C2,S,first=(len(d)==0))
   if p2:d.append(p2)
   if f and f!='0':
    if not d:d.append(f)
    elif f.startswith('-'):d.append(' - '+f[1:].lstrip())
    else:d.append(' + '+f)
   o='y = '+(''.join(d)if d else '0');h.append(_step('Particular IVP solution','Substitute C1 and C2 into the general solution',None,o))
 return{'has_steps':True,'ok':True,'title':'Differential Equation (2nd-Order Linear)','problem_2d':_spec2d(u),'answer_2d':_spec2d(o),'answer_str':o,'steps':h,'methods':['Characteristic Equation'],'method_idx':0}
def _L(M,k):
 M=[list(row)for row in M]
 for a in range(k):
  c=a;b=abs(M[a][a])
  for r in range(a+1,k):
   if abs(M[r][a])>b:b=abs(M[r][a]);c=r
  if b<1e-12:return None
  M[a],M[c]=M[c],M[a];d=M[a][a]
  for j in range(a,k+1):M[a][j]/=d
  for r in range(k):
   if r!=a:
    f=M[r][a]
    for j in range(a,k+1):M[r][j]-=f*M[a][j]
 return[M[i][k]for i in range(k)]
def _x(e):
 s=_q(e);n=_split_top(s,'=')
 if len(n)!=2:return None
 o,p=n[0].strip(),n[1].strip();F=_i('('+o+')-('+p+')')
 if F is None:return None
 f,b_list,g=[],[],[];test_xs=(0.37,1.23,2.17,-0.81)
 for xv in test_xs:
  q=F(xv,0.0,0.0,0.0);z=F(xv,1.0,0.0,0.0);r=F(xv,0.0,1.0,0.0);l=F(xv,2.3,-1.7,0.0)
  if None in(q,z,r,l):return None
  t=r-q;A=z-q;m=q+2.3*A-1.7*t
  if abs(l-m)>1e-5*(1.0+abs(m)):return None
  if abs(t)<1e-10:return None
  f.append(t);b_list.append(A/t);g.append(-q/t)
 u=lambda xv:(F(xv,1.0,0.0,0.0)-F(xv,0.0,0.0,0.0))/(F(xv,0.0,1.0,0.0)-F(xv,0.0,0.0,0.0));w=lambda xv:-F(xv,0.0,0.0,0.0)/(F(xv,0.0,1.0,0.0)-F(xv,0.0,0.0,0.0));a=None
 if all(abs(v-b_list[0])<1e-6*(1.0+abs(b_list[0]))for v in b_list[1:]):
  x=b_list[0]
  if abs(x)<1e-10:a=('zero',0.0,'0','1')
  else:j=_fmt_num(x);c='e^x' if j=='1' else('e^(-x)' if j=='-1' else 'e^(%s*x)'%j);a=('const',x,j,c)
 if a is None:
  ks=[test_xs[i]*b_list[i]for i in range(len(test_xs))]
  if all(abs(v-ks[0])<1e-5*(1.0+abs(ks[0]))for v in ks[1:]):k=ks[0];b=_fmt_num(k);d=('1/x' if b=='1' else('-1/x' if b=='-1' else b+'/x'));c='x' if b=='1' else('1/x' if b=='-1' else 'x^'+b);a=('invx',k,d,c)
 if a is None:
  ks=[b_list[i]/test_xs[i]for i in range(len(test_xs))]
  if all(abs(v-ks[0])<1e-5*(1.0+abs(ks[0]))for v in ks[1:]):k=ks[0];d=_f(k,'x',True);h=k/2.0;y=_fmt_num(h);c='e^(x^2)' if y=='1' else('e^(-x^2)' if y=='-1' else 'e^(%s*x^2)'%y);a=('linx',k,d,c)
 if a is None:return None
 return(a,u,w,o,p)
def _n(l,O,p,e='rad'):
 I,Y,L,P,M=O;B,F,q,f=I;b=[]
 if B=='zero':
  n=M if P.replace(' ','')=="y'" else None
  if n is None:
   h=_j(L)
   if h and h[0]=='poly':n=_D(h[1])
   elif h and h[0]=='exp':n=_f(h[1],'e^(%s*x)'%_fmt_num(h[2]),True)
  if not n:return None
  J=_y(n,'x',e)
  if not J:return None
  b.append(_step('Direct integration','Integrate both sides with respect to x',l,'y = integrate(%s, x) + C'%n));c='y = %s + C'%J;b.append(_step('General solution','Evaluate the antiderivative',None,c));a=c
  if 'y' in p:
   E,N,w,y=p['y'];C=_i(J,e)
   if C is not None:
    Z=C(E)
    if Z is not None:i=N-Z;b.append(_step('Apply initial condition','Substitute y(%s) = %s'%(w,y),c,'C = '+_fmt_num(i)));K=_f(i,'',first=False);a='y = '+J+K;b.append(_step('Particular IVP solution','Substitute C into the general solution',None,a))
  return{'has_steps':True,'ok':True,'title':'Differential Equation (Direct Integration)','problem_2d':_spec2d(l),'answer_2d':_spec2d(a),'answer_str':a,'steps':b,'methods':['Direct Integration'],'method_idx':0}
 h=_j(L)
 if h is None:o=M if("y'" in P and 'y' not in M)else None
 else:o=_O(h)
 if o is None:return None
 u="y' + (%s)*y = %s"%(q,o)
 if not q.startswith('-'):u="y' + %s*y = %s"%(q,o)
 else:u="y' - %s*y = %s"%(q[1:],o)
 b.append(_step('Standard linear form','Write in the form y\' + P(x)*y = Q(x)',l,u));b.append(_step('Integrating factor','Compute mu(x) = e^(integrate(P(x), x))','P(x) = '+q,'mu(x) = '+f));t='(%s)*(%s)'%(f,o);b.append(_step('Multiply by integrating factor','Left side becomes d/dx[mu(x)*y]',None,'d/dx[(%s)*y] = %s'%(f,t)));d=None
 if h is not None and h[0]=='zero':d='0'
 elif B=='const' and h is not None:
  p0=F
  if h[0]=='poly':
   S=list(h[1])+[0.0,0.0];T=S[2]/p0;U=(S[1]-2.0*T)/p0;_=(S[0]-U)/p0;g=_D([_,U,T]);d='(%s)*(%s)'%(g,f);j='e^(-x)' if _fmt_num(p0)=='1' else('e^x' if _fmt_num(p0)=='-1' else 'e^(%s*x)'%_fmt_num(-p0));b.append(_step('Integrate both sides','Integrate mu(x)*Q(x) with respect to x',None,'(%s)*y = %s + C'%(f,d)));r=g+' + C*'+j if g!='0' else 'C*'+j;c='y = '+r;b.append(_step('Solve for y','Divide both sides by mu(x) = '+f,None,c));a=c
   if 'y' in p:E,N,w,y=p['y'];V=_+U*E+T*E*E;i=(N-V)*math.exp(p0*E);b.append(_step('Apply initial condition','Substitute y(%s) = %s'%(w,y),c,'C = '+_fmt_num(i)));v=_f(i,j,first=(g=='0'));a='y = '+(g if g!='0' else '')+v;b.append(_step('Particular IVP solution','Substitute C into the general solution',None,a))
   return{'has_steps':True,'ok':True,'title':'Differential Equation (1st-Order Linear)','problem_2d':_spec2d(l),'answer_2d':_spec2d(a),'answer_str':a,'steps':b,'methods':['Integrating Factor'],'method_idx':0}
  elif h[0]=='exp':
   k,m=h[1],h[2];z=p0+m;j='e^(-x)' if _fmt_num(p0)=='1' else('e^x' if _fmt_num(p0)=='-1' else 'e^(%s*x)'%_fmt_num(-p0))
   if abs(z)<1e-9:d=_f(k,'x',True);g=_f(k,'x*'+j,True);s=lambda x:k*x*math.exp(-p0*x)
   else:A=k/z;W=_fmt_num(m);Q='e^x' if W=='1' else('e^(-x)' if W=='-1' else 'e^(%s*x)'%W);X=_fmt_num(z);R='e^x' if X=='1' else('e^(-x)' if X=='-1' else 'e^(%s*x)'%X);d=_f(A,R,True);g=_f(A,Q,True);s=lambda x:A*math.exp(m*x)
   b.append(_step('Integrate both sides','Integrate mu(x)*Q(x) with respect to x',None,'(%s)*y = %s + C'%(f,d)));c='y = %s + C*%s'%(g,j);b.append(_step('Solve for y','Divide both sides by mu(x) = '+f,None,c));a=c
   if 'y' in p:E,N,w,y=p['y'];i=(N-s(E))*math.exp(p0*E);b.append(_step('Apply initial condition','Substitute y(%s) = %s'%(w,y),c,'C = '+_fmt_num(i)));v=_f(i,j,first=False);a='y = '+g+v;b.append(_step('Particular IVP solution','Substitute C into the general solution',None,a))
   return{'has_steps':True,'ok':True,'title':'Differential Equation (1st-Order Linear)','problem_2d':_spec2d(l),'answer_2d':_spec2d(a),'answer_str':a,'steps':b,'methods':['Integrating Factor'],'method_idx':0}
 if d is None:d=_y(t,'x',e)
 if d is None:return None
 b.append(_step('Integrate both sides','Integrate mu(x)*Q(x) with respect to x',None,'(%s)*y = %s + C'%(f,d)));r=_I('(%s + C)/(%s)'%(d,f),e);c='y = '+r;b.append(_step('Solve for y','Divide both sides by mu(x) = '+f,None,c));a=c
 if 'y' in p:
  E,N,w,y=p['y'];G=_i(f,e);D=_i(d,e)
  if G and D:
   m0,i0=G(E),D(E)
   if m0 is not None and i0 is not None:i=m0*N-i0;cs=_fmt_num(i);b.append(_step('Apply initial condition','Substitute y(%s) = %s'%(w,y),c,'C = '+cs));H=_I('(%s + (%s))/(%s)'%(d,cs,f),e);a='y = '+H;b.append(_step('Particular IVP solution','Substitute C into the general solution',None,a))
 return{'has_steps':True,'ok':True,'title':'Differential Equation (1st-Order Linear)','problem_2d':_spec2d(l),'answer_2d':_spec2d(a),'answer_str':a,'steps':b,'methods':['Integrating Factor'],'method_idx':0}
def _D(b):
 a=[]
 for p in range(len(b)-1,-1,-1):
  c=b[p];e='' if p==0 else('x' if p==1 else 'x^%d'%p);d=_f(c,e,first=(len(a)==0))
  if d:a.append(d)
 return ''.join(a)if a else '0'
def _O(b):
 if b[0]=='zero':return '0'
 if b[0]=='poly':return _D(b[1])
 if b[0]=='exp':k,m=b[1],b[2];d=_fmt_num(m);h='e^x' if d=='1' else('e^(-x)' if d=='-1' else 'e^(%s*x)'%d);return _f(k,h,True)
 if b[0]=='trig':
  A,B,w=b[1],b[2],b[3];e=_fmt_num(w);c='x' if e=='1' else(e+'*x');a=[];f=_f(A,'cos(%s)'%c,True)
  if f:a.append(f)
  g=_f(B,'sin(%s)'%c,first=(len(a)==0))
  if g:a.append(g)
  return ''.join(a)if a else '0'
 return None
def _p(fn,a='x'):
 xs=(0.5,1.0,1.5,2.0,-0.5);ys=[fn(x)for x in xs]
 if any(y is None for y in ys):return None
 if all(abs(y-ys[0])<1e-6*(1.0+abs(ys[0]))for y in ys[1:]):return('const',ys[0],_fmt_num(ys[0]))
 for p in(1,2,-1,-2,3):
  ks=[ys[i]/(xs[i]**p)for i in range(len(xs))]
  if all(abs(k-ks[0])<1e-6*(1.0+abs(ks[0]))for k in ks[1:]):
   k=ks[0]
   if p==1:s=_f(k,a,True)
   elif p>1:s=_f(k,'%s^%d'%(a,p),True)
   elif p==-1:s='%s/%s'%(_fmt_num(k),a)
   else:s='%s/%s^%d'%(_fmt_num(k),a,-p)
   return('pow',k,p,s)
 c,e,d=fn(0.0),fn(1.0),fn(-1.0)
 if None not in(c,e,d):
  p0=c;p2=0.5*(e+d)-c;p1=0.5*(e-d)
  if all(abs((p0+p1*x+p2*x*x)-y)<1e-6*(1.0+abs(y))for x,y in zip(xs,ys)):
   b=[]
   for f,l in((2,p2),(1,p1),(0,p0)):
    n='' if f==0 else(a if f==1 else '%s^%d'%(a,f));h=_f(l,n,first=(len(b)==0))
    if h:b.append(h)
   return('poly',(p0,p1,p2),''.join(b)if b else '0')
 if c is not None and e is not None and abs(c)>1e-9 and c*e>0:
  m=math.log(e/c);k=c
  if all(abs(k*math.exp(m*x)-y)<1e-5*(1.0+abs(y))for x,y in zip(xs,ys)):g=_fmt_num(m);o=('e^'+a)if g=='1' else(('e^(-%s)'%a)if g=='-1' else 'e^(%s*%s)'%(g,a));return('exp',k,m,_f(k,o,True))
 for j,f_tr in(('sin',math.sin),('cos',math.cos)):
  k=fn(1.0)/f_tr(1.0)if abs(f_tr(1.0))>1e-5 else None
  if k is not None and all(abs(k*f_tr(x)-y)<1e-5*(1.0+abs(y))for x,y in zip(xs,ys)):return(j,k,_f(k,'%s(%s)'%(j,a),True))
 return None
def _G(ode_eq,i,angle_mode='rad'):
 x0_t,y0_t=1.3,1.7;f00=slope_at(ode_eq,x0_t,y0_t,angle_mode)
 if f00 is None or abs(f00)<1e-11:x0_t,y0_t=2.1,0.9;f00=slope_at(ode_eq,x0_t,y0_t,angle_mode)
 if f00 is None or abs(f00)<1e-11:return None
 for E,F in((0.7,2.3),(-0.6,1.1),(2.4,-0.8),(1.9,2.5)):
  y=slope_at(ode_eq,E,F,angle_mode);z=slope_at(ode_eq,E,y0_t,angle_mode);A=slope_at(ode_eq,x0_t,F,angle_mode)
  if None in(y,z,A):return None
  if abs(y*f00-z*A)>1e-5*(1.0+abs(y*f00)):return None
 h_raw=lambda yv:slope_at(ode_eq,x0_t,yv,angle_mode);h1=h_raw(1.0)
 if h1 is None or abs(h1)<1e-10:h1=h_raw(2.0)
 if h1 is None or abs(h1)<1e-10:return None
 B=lambda yv:h_raw(yv)/h1 if h_raw(yv)is not None else None;g_fn=lambda xv:slope_at(ode_eq,xv,y0_t,angle_mode)*(h1/f00)if slope_at(ode_eq,xv,y0_t,angle_mode)is not None else None;s=_p(B,'y');p=_p(g_fn,'x')
 if s is None or p is None:return None
 q=s[0];l=p[-1]
 if q=='const':return None
 f=None;h=None;e=None
 if q=='pow':
  k_h,u=s[1],s[2]
  if abs(k_h-1.0)>1e-9:
   m=_p(lambda xv:g_fn(xv)*k_h if g_fn(xv)is not None else None,'x')
   if m is None:return None
   p=m;l=p[-1]
  if u==1:f='1/y';h='ln(abs(y))';e='exp'
  elif u==-1:f='y';h='y^2/2';e='sq'
  elif u==2:f='1/y^2';h='-1/y';e='inv'
  elif u==-2:f='y^2';h='y^3/3';e='cube'
  else:return None
 elif q=='poly':
  p0,G,H=s[1]
  if abs(G)<1e-9 and abs(p0-H)<1e-9 and abs(p0)>1e-9:
   if abs(p0-1.0)>1e-9:
    m=_p(lambda xv:g_fn(xv)*p0 if g_fn(xv)is not None else None,'x')
    if m is None:return None
    p=m;l=p[-1]
   f='1/(1 + y^2)';h='arctan(y)';e='tan'
  else:return None
 else:return None
 d=_y(l,'x',angle_mode)
 if not d:return None
 c=[];c.append(_step('Separate variables','Move all y terms with dy and all x terms with dx',ode_eq,'(%s)*dy = (%s)*dx'%(f,l),));c.append(_step('Integrate both sides','Take the antiderivative of each side',None,'integrate(%s, y) = integrate(%s, x) + C'%(f,l),));c.append(_step('Evaluate integrals','Compute both antiderivatives',None,'%s = %s + C'%(h,d),));j=_i(d,angle_mode)
 if e=='exp':
  a='y = C*e^(%s)'%d;c.append(_step('Solve for y','Exponentiate both sides (absorb +-e^C into C)',None,a));b=a
  if 'y' in i and j:
   v,t,n,o=i['y'];k=j(v)
   if k is not None:g=t*math.exp(-k);C=_fmt_num(g);c.append(_step('Apply initial condition','Substitute y(%s) = %s'%(n,o),a,'C = '+C));b='y = '+_f(g,'e^(%s)'%d,True);c.append(_step('Particular IVP solution','Substitute C into the general solution',None,b))
 elif e=='sq':
  w=_I('2*(%s)'%d,angle_mode);a='y^2 = %s + C'%w;c.append(_step('Multiply by 2','Isolate y^2 (absorb 2C into C)',None,a));b=a
  if 'y' in i and j:
   v,t,n,o=i['y'];k=j(v)
   if k is not None:g=t*t-2.0*k;C=_fmt_num(g);c.append(_step('Apply initial condition','Substitute y(%s) = %s'%(n,o),a,'C = '+C));D='-' if t<0 else '';r=_f(g,'',False);b='y = %ssqrt(%s%s)'%(D,w,r);c.append(_step('Particular IVP solution','Take the branch matching y(%s) = %s'%(n,o),None,b))
 elif e=='inv':
  a='y = -1/(%s + C)'%d;c.append(_step('Solve for y','Take the negative reciprocal of both sides',None,a));b=a
  if 'y' in i and j:
   v,t,n,o=i['y'];k=j(v)
   if k is not None and abs(t)>1e-10:g=-1.0/t-k;C=_fmt_num(g);c.append(_step('Apply initial condition','Substitute y(%s) = %s'%(n,o),a,'C = '+C));r=_f(g,'',False);b='y = -1/(%s%s)'%(d,r);c.append(_step('Particular IVP solution','Substitute C into the general solution',None,b))
 elif e=='cube':
  x=_I('3*(%s)'%d,angle_mode);a='y = (%s + C)^(1/3)'%x;c.append(_step('Solve for y','Multiply by 3 and take the cube root',None,a));b=a
  if 'y' in i and j:
   v,t,n,o=i['y'];k=j(v)
   if k is not None:g=t**3-3.0*k;c.append(_step('Apply initial condition','Substitute y(%s) = %s'%(n,o),a,'C = '+_fmt_num(g)));b='y = (%s%s)^(1/3)'%(x,_f(g,'',False));c.append(_step('Particular IVP solution','Substitute C into the general solution',None,b))
 elif e=='tan':
  a='y = tan(%s + C)'%d;c.append(_step('Solve for y','Take tangent of both sides',None,a));b=a
  if 'y' in i and j:
   v,t,n,o=i['y'];k=j(v)
   if k is not None:g=math.atan(t)-k;c.append(_step('Apply initial condition','Substitute y(%s) = %s'%(n,o),a,'C = '+_fmt_num(g)));b='y = tan(%s%s)'%(d,_f(g,'',False));c.append(_step('Particular IVP solution','Substitute C into the general solution',None,b))
 else:b='%s = %s + C'%(h,d)
 return{'has_steps':True,'ok':True,'title':'Differential Equation (Separable)','problem_2d':_spec2d(ode_eq),'answer_2d':_spec2d(b),'answer_str':b,'steps':c,'methods':['Separation of Variables'],'method_idx':0}
def ode_steps(text,env=None,angle_mode='rad'):
 a,d=_K(text)
 if not a:return{'has_steps':False,'ok':False,'error':'Invalid ODE','steps':[]}
 h=_split_top(a,'=')
 if len(h)!=2:return{'has_steps':False,'ok':False,'error':'ODE must contain =','steps':[]}
 k,l=h[0],h[1];F=_i('('+k+')-('+l+')',angle_mode)
 if F is None:return{'has_steps':False,'ok':False,'error':'Could not parse ODE','steps':[]}
 if "y''" in a:
  i=_H(F)
  if i is not None:
   c=_M(a,i[0],i[1],i[2],i[3],d,angle_mode)
   if c is not None:return c
  return{'has_steps':False,'ok':False,'error':'Unsupported 2nd-order ODE','steps':[]}
 if "y'" in a:
  b=_x(a)
  if b is not None:
   f,m,j,_,_=b;g=_j(j);e=(g is not None and g[0]=='zero')
   if f[0]=='zero':
    c=_n(a,b,d,angle_mode)
    if c is not None:return c
   elif not e:
    c=_n(a,b,d,angle_mode)
    if c is not None:return c
   else:
    c=_G(a,d,angle_mode)
    if c is not None:return c
    c=_n(a,b,d,angle_mode)
    if c is not None:return c
  c=_G(a,d,angle_mode)
  if c is not None:return c
 return{'has_steps':False,'ok':False,'error':'No ODE method matched','steps':[]}
def solve_ode(text,env=None,angle_mode='rad'):return ode_steps(text,env=env,angle_mode=angle_mode)
def _register_cmds():
 _,b=_get_cas()
 if b is not None and hasattr(b,'register_pack_cmd'):
  def _cmd_dsolve(args,env=None,angle_mode='rad'):
   c=', '.join(str(a)for a in args)if isinstance(args,(list,tuple))else str(args);b=ode_steps(c,env=env,angle_mode=angle_mode)
   if not b.get('ok'):return{'ok':False,'error':b.get('error','Could not solve ODE')}
   return{'ok':True,'exact':b['answer_str'],'approx':None,'spec2d':b['answer_2d'],'steps_res':b}
  for c in('dsolve','desolve'):
   try:b.register_pack_cmd(c,_cmd_dsolve)
   except Exception:pass
_register_cmds()

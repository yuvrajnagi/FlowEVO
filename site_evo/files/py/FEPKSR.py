import math;import sys;_PI=math.pi;_E=math.e;_INF=float('inf');_CAS_MISS=False
def _get_cas():
 global _CAS_MISS
 if 'fecas' in sys.modules:return sys.modules.get('fecore'),sys.modules.get('fecas')
 if _CAS_MISS:return sys.modules.get('fecore'),None
 try:import fecore
 except ImportError:fecore=None
 try:import fecas
 except Exception:fecas=None;_CAS_MISS=True
 return fecore,fecas
def _spec2d(text):
 try:import fecore;return fecore.to_2d(fecore.parse_expr(text))
 except Exception:return('sym',str(text))
def _gcd(a,b):
 a,b=abs(int(a)),abs(int(b))
 while b:a,b=b,a%b
 return a if a else 1
def _x(n):
 n=int(round(n))
 if n<0:return float('nan')
 if n>170:return _INF
 r=1.0
 for i in range(2,n+1):r*=i
 return r
def _fmt_num(v,sig=6):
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
def _split_top(s,sep=','):
 a,b,c=[],0,0
 for i,d in enumerate(s):
  if d in '([{':b+=1
  elif d in ')]}':b-=1
  elif b==0 and d==sep:a.append(s[c:i].strip());c=i+1
 a.append(s[c:].strip());return a
def _q(c):
 s=str(c).strip();s=s.replace('\u2212','-').replace('\u03c0','pi').replace('\u221e','oo')
 while '!' in s:
  b=s.find('!')
  if b==0:break
  if s[b-1]==')':
   d=1;j=b-2
   while j>=0 and d>0:
    if s[j]==')':d+=1
    elif s[j]=='(':d-=1
    j-=1
   a=j+1;g=s[a:b];s=s[:a]+'_F'+g+s[b+1:]
  else:
   j=b-1
   while j>=0 and(s[j].isalnum()or s[j]=='_'):j-=1
   a=j+1;g=s[a:b];s=s[:a]+'_F('+g+')'+s[b+1:]
 f=[];n=len(s)
 for i,h in enumerate(s):
  f.append(h)
  if i+1<n:
   e=s[i+1]
   if(h.isdigit()or h==')')and(e.isalpha()or e=='(' or e=='_'):
    if not(h.isdigit()and e in('e','E')and i+2<n and(s[i+2].isdigit()or s[i+2]in '+-')):f.append('*')
   elif h==')' and e.isdigit():f.append('*')
 return ''.join(f).replace('^','**')
def _f(a,d=('n',)):
 c=_q(a)
 try:code_obj=compile(c,'<ser>','eval')
 except Exception:return None
 ns={'__builtins__':{},'pi':_PI,'e':_E,'_F':_x,'factorial':_x,'sin':math.sin,'cos':math.cos,'tan':math.tan,'asin':math.asin,'acos':math.acos,'atan':math.atan,'arcsin':math.asin,'arccos':math.acos,'arctan':math.atan,'sqrt':math.sqrt,'abs':abs,'exp':math.exp,'ln':math.log,'log':lambda u,b=10.0:math.log(u)/math.log(b)}
 def ev(val_map):
  for k,v in val_map.items():
   if isinstance(v,int)or(isinstance(v,float)and v==int(v)and abs(v)<1e12):ns[k]=int(v)
   else:ns[k]=float(v)
  try:
   r=eval(code_obj,ns,{})
   if isinstance(r,complex):
    if abs(r.imag)<1e-9:r=r.real
    else:return None
   r=float(r)
   if math.isnan(r):return None
   return r
  except OverflowError:return _INF
  except Exception:return None
 return ev
def _step(rule,text,before_str,after_str,substeps=None):return{'rule':rule,'text':text,'before_2d':_spec2d(before_str)if before_str is not None else None,'after_2d':_spec2d(after_str),'expr_str':after_str,'substeps':substeps if substeps else[]}
def _j(a,c,d):
 s=str(a);b=[];i=0;n=len(s);g=len(c)
 while i<n:
  if s.startswith(c,i):
   e=(i==0)or not(s[i-1].isalnum()or s[i-1]=='_');f=(i+g==n)or not(s[i+g].isalnum()or s[i+g]=='_')
   if e and f:b.append('('+str(d)+')');i+=g;continue
  b.append(s[i]);i+=1
 return ''.join(b)
def _p(i,c='n',j=1):
 s=(20,40,80,160,400,1000);a=[]
 for k in s:
  v=i({c:max(j,k)})
  if v is None:continue
  if math.isinf(v):return('inf',1 if v>0 else-1)
  a.append(v)
 if len(a)<3:
  l=[]
  for k in(5,10,15,25,40,60,100):
   v=i({c:max(j,k)})
   if v is not None and not math.isinf(v):l.append(v)
  a=l
 if len(a)<3:return('inf',1)
 if abs(a[-1])<1e-10 and abs(a[-2])<1e-8:return('finite',0.0)
 b=i({c:100});d=i({c:101})
 if b is not None and d is not None and not math.isinf(b)and not math.isinf(d):
  if abs(b-d)>1e-3*(1.0+abs(b)+abs(d))and abs(b)>1e-4:
   m=i({c:1000});e=i({c:10000})
   if m is not None and e is not None and not math.isinf(e):
    if abs(e)<abs(m)<abs(b)and abs(e)<0.9*abs(m):return('finite',0.0)
    if abs(e)<1e-4:return('finite',0.0)
   return('dne',None)
 if abs(a[-1])>1e8 and abs(a[-1])>2.0*abs(a[-2]):return('inf',1 if a[-1]>0 else-1)
 if abs(a[-1])<0.05 and abs(a[-1])<abs(a[-2])<abs(a[-3]):
  n=i({c:100000});f=i({c:10000000})
  if n is not None and f is not None and not math.isinf(f):
   if abs(f)<0.8*abs(n)and abs(f)<0.15:return('finite',0.0)
   if abs(f-n)<1e-5*(1.0+abs(f)):return('finite',0.0 if abs(f)<1e-6 else f)
 if abs(a[-1]-a[-2])<1e-2*(1.0+abs(a[-1])):
  g=i({c:1000000})
  if g is not None and not math.isinf(g)and abs(g-a[-1])<0.05*(1.0+abs(g)):h=g
  else:
   o=i({c:400});r=i({c:1000})
   if o is not None and r is not None and not math.isinf(o)and not math.isinf(r):h=(1000.0*r-400.0*o)/600.0
   else:h=a[-1]
  if abs(h)<1e-5:return('finite',0.0)
  for q in range(1,25):
   p=round(h*q)
   if abs(h-p/q)<1e-4*(1.0+abs(h)):return('finite',p/q)
  return('finite',h)
 if abs(a[-1])>abs(a[-2])>abs(a[-3])and abs(a[-1])>10.0:return('inf',1 if a[-1]>0 else-1)
 return('dne',None)
def convergence_test(term_expr,var='n',start=1,end=None):
 y=str(term_expr).strip();start_i=int(round(float(start)))
 if end is not None and str(end).strip().lower()not in('oo','inf','+oo','infinity','\u221e'):
  z=int(round(float(end)));w=_f(y,(var,))
  if w is None:return{'ok':False,'has_steps':False,'error':'Invalid term'}
  if z-start_i<=200:
   T=0.0;A=[]
   for k in range(start_i,z+1):
    vk=w({var:k})
    if vk is None:return{'ok':False,'has_steps':False,'error':'Undefined term at %s=%d'%(var,k)}
    T+=vk
    if len(A)<4:A.append(_fmt_num(vk))
   I=_fmt_num(T);Z=' + ...' if(z-start_i+1)>4 else '';e='sum(%s, %s, %d, %d)'%(y,var,start_i,z);a=[_step('Expand finite sum','Substitute %s = %d..%d'%(var,start_i,z),e,' + '.join(A)+Z),_step('Add terms','Compute exact sum',None,I)];return{'ok':True,'has_steps':True,'converges':True,'verdict':'converges','test':'Finite Sum','sum_str':I,'title':'Finite Sum','problem_2d':_spec2d(e),'answer_2d':_spec2d(I),'answer_str':I,'steps':a,'methods':['Direct Summation'],'method_idx':0}
 e='sum(%s, %s, %d, oo)'%(y,var,start_i);a=[];b=y
 if 'cos(' in b and 'pi' in b:
  for _ in('cos(%s*pi)'%var,'cos(pi*%s)'%var,'cos(%spi)'%var):
   if _ in b.replace(' ',''):b=b.replace(' ','').replace(_,'(-1)^%s'%var);a.append(_step('Rewrite alternating trig factor','cos(%s*pi) = (-1)^%s'%(var,var),y,b));break
 w=_f(b,(var,))
 if w is None:return{'ok':False,'has_steps':False,'error':'Could not parse series term','steps':[]}
 ratios=[]
 for k in range(max(start_i,1),max(start_i,1)+6):
  s=w({var:k});t=w({var:k+1})
  if s is None or t is None or abs(s)<1e-15 or math.isinf(s)or math.isinf(t):ratios=[];break
  ratios.append(t/s)
 if len(ratios)>=5 and all(abs(r-ratios[0])<1e-7*(1.0+abs(ratios[0]))for r in ratios[1:]):
  r=ratios[0];rs=_fmt_num(r);a0=w({var:start_i});aj=_fmt_num(a0);a.append(_step('Ratio of consecutive terms','Constant ratio r = a_(%s+1) / a_%s'%(var,var),None,'r = '+rs))
  if abs(r)<1.0-1e-12:V=a0/(1.0-r);U=_fmt_num(V);a.append(_step('Geometric series converges','|r| = %s < 1, so sum = a_%d / (1 - r)'%(_fmt_num(abs(r)),start_i),None,'(%s)/(1 - (%s)) = %s'%(aj,rs,U)));return{'ok':True,'has_steps':True,'converges':True,'verdict':'converges','test':'Geometric Series Test','sum_str':U,'title':'Geometric Series','problem_2d':_spec2d(e),'answer_2d':_spec2d(U),'answer_str':U,'steps':a,'methods':['Geometric Series'],'method_idx':0}
  else:a.append(_step('Geometric series diverges','|r| = %s >= 1, so the series diverges'%_fmt_num(abs(r)),None,'diverges'));return{'ok':True,'has_steps':True,'converges':False,'verdict':'diverges','test':'Geometric Series Test','sum_str':None,'title':'Geometric Series','problem_2d':_spec2d(e),'answer_2d':('sym','diverges'),'answer_str':'diverges','steps':a,'methods':['Geometric Series'],'method_idx':0}
 a2=w({var:max(start_i+1,2)});a4=w({var:max(start_i+1,2)*2})
 if a2 is not None and a4 is not None and a2*a4>0 and not math.isinf(a2):
  g=math.log(abs(a2/a4))/math.log(2.0)
  if g>-10.0 and g<10.0:
   cs=[]
   for k in(2,3,5,7,11):
    nk=max(start_i,k);s=w({var:nk})
    if s is None or math.isinf(s):cs=[];break
    cs.append(s*(nk**g))
   if len(cs)>=4 and all(abs(c-cs[0])<1e-6*(1.0+abs(cs[0]))for c in cs[1:]):
    Y=cs[0];S=_fmt_num(g);M=_fmt_num(Y)
    if g>1.0+1e-7:
     d=None
     if abs(g-2.0)<1e-6:
      N=sum(1.0/(j*j)for j in range(1,start_i))
      if start_i==1:d='pi^2/6' if abs(Y-1.0)<1e-9 else('(%s)*pi^2/6'%M)
      else:d='pi^2/6 - %s'%_fmt_num(N)
     elif abs(g-4.0)<1e-6 and start_i==1 and abs(Y-1.0)<1e-9:d='pi^4/90'
     a.append(_step('p-Series Test','Recognize c/%s^p with p = %s > 1'%(var,S),e,'p = %s > 1 -> converges'%S));I=d if d is not None else 'converges'
     if d is not None:a.append(_step('Exact value (Euler/Basel)','Known exact zeta(%s) value'%S,e,d))
     return{'ok':True,'has_steps':True,'converges':True,'verdict':'converges','test':'p-Series Test','sum_str':d,'title':'p-Series','problem_2d':_spec2d(e),'answer_2d':_spec2d(I),'answer_str':I,'steps':a,'methods':['p-Series Test'],'method_idx':0}
    else:aa=' (harmonic series)' if abs(g-1.0)<1e-6 else '';a.append(_step('p-Series Test','Recognize c/%s^p with p = %s <= 1%s'%(var,S,aa),e,'p = %s <= 1 -> diverges'%S));return{'ok':True,'has_steps':True,'converges':False,'verdict':'diverges','test':'p-Series Test','sum_str':None,'title':'p-Series','problem_2d':_spec2d(e),'answer_2d':('sym','diverges'),'answer_str':'diverges','steps':a,'methods':['p-Series Test'],'method_idx':0}
 n,J=_p(w,var,start_i)
 if n=='inf' or n=='dne' or(n=='finite' and abs(J)>1e-5):W='oo' if(n=='inf' and J>0)else('-oo' if n=='inf' else('DNE' if n=='dne' else _fmt_num(J)));a.append(_step('Test for Divergence','Compute lim_{%s->oo} a_%s; since limit != 0, series diverges'%(var,var),'lim(%s, %s, oo)'%(b,var),W+' != 0 -> diverges'));return{'ok':True,'has_steps':True,'converges':False,'verdict':'diverges','test':'Test for Divergence','sum_str':None,'title':'Test for Divergence','problem_2d':_spec2d(e),'answer_2d':('sym','diverges'),'answer_str':'diverges','steps':a,'methods':['Divergence Test'],'method_idx':0}
 for shift in(1,2,3):
  c_list=[]
  for k in range(max(start_i,1),max(start_i,1)+5):
   s=w({var:k});ab=1.0/k-1.0/(k+shift)
   if s is None or abs(ab)<1e-12:c_list=[];break
   c_list.append(s/ab)
  if len(c_list)==5 and all(abs(c-c_list[0])<1e-7*(1.0+abs(c_list[0]))for c in c_list[1:]):Y=c_list[0];M=_fmt_num(Y);pf='%s*(1/%s - 1/(%s+%d))'%(M,var,var,shift)if M!='1' else '1/%s - 1/(%s+%d)'%(var,var,shift);O=sum(1.0/(start_i+j)for j in range(shift));T=Y*O;U=_fmt_num(T);u=' + '.join('1/%d'%(start_i+j)for j in range(shift));v=' - '.join('1/(N+%d)'%(j+1)for j in range(shift));ac=('%s*(%s - %s)'%(M,u,v))if M!='1' else('%s - %s'%(u,v));a.append(_step('Partial fractions','Rewrite as a telescoping difference',b,pf));a.append(_step('Partial sum S_N','Middle terms cancel','sum(%s, %s, %d, N)'%(pf,var,start_i),'S_N = '+ac));a.append(_step('Take limit as N -> oo','Remaining tail terms go to 0','lim(S_N, N, oo)',U));return{'ok':True,'has_steps':True,'converges':True,'verdict':'converges','test':'Telescoping Series','sum_str':U,'title':'Telescoping Series','problem_2d':_spec2d(e),'answer_2d':_spec2d(U),'answer_str':U,'steps':a,'methods':['Telescoping Partial Sums'],'method_idx':0}
 B=True;b_vals=[]
 for k in range(start_i+2,start_i+12):
  s=w({var:k});t=w({var:k+1})
  if s is None or t is None or s*t>=0:B=False;break
  b_vals.append(abs(s))
 if B and len(b_vals)>=8:
  G=all(b_vals[i]>b_vals[i+1]for i in range(len(b_vals)-1))
  if G:E=_i(w,var,start_i);q='converges (absolutely)' if E else 'converges (conditionally)';a.append(_step('Alternating Series Test','Signs alternate and b_%s = |a_%s| is decreasing'%(var,var),e,'b_(%s+1) < b_%s'%(var,var)));a.append(_step('Limit of term magnitudes','lim_{%s->oo} b_%s = 0, so the series converges'%(var,var),'lim(|%s|, %s, oo)'%(b,var),'0 -> '+q));return{'ok':True,'has_steps':True,'converges':True,'verdict':'converges','absolute':E,'test':'Alternating Series Test','sum_str':None,'title':'Alternating Series Test','problem_2d':_spec2d(e),'answer_2d':('sym',q),'answer_str':q,'steps':a,'methods':['Alternating Series Test'],'method_idx':0}
 if '!' not in b and(('^'+var in b.replace(' ',''))or('^('+var in b.replace(' ',''))):
  o=[]
  for k in(10,25,60,120):
   s=w({var:k})
   if s is None or abs(s)<=0 or math.isinf(s):o=[];break
   o.append(abs(s)**(1.0/k))
  if len(o)==4:
   L=o[-1]
   if abs(o[-1]-o[-2])<0.05*(1.0+abs(L))and abs(L-1.0)>0.02:
    K=w({var:400})
    if K is not None and abs(K)>0 and not math.isinf(K):L=abs(K)**(1.0/400.0)
    Ls=_fmt_num(L);h=L<1.0;l='converges' if h else 'diverges';a.append(_step('Root Test','Compute L = lim_{%s->oo} |a_%s|^(1/%s)'%(var,var,var),'lim(|%s|^(1/%s), %s, oo)'%(b,var,var),'L = '+Ls));a.append(_step('Root Test conclusion','L %s 1 -> series %s'%('<' if h else '>',l),None,l));return{'ok':True,'has_steps':True,'converges':h,'verdict':l,'test':'Root Test','sum_str':None,'title':'Root Test','problem_2d':_spec2d(e),'answer_2d':('sym',l),'answer_str':l,'steps':a,'methods':['Root Test'],'method_idx':0}
 f=[]
 for k in(10,20,40,80,120):
  s=w({var:k});t=w({var:k+1})
  if s is None or t is None or abs(s)<1e-300 or math.isinf(s)or math.isinf(t):break
  f.append((k,abs(t/s)))
 if len(f)>=3:
  k1,r1=f[-2];k2,X=f[-1]
  if X>5.0 and X>1.3*r1:a.append(_step('Ratio Test','Compute L = lim_{%s->oo} |a_(%s+1)/a_%s|'%(var,var,var),None,'L = oo'));a.append(_step('Ratio Test conclusion','L = oo > 1 -> series diverges',None,'diverges'));return{'ok':True,'has_steps':True,'converges':False,'verdict':'diverges','test':'Ratio Test','sum_str':None,'title':'Ratio Test','problem_2d':_spec2d(e),'answer_2d':('sym','diverges'),'answer_str':'diverges','steps':a,'methods':['Ratio Test'],'method_idx':0}
  C=(k2*X-k1*r1)/(k2-k1)
  if abs(C)<1e-3 and X<0.15 and X<r1:C=0.0
  if abs(C-1.0)>0.03 and abs(X-r1)<0.25*(1.0+abs(X)):Ls=_fmt_num(C);h=C<1.0;l='converges' if h else 'diverges';a.append(_step('Ratio Test','Compute L = lim_{%s->oo} |a_(%s+1) / a_%s|'%(var,var,var),None,'L = '+Ls));a.append(_step('Ratio Test conclusion','L %s 1 -> series %s'%('<' if h else '>',l),None,l));return{'ok':True,'has_steps':True,'converges':h,'verdict':l,'test':'Ratio Test','sum_str':None,'title':'Ratio Test','problem_2d':_spec2d(e),'answer_2d':('sym',l),'answer_str':l,'steps':a,'methods':['Ratio Test'],'method_idx':0}
 P=w({var:100});D=w({var:1000});x=w({var:10000})
 if None not in(P,D,x)and P>0 and D>0 and x>0:
  p1=math.log(P/D)/math.log(10.0);p2=math.log(D/x)/math.log(10.0)
  if abs(p2-p1)<0.02:
   p=round(p2*2.0)/2.0
   if abs(p2-p)<0.02 and p>0:
    L1=D*(1000.0**p);L2=x*(10000.0**p)
    if L2>1e-6 and abs(L2-L1)<0.03*L2:S=_fmt_num(p);Ls=_fmt_num(L2,4);bn='1/%s'%var if S=='1' else '1/%s^%s'%(var,S);h=p>1.0;l='converges' if h else 'diverges';a.append(_step('Limit Comparison Test','Compare with p-series b_%s = %s (p = %s)'%(var,bn,S),None,'lim(a_%s / b_%s, %s, oo) = %s'%(var,var,var,Ls)));a.append(_step('Compare with p-series','0 < L < oo and p = %s %s 1 -> series %s'%(S,'>' if h else '<=',l),None,l));return{'ok':True,'has_steps':True,'converges':h,'verdict':l,'test':'Limit Comparison Test','sum_str':None,'title':'Limit Comparison Test','problem_2d':_spec2d(e),'answer_2d':('sym',l),'answer_str':l,'steps':a,'methods':['Limit Comparison Test'],'method_idx':0}
 H=True
 for k in range(max(start_i,2)+2,max(start_i,2)+8):
  s,t=w({var:k}),w({var:k+1})
  if s is None or t is None or not(s>t>0):H=False;break
 if H:
  m=[]
  for j in(4,6,8,10,12,14):
   Q=2**j;av=w({var:Q})
   if av is None or math.isinf(av)or av<=0:m=[];break
   m.append((j,Q*av))
  if len(m)>=5:
   j1,t1=m[-3];j2,t2=m[-1]
   if t1>0 and t2>0:
    R=math.log(t1/t2)/math.log(float(j2)/float(j1));F='integrate(%s, %s, %d, oo)'%(_j(b,var,'x'),'x',max(start_i,2))
    if R>1.15:a.append(_step('Integral Test','f(x) is positive, continuous, and decreasing',e,F));a.append(_step('Evaluate improper integral','The improper integral converges to a finite value',F,'converges'));return{'ok':True,'has_steps':True,'converges':True,'verdict':'converges','test':'Integral Test','sum_str':None,'title':'Integral Test','problem_2d':_spec2d(e),'answer_2d':('sym','converges'),'answer_str':'converges','steps':a,'methods':['Integral Test'],'method_idx':0}
    elif R<=1.05:a.append(_step('Integral Test','f(x) is positive, continuous, and decreasing',e,F));a.append(_step('Evaluate improper integral','The improper integral diverges to oo',F,'oo -> diverges'));return{'ok':True,'has_steps':True,'converges':False,'verdict':'diverges','test':'Integral Test','sum_str':None,'title':'Integral Test','problem_2d':_spec2d(e),'answer_2d':('sym','diverges'),'answer_str':'diverges','steps':a,'methods':['Integral Test'],'method_idx':0}
 return{'ok':False,'has_steps':False,'converges':None,'verdict':'inconclusive','test':'Inconclusive','sum_str':None,'steps':a}
def _i(f,c,a):
 h=f({c:max(a,10)});i=f({c:max(a,11)});e=f({c:max(a,40)});g=f({c:max(a,41)})
 if None not in(h,i,e,g)and abs(e)>0:
  r=abs(g/e)
  if r<0.92:return True
 d=f({c:100});b=f({c:1000})
 if d is not None and b is not None and abs(d)>0 and abs(b)>0:
  p=math.log(abs(d/b))/math.log(10.0)
  if p>1.05:return True
  if p<=1.02:return False
 return False
def _n(d,b,a):
 for c in(0.0,1.0,-1.0,2.0,-2.0,3.0,-3.0,0.5,-0.5,4.0,-4.0,5.0,-5.0):
  k=d({b:3,a:c});l=d({b:4,a:c})
  if k is not None and l is not None and abs(k)<1e-12 and abs(l)<1e-12:return c
 e=[-10.0+20.0*i/80.0 for i in range(81)]
 for i in range(len(e)-1):
  f=d({b:3,a:e[i]});n=d({b:3,a:e[i+1]})
  if f is not None and n is not None and f*n<=0:
   g,h=e[i],e[i+1]
   for _ in range(40):
    m=0.5*(g+h);j=d({b:3,a:m})
    if j is None:break
    if(j<0)==(f<0):g,f=m,j
    else:h=m
   c=0.5*(g+h)
   if abs(d({b:4,a:c})or 1.0)<1e-8:return c
 return 0.0
def interval_of_convergence(term_expr,var='n',xvar='x',start=1):
 l=str(term_expr).strip();f=int(round(float(start)));fn=_f(l,(var,xvar))
 if fn is None:return{'ok':False,'has_steps':False,'error':'Could not parse power series'}
 center=_n(fn,var,xvar);c=_fmt_num(center);o='sum(%s, %s, %d, oo)'%(l,var,f)
 def ratio_limit_at(dx):
  f=center+dx;a=[]
  for k in(10,20,40,80):
   b=fn({var:k,xvar:f});c=fn({var:k+1,xvar:f})
   if b is None or c is None or abs(b)<1e-300 or math.isinf(b)or math.isinf(c):break
   a.append((k,abs(c/b)))
  if len(a)<2:
   a=[]
   for k in(3,6,10,15,20):
    b=fn({var:k,xvar:f});c=fn({var:k+1,xvar:f})
    if b is None or c is None or abs(b)<1e-300 or math.isinf(b)or math.isinf(c):break
    a.append((k,abs(c/b)))
  if len(a)<2:return None
  h,g=a[-2];i,d=a[-1]
  if d>10.0 and d>1.3*g:return _INF
  if d<0.08 and d<0.7*g:return 0.0
  e=(i*d-h*g)/(i-h);return 0.0 if abs(e)<1e-5 else e
 v=ratio_limit_at(1.0);w=ratio_limit_at(2.0)
 if v is None:return{'ok':False,'has_steps':False,'error':'Ratio test failed on power series'}
 a=[_step('Identify power series center','Series is centered at %s = %s'%(xvar,c),o,'%s_0 = %s'%(xvar,c))]
 if v==0.0:a.append(_step('Apply Ratio Test','lim_{%s->oo} |a_(%s+1)/a_%s| = 0 < 1 for every %s'%(var,var,var,xvar),None,'L = 0 < 1'));a.append(_step('Radius & Interval of Convergence','Converges for all real numbers',None,'R = oo, (-oo, oo)'));return{'ok':True,'has_steps':True,'title':'Interval of Convergence','center':c,'radius':'oo','radius_val':_INF,'interval':'(-oo, oo)','left_closed':False,'right_closed':False,'problem_2d':_spec2d(o),'answer_2d':('sym','(-oo, oo)'),'answer_str':'(-oo, oo)','steps':a,'methods':['Ratio Test'],'method_idx':0}
 if math.isinf(v):x='{%s}'%c;a.append(_step('Apply Ratio Test','lim_{%s->oo} |a_(%s+1)/a_%s| = oo for %s != %s'%(var,var,var,xvar,c),None,'L = oo'));a.append(_step('Radius & Interval of Convergence','Converges only at the center %s = %s'%(xvar,c),None,'R = 0, '+x));return{'ok':True,'has_steps':True,'title':'Interval of Convergence','center':c,'radius':'0','radius_val':0.0,'interval':x,'left_closed':True,'right_closed':True,'problem_2d':_spec2d(o),'answer_2d':('sym',x),'answer_str':x,'steps':a,'methods':['Ratio Test'],'method_idx':0}
 r=1.0
 if w is not None and not math.isinf(w)and w>0 and v>0:
  m=math.log(w/v)/math.log(2.0)
  if abs(m-round(m))<0.05 and round(m)>=1:r=float(round(m))
 R=(1.0/v)**(1.0/r)
 for q in range(1,25):
  p=round(R*q)
  if p>0 and abs(R-p/q)<1e-3*(1.0+R):R=p/q;break
 n=_fmt_num(R);y=center-R;z=center+R;s=_fmt_num(y);t=_fmt_num(z);u=xvar if abs(center)<1e-9 else('%s - %s'%(xvar,c)if center>0 else '%s + %s'%(xvar,_fmt_num(-center)));a.append(_step('Apply Ratio Test','Require lim_{%s->oo} |a_(%s+1)/a_%s| < 1'%(var,var,var),None,'|%s| < %s'%(u,n)));a.append(_step('Open interval & radius','Radius of convergence R = %s'%n,None,'%s < %s < %s'%(s,xvar,t)));j=_j(l,xvar,s);h=_j(l,xvar,t);g=convergence_test(j,var=var,start=f);d=convergence_test(h,var=var,start=f);e=bool(g.get('converges'));b=bool(d.get('converges'));a.append(_step('Check left endpoint '+xvar+' = '+s,'%s (%s)'%(g.get('verdict','unknown'),g.get('test','')),'sum(%s, %s, %d, oo)'%(j,var,f),'included' if e else 'excluded',substeps=g.get('steps',[]),));a.append(_step('Check right endpoint '+xvar+' = '+t,'%s (%s)'%(d.get('verdict','unknown'),d.get('test','')),'sum(%s, %s, %d, oo)'%(h,var,f),'included' if b else 'excluded',substeps=d.get('steps',[]),));i='%s%s, %s%s'%('[' if e else '(',s,t,']' if b else ')');a.append(_step('Interval of convergence','Combine open interval with endpoint results',None,i));return{'ok':True,'has_steps':True,'title':'Interval of Convergence','center':c,'radius':n,'radius_val':R,'interval':i,'left_closed':e,'right_closed':b,'problem_2d':_spec2d(o),'answer_2d':('sym',i),'answer_str':i,'steps':a,'methods':['Ratio Test + Endpoint Check'],'method_idx':0}
def taylor_sigma(expr,var='x',center=0,order=5):
 s=str(expr).strip();x=s.replace(' ','').replace('\u2212','-');a=float(center);l=_fmt_num(a);b=[]
 if abs(a)<1e-11:
  m={'e^x':('sum(x^n/n!, n, 0, oo)','oo','1 + x + x^2/2 + x^3/6 + x^4/24 + x^5/120'),'exp(x)':('sum(x^n/n!, n, 0, oo)','oo','1 + x + x^2/2 + x^3/6 + x^4/24 + x^5/120'),'sin(x)':('sum((-1)^n*x^(2*n+1)/(2*n+1)!, n, 0, oo)','oo','x - x^3/6 + x^5/120'),'cos(x)':('sum((-1)^n*x^(2*n)/(2*n)!, n, 0, oo)','oo','1 - x^2/2 + x^4/24'),'1/(1-x)':('sum(x^n, n, 0, oo)','1','1 + x + x^2 + x^3 + x^4 + x^5'),'1/(1+x)':('sum((-1)^n*x^n, n, 0, oo)','1','1 - x + x^2 - x^3 + x^4 - x^5'),'1/(1+x^2)':('sum((-1)^n*x^(2*n), n, 0, oo)','1','1 - x^2 + x^4'),'ln(1+x)':('sum((-1)^(n-1)*x^n/n, n, 1, oo)','1','x - x^2/2 + x^3/3 - x^4/4 + x^5/5'),'ln(1-x)':('sum(-x^n/n, n, 1, oo)','1','-x - x^2/2 - x^3/3 - x^4/4 - x^5/5'),'arctan(x)':('sum((-1)^n*x^(2*n+1)/(2*n+1), n, 0, oo)','1','x - x^3/3 + x^5/5'),'atan(x)':('sum((-1)^n*x^(2*n+1)/(2*n+1), n, 0, oo)','1','x - x^3/3 + x^5/5')};y=x.replace(var,'x')if var!='x' else x
  if y in m:
   c,p,d=m[y]
   if var!='x':c=_j(c,'x',var);d=_j(d,'x',var)
   b.append(_step('Known Maclaurin series','Recall standard Maclaurin sigma series (R = %s)'%p,s,c));b.append(_step('First terms','Expand leading terms',c,d+' + ...'));return{'ok':True,'has_steps':True,'title':'Taylor Series (Sigma Form)','sigma_str':c,'sigma_2d':_spec2d(c),'radius':p,'poly_str':d,'problem_2d':_spec2d('series(%s, %s, %s, oo)'%(s,var,l)),'answer_2d':_spec2d(c),'answer_str':c,'steps':b,'methods':['Known Series'],'method_idx':0}
  for j,f,p in(('e^(','sum((%s)^n/n!, n, 0, oo)','oo'),('exp(','sum((%s)^n/n!, n, 0, oo)','oo'),('sin(','sum((-1)^n*(%s)^(2*n+1)/(2*n+1)!, n, 0, oo)','oo'),('cos(','sum((-1)^n*(%s)^(2*n)/(2*n)!, n, 0, oo)','oo'),('ln(1+','sum((-1)^(n-1)*(%s)^n/n, n, 1, oo)','1'),('1/(1-','sum((%s)^n, n, 0, oo)','1'),('1/(1+','sum((-1)^n*(%s)^n, n, 0, oo)','1'),):
   if x.startswith(j)and x.endswith(')'):
    u=x[len(j):-1]
    if u and u!=var:c=f%u;b.append(_step('Known Maclaurin series','Start from the standard Maclaurin series in u',s,f%'u'));b.append(_step('Substitute u = '+u,'Replace u with '+u,None,c));return{'ok':True,'has_steps':True,'title':'Taylor Series (Sigma Form)','sigma_str':c,'sigma_2d':_spec2d(c),'radius':p,'poly_str':c,'problem_2d':_spec2d('series(%s, %s, 0, oo)'%(s,var)),'answer_2d':_spec2d(c),'answer_str':c,'steps':b,'methods':['Series Substitution'],'method_idx':0}
 _,n=_get_cas();i=max(1,min(8,int(order)));g=[s];q=[];v=_f(s,(var,))
 if v is None:return{'ok':False,'has_steps':False,'error':'Cannot parse function'}
 for k in range(i+1):
  if k>0:
   z=None
   if n is not None:
    try:
     r=n.eval_cas('diff(%s, %s)'%(g[-1],var),simplify=True)
     if r.get('ok')and r.get('exact'):z=r['exact']
    except Exception:pass
   if z is not None:g.append(z);b.append(_step('Derivative #'+str(k),'Differentiate with respect to '+var,'diff(%s, %s)'%(g[-2],var),z));A=_f(z,(var,));t=A({var:a})if A else None
   else:t=_s(v,var,a,k)
  else:t=v({var:a})
  if t is None:return{'ok':False,'has_steps':False,'error':'Function undefined at center'}
  q.append(t);b.append(_step('Evaluate at %s = %s'%(var,l),'f^(%d)(%s) = %s'%(k,l,_fmt_num(t)),None,'a_%d = %s/%d!'%(k,_fmt_num(t),k)))
 h=var if abs(a)<1e-11 else('(%s - %s)'%(var,l)if a>0 else '(%s + %s)'%(var,_fmt_num(-a)));e=[]
 for k,t in enumerate(q):
  D=t/_x(k)
  if abs(D)<1e-10:continue
  B=D<0;C=_fmt_num(abs(D))
  if k==0:w=C
  elif k==1:w=h if C=='1' else(C+'*'+h)
  else:E='%s^%d'%(h,k);w=E if C=='1' else(C+'*'+E)
  if not e:e.append(('-'+w)if B else w)
  else:e.append((' - '+w)if B else(' + '+w))
 d=''.join(e)if e else '0';o=d+' + O(%s^%d)'%(h,i+1);b.append(_step('Assemble Taylor polynomial','Sum f^(k)(a)/k! * (%s)^k'%h,None,o));return{'ok':True,'has_steps':True,'title':'Taylor Polynomial','sigma_str':o,'sigma_2d':_spec2d(o),'radius':None,'poly_str':d,'problem_2d':_spec2d('taylor(%s, %s, %s, %d)'%(s,var,l,i)),'answer_2d':_spec2d(o),'answer_str':o,'steps':b,'methods':['Taylor Formula'],'method_idx':0}
def _s(e,c,f,k):
 h=1e-2 if k>=4 else(5e-3 if k==3 else 1e-3);b=0.0;a=1.0
 for j in range(k+1):
  if j>0:a=a*(k-j+1)/j
  d=-1.0 if((k-j)&1)else 1.0;v=e({c:f+(j-0.5*k)*h})
  if v is None:return None
  b+=d*a*v
 return b/(h**k)
def eval_sequence(spec,n_vals=None):
 s=str(spec).strip().replace('\u2212','-')
 if s.lower().startswith('seq(')and s.endswith(')'):s=s[4:-1].strip()
 parts=[]
 for C in _split_top(s,';'):parts.extend(_split_top(C,','))
 parts=[p.strip()for p in parts if p.strip()];l={};j=None;a=None;c=None
 for p in parts:
  A=p.replace(' ','')
  if '=' in A:
   n,x=A.split('=',1);h=None
   if n.startswith('a(')and n.endswith(')'):h=n[2:-1]
   elif n.startswith('a_'):h=n[2:]
   if h is not None:
    try:D=int(h);l[D]=float(x);continue
    except Exception:j,a=n,x;continue
  c=p
 e=[]
 if a is not None and l:
  f=min(l.keys());q=max(n_vals)if n_vals else(f+6);seq=dict(l);t=1 if 'n+1' in j else 0
  for o in range(f,q+1):
   if o in seq:continue
   b=o-t;g=a
   def _get(m):return seq.get(m,0.0)
   g=g.replace('a(n-2)',str(_get(b-2))).replace('a_{n-2}',str(_get(b-2)));g=g.replace('a(n-1)',str(_get(b-1))).replace('a_{n-1}',str(_get(b-1)));g=g.replace('a(n)',str(_get(b))).replace('a_n',str(_get(b)));w=_f(g,('n',));u=w({'n':b})if w else None
   if u is None:return{'ok':False,'has_steps':False,'error':'Recurrence evaluation failed at n=%d'%o}
   seq[o]=u;e.append(_step('Term a_%d'%o,'Substitute previous term(s) into recurrence',None,'a_%d = %s'%(o,_fmt_num(u))))
  req=list(n_vals)if n_vals else list(range(f,q+1));terms=[seq[k]for k in req if k in seq];y='['+', '.join(_fmt_num(v)for v in terms)+']';return{'ok':True,'has_steps':True,'title':'Recurrence Sequence','terms':terms,'seq_map':seq,'limit':None,'problem_2d':_spec2d(s),'answer_2d':_spec2d(y),'answer_str':y,'steps':e,'methods':['Recurrence Iteration'],'method_idx':0}
 d=a if a is not None else(c if c is not None else s);w=_f(d,('n',))
 if w is None:return{'ok':False,'has_steps':False,'error':'Could not parse sequence formula'}
 req=list(n_vals)if n_vals else[1,2,3,4,5,6];terms=[]
 for k in req:E=w({'n':k});terms.append(E)
 i='['+', '.join(_fmt_num(v)for v in terms)+']';e.append(_step('Evaluate terms','Substitute n = '+', '.join(str(k)for k in req),'a_n = '+d,i));z,B=_p(w,'n',1);r=_fmt_num(B)if z=='finite' else('oo' if(z=='inf' and B>0)else('-oo' if z=='inf' else 'DNE'));e.append(_step('Limit of sequence','Check lim_{n->oo} a_n','lim(%s, n, oo)'%d,r));return{'ok':True,'has_steps':True,'title':'Sequence Evaluation','terms':terms,'limit':r,'problem_2d':_spec2d('a_n = '+d),'answer_2d':_spec2d(i),'answer_str':i,'steps':e,'methods':['Explicit Formula'],'method_idx':0}
def series_steps(text,env=None,angle_mode='rad'):
 s=str(text).strip()
 if '(' in s and s.endswith(')'):
  f=s.find('(');c=s[:f].strip().lower();a=_split_top(s[f+1:-1],',')
  if c in('sum','sigma'):
   if len(a)==4:
    b,d,h,i=a;g=i.strip().lower()
    if g in('oo','inf','+oo','infinity','\u221e'):
     if 'x' in b and d!='x':return interval_of_convergence(b,var=d,xvar='x',start=h)
     return convergence_test(b,var=d,start=h)
    return convergence_test(b,var=d,start=h,end=i)
   if len(a)==1:return convergence_test(a[0])
  if c in('conv','converge','test'):
   if len(a)==1:return convergence_test(a[0])
   if len(a)==2:return convergence_test(a[0],var=a[1])
   if len(a)>=3:return convergence_test(a[0],var=a[1],start=a[2])
  if c in('ioc','interval','radius'):
   if len(a)==1:return interval_of_convergence(a[0])
   if len(a)==2:return interval_of_convergence(a[0],var=a[1])
   if len(a)==3:return interval_of_convergence(a[0],var=a[1],xvar=a[2])
   if len(a)>=4:return interval_of_convergence(a[0],var=a[1],xvar=a[2],start=a[3])
  if c in('taylor','series','taylor_sigma','maclaurin'):
   if len(a)==1:return taylor_sigma(a[0])
   if len(a)==2:return taylor_sigma(a[0],var=a[1])
   if len(a)==3:return taylor_sigma(a[0],var=a[1],center=a[2])
   if len(a)>=4:
    e=a[3].strip().lower()
    if e in('oo','inf','infinity','\u221e'):return taylor_sigma(a[0],var=a[1],center=a[2])
    return taylor_sigma(a[0],var=a[1],center=a[2],order=int(float(a[3])))
  if c in('seq','sequence'):return eval_sequence(s)
 if 'a(' in s or 'a_' in s:return eval_sequence(s)
 return{'has_steps':False,'ok':False,'steps':[]}
def _register_cmds():
 _,b=_get_cas()
 if b is None or not hasattr(b,'register_pack_cmd'):return
 def _wrap(name):
  def _fn(args,env=None,angle_mode='rad'):
   c=', '.join(str(a)for a in args)if isinstance(args,(list,tuple))else str(args);b=series_steps('%s(%s)'%(name,c),env=env,angle_mode=angle_mode)
   if not b.get('ok'):return{'ok':False,'error':b.get('error',name+' failed')}
   return{'ok':True,'exact':b['answer_str'],'approx':None,'spec2d':b['answer_2d'],'steps_res':b}
  return _fn
 for c in('conv','ioc','taylor_sigma','seq'):
  try:b.register_pack_cmd(c,_wrap(c))
  except Exception:pass
_register_cmds()

import math;import sys;_PI=math.pi;_E=math.e;_aj=math.sqrt(2.0*_PI);_INF=float('inf');_CAS_MISS=False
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
def _fmt_num(v,sig=6):
 if v is None:return 'none'
 if isinstance(v,(int,)):return str(v)
 if math.isnan(v)or math.isinf(v):return 'oo' if v>0 else '-oo' if v<0 else 'undef'
 if abs(v)<1e-12:return '0'
 a=round(v)
 if abs(v-a)<1e-9 and abs(a)<1000000000:return str(int(a))
 s=('%.'+str(sig)+'g')%v
 if 'e' not in s and 'E' not in s and '.' in s:s=s.rstrip('0').rstrip('.')
 if s=='-0':s='0'
 return s
def _i(v):
 if v is None or math.isnan(v)or math.isinf(v):return None
 if abs(v)<1e-9:return '0'
 d=round(v)
 if abs(v-d)<1e-7 and abs(d)<=1000000:return str(int(d))
 for q in range(2,25):
  p=round(v*q)
  if abs(v-p/q)<1e-7:
   g=_gcd(abs(int(p)),q);e=int(p)//g;f=q//g
   if f==1:return str(e)
   return '%d/%d'%(e,f)
 b=v*12.0/_PI;k=round(b)
 if abs(b-k)<1e-5 and k!=0 and abs(k)<=48:
  g=_gcd(abs(int(k)),12);h=int(k)//g;i=12//g;a='-' if h<0 else '';j=abs(h);c='pi' if j==1 else '%d*pi'%j
  if i==1:return a+c
  return a+c+'/'+str(i)
 a='-' if v<0 else '';l=abs(v);n=l*l;m=round(n)
 if m>1 and m<=60 and abs(n-m)<1e-6:
  r=int(round(math.sqrt(m)))
  if r*r!=m:return a+'sqrt(%d)'%m
 return _fmt_num(v,5)
def _gcd(a,b):
 a=abs(int(a));b=abs(int(b))
 while b:a,b=b,a%b
 return a if a else 1
def _D(s,b,c):
 m=c-b
 if m<=0:return None
 a=b+m//2
 if m&1:return s[a]
 return 0.5*(s[a-1]+s[a])
def five_num_summary(xs):
 c=[]
 for v in xs:
  try:
   h=float(v)
   if not(math.isnan(h)or math.isinf(h)):c.append(h)
  except Exception:pass
 n=len(c)
 if n==0:return{'ok':False,'error':'No numeric data','n':0,'min':None,'Q1':None,'med':None,'Q3':None,'max':None,'mean':None,'sx':None,'sigma_x':None,'sum':0.0,'iqr':None}
 s=sorted(c);a=0.0
 for x in s:a+=x
 g=a/n;i=0.0
 for x in s:d=x-g;i+=d*d
 e=i/n;f=math.sqrt(e)
 if n>1:b=i/(n-1);m=math.sqrt(b)
 else:b=None;m=None
 j=_D(s,0,n)
 if n==1:k=s[0];l=s[0]
 else:k=_D(s,0,n//2);l=_D(s,(n+1)//2,n)
 return{'ok':True,'n':n,'sum':a,'mean':g,'sx':m,'sigma_x':f,'var_s':b,'var_p':e,'min':s[0],'Q1':k,'med':j,'Q3':l,'max':s[-1],'iqr':l-k}
def _O(A,b):
 k=len(b);M=[list(A[i])+[b[i]]for i in range(k)]
 for a in range(k):
  d=a;c=abs(M[a][a])
  for r in range(a+1,k):
   e=abs(M[r][a])
   if e>c:c=e;d=r
  if c<1e-14:return None
  if d!=a:M[a],M[d]=M[d],M[a]
  g=M[a][a]
  for j in range(a,k+1):M[a][j]/=g
  for r in range(k):
   if r!=a:
    f=M[r][a]
    if f!=0.0:
     for j in range(a,k+1):M[r][j]-=f*M[a][j]
 return[M[i][k]for i in range(k)]
def _B(c,d,a):
 k=a+1;sums=[0.0]*(2*a+1)
 for x in c:
  p=1.0
  for j in range(2*a+1):sums[j]+=p;p*=x
 A=[[sums[i+j]for j in range(k)]for i in range(k)];b=[0.0]*k
 for x,y in zip(c,d):
  p=1.0
  for i in range(k):b[i]+=y*p;p*=x
 return _O(A,b)
def _H(d,g):
 n=len(d)
 if n<2:return None
 h=sum(d)/n;i=sum(g)/n;a=0.0;b=0.0;c=0.0
 for x,y in zip(d,g):e=x-h;f=y-i;a+=e*e;b+=f*f;c+=e*f
 if a<=1e-24 or b<=1e-24:return 1.0 if a>1e-24 else None
 r=c/math.sqrt(a*b)
 if r>1.0:r=1.0
 elif r<-1.0:r=-1.0
 return r
def _ae(d,c):
 n=len(d)
 if n==0:return 0.0
 e=sum(d)/n;a=0.0;b=0.0
 for y,f in zip(d,c):a+=(y-f)*(y-f);b+=(y-e)*(y-e)
 if b<1e-24:return 1.0 if a<1e-18 else 0.0
 return 1.0-a/b
def _x(a):
 g=len(a)-1;b=[]
 for h,c in enumerate(a):
  p=g-h
  if abs(c)<1e-8:continue
  f=c<0;i=abs(c);e=_fmt_num(i,5)
  if e=='0':continue
  if p==0:d=e
  elif p==1:d='x' if e=='1' else e+'*x'
  else:d=('x^%d'%p)if e=='1' else('%s*x^%d'%(e,p))
  if not b:b.append(('-'+d)if f else d)
  else:b.append((' - '+d)if f else(' + '+d))
 return ''.join(b)if b else '0'
def fit_regression(xs,ys,kind='lin'):
 k=str(kind).strip().lower();o={'linear':'lin','lin':'lin','quadratic':'quad','quad':'quad','cubic':'cubic','cub':'cubic','exponential':'exp','exp':'exp','power':'pow','pow':'pow','logarithmic':'ln','log':'ln','ln':'ln'};k=o.get(k,k);n=min(len(xs),len(ys));X=[float(xs[i])for i in range(n)];Y=[float(ys[i])for i in range(n)];m={'lin':2,'quad':3,'cubic':4,'exp':2,'pow':2,'ln':2}.get(k,2)
 if n<m:return{'ok':False,'error':'Need at least %d points'%m}
 h=None
 if k=='lin':
  e=_B(X,Y,1)
  if e is None:return{'ok':False,'error':'Degenerate x values'}
  b,a=e[0],e[1];fn=lambda x,_a=a,_b=b:_a*x+_b;g=_x([a,b]);q='y = '+g;h=_H(X,Y);f={'a':a,'b':b};j,l='Linear','a*x + b'
 elif k=='quad':
  e=_B(X,Y,2)
  if e is None:return{'ok':False,'error':'Singular system for quadratic fit'}
  c,b,a=e[0],e[1],e[2];fn=lambda x,_a=a,_b=b,_c=c:(_a*x+_b)*x+_c;g=_x([a,b,c]);q='y = '+g;f={'a':a,'b':b,'c':c};j,l='Quadratic','a*x^2 + b*x + c'
 elif k=='cubic':
  e=_B(X,Y,3)
  if e is None:return{'ok':False,'error':'Singular system for cubic fit'}
  d,c,b,a=e[0],e[1],e[2],e[3];fn=lambda x,_a=a,_b=b,_c=c,_d=d:((_a*x+_b)*x+_c)*x+_d;g=_x([a,b,c,d]);q='y = '+g;f={'a':a,'b':b,'c':c,'d':d};j,l='Cubic','a*x^3 + b*x^2 + c*x + d'
 elif k=='exp':
  for y in Y:
   if y<=0.0:return{'ok':False,'error':'Exponential fit requires y > 0'}
  s=[math.log(y)for y in Y];e=_B(X,s,1)
  if e is None:return{'ok':False,'error':'Degenerate x values'}
  a=math.exp(e[0]);b=math.exp(e[1]);fn=lambda x,_a=a,_b=b:_a*(_b**x);g='%s*%s^x'%(_fmt_num(a,5),_fmt_num(b,5));q='y = '+g;h=_H(X,s);f={'a':a,'b':b};j,l='Exponential','a*b^x'
 elif k=='pow':
  for x,y in zip(X,Y):
   if x<=0.0 or y<=0.0:return{'ok':False,'error':'Power fit requires x > 0 and y > 0'}
  t=[math.log(x)for x in X];s=[math.log(y)for y in Y];e=_B(t,s,1)
  if e is None:return{'ok':False,'error':'Degenerate x values'}
  a=math.exp(e[0]);b=e[1];fn=lambda x,_a=a,_b=b:_a*(x**_b)if x>0 else float('nan');g='%s*x^%s'%(_fmt_num(a,5),_fmt_num(b,5));q='y = '+g;h=_H(t,s);f={'a':a,'b':b};j,l='Power','a*x^b'
 elif k=='ln':
  for x in X:
   if x<=0.0:return{'ok':False,'error':'Logarithmic fit requires x > 0'}
  t=[math.log(x)for x in X];e=_B(t,Y,1)
  if e is None:return{'ok':False,'error':'Degenerate x values'}
  a,b=e[0],e[1];fn=lambda x,_a=a,_b=b:_a+_b*math.log(x)if x>0 else float('nan');u=' - ' if b<0 else ' + ';v=_fmt_num(abs(b),5);p='ln(x)' if v=='1' else v+'*ln(x)'
  if abs(a)<1e-11:g=('-'+p)if b<0 else p
  else:g=_fmt_num(a,5)+u+p
  q='y = '+g;h=_H(t,Y);f={'a':a,'b':b};j,l='Logarithmic','a + b*ln(x)'
 else:return{'ok':False,'error':'Unknown regression kind: '+str(kind)}
 r=[fn(x)for x in X];w=_ae(Y,r);return{'ok':True,'kind':k,'name':j,'form':l,'eq':q,'expr_str':g,'spec2d':_spec2d(q),'r2':w,'r':h,'fn':fn,'params':f,'n':n}
_ah=(76.18009172947146,-86.50532032941677,24.01409824083091,-1.231739572450155,0.1208650973866179e-2,-0.5395239384953e-5,)
def _U(x):
 y=x;t=x+5.5;s=1.000000000190015;t-=(x+0.5)*math.log(t)
 for c in _ah:y+=1.0;s+=c/y
 return-t+math.log(2.5066282746310005*s/x)
def _W(d):return 1e-30 if abs(d)<1e-30 else d
def _L(n):
 if n>15.0:a=n*n;return(0.08333333333333333-(0.002777777777777778-0.0007936507936507937/a)/a)/n
 return _U(n+1.0)-(n+0.5)*math.log(n)+n-0.9189385332046727
def _am(x,m):
 if abs(x-m)<0.1*(x+m):
  v=(x-m)/(x+m);s=(x-m)*v;a=2.0*x*v;c=v*v
  for j in range(1,50):
   a*=c;b=s+a/(2*j+1)
   if b==s:break
   s=b
  return s
 return x*math.log(x/m)+m-x
def _al(k,n,p):
 if k<0 or k>n:return 0.0
 if p<=0.0:return 1.0 if k==0 else 0.0
 if p>=1.0:return 1.0 if k==n else 0.0
 if k==0:return math.exp(n*math.log(1.0-p))
 if k==n:return math.exp(n*math.log(p))
 return(math.exp(_L(n)-_L(k)-_L(n-k)-_am(k,n*p)-_am(n-k,n*(1.0-p)))*math.sqrt(n/(2.0*_PI*k*(n-k))))
def _ak(k,a):
 if k<0:return 0.0
 if a<=0.0:return 1.0 if k==0 else 0.0
 if k==0:return math.exp(-a)
 return math.exp(-_L(k)-_am(k,a))/math.sqrt(2.0*_PI*k)
def _ab(a,x,f=0.0,k=False):
 if x<=0.0:return 1.0 if k else 0.0
 if f==0.0:f=math.exp(-x+a*math.log(x)-_U(a))
 if x<a+1.0:
  l=a;e=1.0/a;g=e
  for _ in range(400):
   l+=1.0;e*=x/l;g+=e
   if abs(e)<abs(g)*1e-13:break
  j=g*f;return(1.0-j)if k else j
 b=x+1.0-a;c=1e30;d=1.0/b;h=d
 for i in range(1,400):
  m=-i*(i-a);b+=2.0;d=1.0/_W(m*d+b);c=_W(b+m/c);e=d*c;h*=e
  if abs(e-1.0)<1e-13:break
 q=f*h;return q if k else(1.0-q)
def _ac(a,b,x):
 f=a+b;g=a+1.0;k=a-1.0;c=1.0;d=1.0/_W(1.0-f*x/g);h=d
 for m in range(1,400):
  j=2.0*m;i=m*(b-m)*x/((k+j)*(a+j));d=1.0/_W(1.0+i*d);c=_W(1.0+i/c);h*=d*c;i=-(a+m)*(f+m)*x/((a+j)*(g+j));d=1.0/_W(1.0+i*d);c=_W(1.0+i/c);e=d*c;h*=e
  if abs(e-1.0)<1e-13:break
 return h
def _ai(a,b,x,c=0.0):
 if x<=0.0:return 0.0
 if x>=1.0:return 1.0
 if c==0.0:c=math.exp(_U(a+b)-_U(a)-_U(b)+a*math.log(x)+b*math.log(1.0-x))
 if x<(a+1.0)/(a+b+2.0):return c*_ac(a,b,x)/a
 return 1.0-c*_ac(b,a,1.0-x)/b
def _ag(x,b=0.0,a=1.0):z=(x-b)/a;return math.exp(-0.5*z*z)/(_aj*a)
def _ad(x,b=0.0,a=1.0):z=(x-b)/a;g=0.5*_ab(0.5,0.5*z*z,0.0,True);return g if z<0.0 else(1.0-g)
def _aa(x,a):return math.exp(_U(0.5*(a+1.0))-_U(0.5*a)-0.5*math.log(a*_PI)-0.5*(a+1.0)*math.log(1.0+(x*x)/a))
def _V(x,a):b=0.5*_ai(0.5*a,0.5,a/(a+x*x));return b if x<0.0 else(1.0-b)
def _X(x,a):
 if x<=0.0:
  if a<2.0:return 1e9
  return 0.5 if a==2.0 else 0.0
 k=0.5*a;return math.exp((k-1.0)*math.log(x)-0.5*x-k*math.log(2.0)-_U(k))
def _Y(x,a):
 if x<=0.0:return 0.0
 return _ab(0.5*a,0.5*x,0.0,False)
def _G(k,n,p):
 a=math.floor(k+1e-9)
 if a<0:return 0.0
 if a>=n:return 1.0
 if p<=0.0:return 1.0
 if p>=1.0:return 0.0
 return _ai(n-a,a+1.0,1.0-p,_al(a,n,p)*(n-a)*p)
def _M(k,a):
 b=math.floor(k+1e-9)
 if b<0:return 0.0
 return _ab(b+1.0,a,_ak(b,a)*a,True)
def _p(cdf_fn,target,lo,hi,nonneg=False):
 a=hi-lo
 while cdf_fn(lo)>target:
  if nonneg and lo<=0.0:lo=0.0;break
  hi=lo;lo=0.0 if(nonneg and lo-a<0.0)else(lo-a);a*=2.0
  if a>1e12:break
 a=hi-lo
 while cdf_fn(hi)<target:
  lo=hi;hi+=a;a*=2.0
  if a>1e12:break
 for _ in range(80):
  m=0.5*(lo+hi)
  if cdf_fn(m)<target:lo=m
  else:hi=m
 return 0.5*(lo+hi)
def _f(d,a,c,b,e=64):
 f=[]
 if c<=a:c=a+1.0
 g=(c-a)/e
 for i in range(e+1):
  x=a+i*g;y=d(x)
  if math.isnan(y)or math.isinf(y)or y>1e6:y=0.0
  f.append((x,y,bool(b(x))))
 return f
def _q(d,a,b,c):
 f=[];a=max(0,int(a));b=max(a,int(b))
 if b-a>60:e=max(1,(b-a)//60)
 else:e=1
 k=a
 while k<=b:f.append((float(k),d(k),bool(c(k))));k+=e
 return f
def dist_calc(dist,mode,params=None):
 p=dict(params)if params else{};d=str(dist).strip().lower().replace('-','').replace('_','').replace(' ','');m=str(mode).strip().lower().replace('-','').replace('_','').replace(' ','')
 if d in('norm','normal','z','gaussian'):d='normal'
 elif d in('t','student','studentt'):d='t'
 elif d in('chi2','chisq','chisquare','chi'):d='chi2'
 elif d in('bin','binom','binomial'):d='binomial'
 elif d in('pois','poisson'):d='poisson'
 else:return{'ok':False,'error':'Unknown distribution: '+str(dist)}
 if d=='normal':
  mu=float(p.get('mu',p.get('mean',0.0)));sigma=float(p.get('sigma',p.get('sd',p.get('std',1.0))))
  if sigma<=0.0:return{'ok':False,'error':'sigma must be > 0'}
  xmin,xmax=mu-4.0*sigma,mu+4.0*sigma;pdf_fn=lambda x:_ag(x,mu,sigma);cdf_fn=lambda x:_ad(x,mu,sigma)
  if m=='pdf':x=float(p.get('x',mu));res=pdf_fn(x);curve=_f(pdf_fn,min(xmin,x-sigma),max(xmax,x+sigma),lambda t:False);return{'ok':True,'dist':'Normal','mode':'pdf','result':res,'result_str':_fmt_num(res,6),'details':[('mu',_fmt_num(mu)),('sigma',_fmt_num(sigma)),('x',_fmt_num(x)),('f(x)',_fmt_num(res,6))],'curve':curve,'x_range':(xmin,xmax),'discrete':False}
  if m=='cdf':
   a=p.get('a',p.get('lo',p.get('lower',None)));b=p.get('b',p.get('hi',p.get('upper',None)));tail=str(p.get('tail','left')).lower()
   if a is not None and b is not None:
    a,b=float(a),float(b)
    if a>b:a,b=b,a
    res=max(0.0,cdf_fn(b)-cdf_fn(a));shade=lambda t:a<=t<=b
    if a<=-1e6:label='P(X <= %s)'%_fmt_num(b)
    elif b>=1e6:label='P(X >= %s)'%_fmt_num(a)
    else:label='P(%s <= X <= %s)'%(_fmt_num(a),_fmt_num(b))
    if abs(a)<1e6:xmin=min(xmin,a-sigma)
    if abs(b)<1e6:xmax=max(xmax,b+sigma)
   else:
    x=float(p.get('x',b if b is not None else(a if a is not None else mu)))
    if tail in('right','upper','>'):res=1.0-cdf_fn(x);shade=lambda t:t>=x;label='P(X >= %s)'%_fmt_num(x)
    else:res=cdf_fn(x);shade=lambda t:t<=x;label='P(X <= %s)'%_fmt_num(x)
    xmin=min(xmin,x-sigma);xmax=max(xmax,x+sigma)
   curve=_f(pdf_fn,xmin,xmax,shade);return{'ok':True,'dist':'Normal','mode':'cdf','result':res,'result_str':_fmt_num(res,6),'details':[('mu',_fmt_num(mu)),('sigma',_fmt_num(sigma)),(label,_fmt_num(res,6))],'curve':curve,'x_range':(xmin,xmax),'discrete':False}
  if m in('inv','invnorm','quantile'):
   area=float(p.get('p',p.get('area',0.95)))
   if not(0.0<area<1.0):return{'ok':False,'error':'Area/p must be in (0, 1)'}
   tail=str(p.get('tail','left')).lower()
   if tail in('center','centre','two','middle'):lo_x=_p(cdf_fn,0.5*(1.0-area),mu-6.0*sigma,mu+6.0*sigma);hi_x=_p(cdf_fn,0.5*(1.0+area),mu-6.0*sigma,mu+6.0*sigma);res=(lo_x,hi_x);res_str='[%s, %s]'%(_fmt_num(lo_x,5),_fmt_num(hi_x,5));curve=_f(pdf_fn,min(xmin,lo_x-sigma),max(xmax,hi_x+sigma),lambda t:lo_x<=t<=hi_x);details=[('mu',_fmt_num(mu)),('sigma',_fmt_num(sigma)),('center area',_fmt_num(area)),('bounds',res_str)]
   elif tail in('right','upper'):x=_p(cdf_fn,1.0-area,mu-6.0*sigma,mu+6.0*sigma);res=x;res_str=_fmt_num(x,6);curve=_f(pdf_fn,min(xmin,x-sigma),max(xmax,x+sigma),lambda t:t>=x);details=[('mu',_fmt_num(mu)),('sigma',_fmt_num(sigma)),('right area',_fmt_num(area)),('x',res_str)]
   else:x=_p(cdf_fn,area,mu-6.0*sigma,mu+6.0*sigma);res=x;res_str=_fmt_num(x,6);curve=_f(pdf_fn,min(xmin,x-sigma),max(xmax,x+sigma),lambda t:t<=x);details=[('mu',_fmt_num(mu)),('sigma',_fmt_num(sigma)),('left area',_fmt_num(area)),('x',res_str)]
   return{'ok':True,'dist':'Normal','mode':'inv','result':res,'result_str':res_str,'details':details,'curve':curve,'x_range':(xmin,xmax),'discrete':False}
  return{'ok':False,'error':'Unsupported Normal mode: '+str(mode)}
 if d=='t':
  if m=='ttest':
   xs=p.get('xs',p.get('data',None))
   if xs is not None:
    s1=five_num_summary(xs)
    if not s1.get('ok')or s1['n']<2:return{'ok':False,'error':'t-test requires at least 2 data values'}
    xbar,sx,n=s1['mean'],s1['sx'],s1['n']
   else:
    xbar=float(p.get('xbar',p.get('mean',0.0)));sx=float(p.get('sx',p.get('s',1.0)));n=int(p.get('n',10))
    if n<2 or sx<=0.0:return{'ok':False,'error':'Invalid n or sx for t-test'}
   mu0=float(p.get('mu0',0.0));df=n-1;se=sx/math.sqrt(n);t_stat=(xbar-mu0)/se;alt=str(p.get('alt',p.get('tail','!='))).strip().lower()
   if alt in('<','left','less'):pval=_V(t_stat,df);shade=lambda u:u<=t_stat;ha_str='mu < '+_fmt_num(mu0)
   elif alt in('>','right','greater'):pval=1.0-_V(t_stat,df);shade=lambda u:u>=t_stat;ha_str='mu > '+_fmt_num(mu0)
   else:pval=2.0*(1.0-_V(abs(t_stat),df));shade=lambda u:abs(u)>=abs(t_stat);ha_str='mu != '+_fmt_num(mu0)
   lim=max(4.0,abs(t_stat)+1.0);curve=_f(lambda u:_aa(u,df),-lim,lim,shade);return{'ok':True,'dist':'Student-t','mode':'ttest','result':pval,'p_value':pval,'t_stat':t_stat,'df':df,'se':se,'result_str':'t = %s, p = %s'%(_fmt_num(t_stat,5),_fmt_num(pval,5)),'details':[('Ha',ha_str),('t',_fmt_num(t_stat,5)),('p-value',_fmt_num(pval,5)),('df',str(df)),('xbar',_fmt_num(xbar,5)),('SE',_fmt_num(se,5))],'curve':curve,'x_range':(-lim,lim),'discrete':False}
  if m=='tint':
   xs=p.get('xs',p.get('data',None))
   if xs is not None:
    s1=five_num_summary(xs)
    if not s1.get('ok')or s1['n']<2:return{'ok':False,'error':'t-interval requires at least 2 data values'}
    xbar,sx,n=s1['mean'],s1['sx'],s1['n']
   else:
    xbar=float(p.get('xbar',p.get('mean',0.0)));sx=float(p.get('sx',p.get('s',1.0)));n=int(p.get('n',10))
    if n<2 or sx<=0.0:return{'ok':False,'error':'Invalid n or sx for t-interval'}
   conf=float(p.get('conf',p.get('level',0.95)))
   if not(0.0<conf<1.0):return{'ok':False,'error':'Confidence level must be in (0, 1)'}
   df=n-1;se=sx/math.sqrt(n);t_star=_p(lambda u:_V(u,df),0.5*(1.0+conf),0.0,20.0);me=t_star*se;lo_ci,hi_ci=xbar-me,xbar+me;lim=max(4.0,t_star+1.0);curve=_f(lambda u:_aa(u,df),-lim,lim,lambda u:abs(u)<=t_star);res_str='(%s, %s)'%(_fmt_num(lo_ci,5),_fmt_num(hi_ci,5));return{'ok':True,'dist':'Student-t','mode':'tint','result':(lo_ci,hi_ci),'lo':lo_ci,'hi':hi_ci,'t_star':t_star,'me':me,'df':df,'se':se,'result_str':res_str,'details':[('Confidence',_fmt_num(conf*100.0,4)+'%'),('Interval',res_str),('df',str(df)),('t*',_fmt_num(t_star,5)),('ME',_fmt_num(me,5))],'curve':curve,'x_range':(-lim,lim),'discrete':False}
  df=float(p.get('df',p.get('v',10.0)))
  if df<=0.0:return{'ok':False,'error':'df must be > 0'}
  pdf_fn=lambda x:_aa(x,df);cdf_fn=lambda x:_V(x,df);xmin,xmax=-4.5,4.5
  if m=='pdf':x=float(p.get('x',0.0));res=pdf_fn(x);curve=_f(pdf_fn,min(xmin,x-1),max(xmax,x+1),lambda t:False);return{'ok':True,'dist':'Student-t','mode':'pdf','result':res,'result_str':_fmt_num(res,6),'details':[('df',_fmt_num(df)),('x',_fmt_num(x)),('f(x)',_fmt_num(res,6))],'curve':curve,'x_range':(xmin,xmax),'discrete':False}
  if m=='cdf':
   a=p.get('a',p.get('lo',p.get('lower',None)));b=p.get('b',p.get('hi',p.get('upper',None)));tail=str(p.get('tail','left')).lower()
   if a is not None and b is not None:
    a,b=float(a),float(b)
    if a>b:a,b=b,a
    res=max(0.0,cdf_fn(b)-cdf_fn(a));shade=lambda u:a<=u<=b
    if a<=-1e6:label='P(T <= %s)'%_fmt_num(b)
    elif b>=1e6:label='P(T >= %s)'%_fmt_num(a)
    else:label='P(%s <= T <= %s)'%(_fmt_num(a),_fmt_num(b))
    if abs(a)<1e6:xmin=min(xmin,a-1)
    if abs(b)<1e6:xmax=max(xmax,b+1)
   else:
    x=float(p.get('x',b if b is not None else(a if a is not None else 0.0)))
    if tail in('right','upper','>'):res=1.0-cdf_fn(x);shade=lambda u:u>=x;label='P(T >= %s)'%_fmt_num(x)
    else:res=cdf_fn(x);shade=lambda u:u<=x;label='P(T <= %s)'%_fmt_num(x)
    xmin,xmax=min(xmin,x-1),max(xmax,x+1)
   curve=_f(pdf_fn,xmin,xmax,shade);return{'ok':True,'dist':'Student-t','mode':'cdf','result':res,'result_str':_fmt_num(res,6),'details':[('df',_fmt_num(df)),(label,_fmt_num(res,6))],'curve':curve,'x_range':(xmin,xmax),'discrete':False}
  if m in('inv','invt','quantile'):
   area=float(p.get('p',p.get('area',0.95)))
   if not(0.0<area<1.0):return{'ok':False,'error':'Area/p must be in (0, 1)'}
   tail=str(p.get('tail','left')).lower()
   if tail in('center','centre','two'):hi_x=_p(cdf_fn,0.5*(1.0+area),0.0,20.0);lo_x=-hi_x;res=(lo_x,hi_x);res_str='[%s, %s]'%(_fmt_num(lo_x,5),_fmt_num(hi_x,5));curve=_f(pdf_fn,min(xmin,lo_x-1),max(xmax,hi_x+1),lambda u:lo_x<=u<=hi_x);details=[('df',_fmt_num(df)),('center area',_fmt_num(area)),('bounds',res_str)]
   elif tail in('right','upper'):x=_p(cdf_fn,1.0-area,-20.0,20.0);res=x;res_str=_fmt_num(x,6);curve=_f(pdf_fn,min(xmin,x-1),max(xmax,x+1),lambda u:u>=x);details=[('df',_fmt_num(df)),('right area',_fmt_num(area)),('t',res_str)]
   else:x=_p(cdf_fn,area,-20.0,20.0);res=x;res_str=_fmt_num(x,6);curve=_f(pdf_fn,min(xmin,x-1),max(xmax,x+1),lambda u:u<=x);details=[('df',_fmt_num(df)),('left area',_fmt_num(area)),('t',res_str)]
   return{'ok':True,'dist':'Student-t','mode':'inv','result':res,'result_str':res_str,'details':details,'curve':curve,'x_range':(xmin,xmax),'discrete':False}
  return{'ok':False,'error':'Unsupported Student-t mode: '+str(mode)}
 if d=='chi2':
  if m=='gof':
   obs=[float(v)for v in p.get('obs',p.get('observed',[]))]
   if len(obs)<2:return{'ok':False,'error':'Chi-square GOF needs >= 2 categories'}
   exp_in=p.get('exp',p.get('expected',None))
   if exp_in is None:tot=sum(obs);exp_v=[tot/len(obs)]*len(obs)
   else:
    exp_v=[float(v)for v in exp_in]
    if len(exp_v)!=len(obs):return{'ok':False,'error':'Observed and expected lengths differ'}
   chi2_stat=0.0;contribs=[]
   for o,e in zip(obs,exp_v):
    if e<=0.0:return{'ok':False,'error':'Expected counts must be > 0'}
    c=(o-e)*(o-e)/e;contribs.append(c);chi2_stat+=c
   df=len(obs)-1;pval=1.0-_Y(chi2_stat,df);xmax=max(df+4.0*math.sqrt(2.0*df),chi2_stat*1.25,10.0);curve=_f(lambda u:_X(u,df),0.0,xmax,lambda u:u>=chi2_stat);return{'ok':True,'dist':'Chi-square','mode':'gof','result':pval,'chi2':chi2_stat,'p_value':pval,'df':df,'contribs':contribs,'result_str':'chi2 = %s, p = %s'%(_fmt_num(chi2_stat,5),_fmt_num(pval,5)),'details':[('chi2',_fmt_num(chi2_stat,5)),('p-value',_fmt_num(pval,5)),('df',str(df))],'curve':curve,'x_range':(0.0,xmax),'discrete':False}
  df=float(p.get('df',p.get('v',5.0)))
  if df<=0.0:return{'ok':False,'error':'df must be > 0'}
  pdf_fn=lambda x:_X(x,df);cdf_fn=lambda x:_Y(x,df);xmax=max(df+4.0*math.sqrt(2.0*df),8.0)
  if m=='pdf':x=float(p.get('x',df));res=pdf_fn(x);curve=_f(pdf_fn,0.0,max(xmax,x*1.2),lambda u:False);return{'ok':True,'dist':'Chi-square','mode':'pdf','result':res,'result_str':_fmt_num(res,6),'details':[('df',_fmt_num(df)),('x',_fmt_num(x)),('f(x)',_fmt_num(res,6))],'curve':curve,'x_range':(0.0,xmax),'discrete':False}
  if m=='cdf':
   a=p.get('a',p.get('lo',p.get('lower',None)));b=p.get('b',p.get('hi',p.get('upper',None)));tail=str(p.get('tail','left')).lower()
   if a is not None and b is not None:
    a,b=max(0.0,float(a)),max(0.0,float(b))
    if a>b:a,b=b,a
    res=max(0.0,cdf_fn(b)-cdf_fn(a));shade=lambda u:a<=u<=b
    if a<=0.0 and b<1e6:label='P(X <= %s)'%_fmt_num(b)
    elif b>=1e6:label='P(X >= %s)'%_fmt_num(a)
    else:label='P(%s <= X <= %s)'%(_fmt_num(a),_fmt_num(b))
    if b<1e6:xmax=max(xmax,b*1.2)
    elif a<1e6:xmax=max(xmax,a*1.25)
   else:
    x=float(p.get('x',b if b is not None else(a if a is not None else df)))
    if tail in('right','upper','>'):res=1.0-cdf_fn(x);shade=lambda u:u>=x;label='P(X >= %s)'%_fmt_num(x)
    else:res=cdf_fn(x);shade=lambda u:u<=x;label='P(X <= %s)'%_fmt_num(x)
    xmax=max(xmax,x*1.2)
   curve=_f(pdf_fn,0.0,xmax,shade);return{'ok':True,'dist':'Chi-square','mode':'cdf','result':res,'result_str':_fmt_num(res,6),'details':[('df',_fmt_num(df)),(label,_fmt_num(res,6))],'curve':curve,'x_range':(0.0,xmax),'discrete':False}
  if m in('inv','quantile'):
   area=float(p.get('p',p.get('area',0.95)))
   if not(0.0<area<1.0):return{'ok':False,'error':'Area/p must be in (0, 1)'}
   tail=str(p.get('tail','left')).lower();target=(1.0-area)if tail in('right','upper')else area;x=_p(cdf_fn,target,0.0,xmax,nonneg=True);shade=(lambda u:u>=x)if tail in('right','upper')else(lambda u:u<=x);xmax=max(xmax,x*1.25);curve=_f(pdf_fn,0.0,xmax,shade);return{'ok':True,'dist':'Chi-square','mode':'inv','result':x,'result_str':_fmt_num(x,6),'details':[('df',_fmt_num(df)),('area',_fmt_num(area)),('x',_fmt_num(x,6))],'curve':curve,'x_range':(0.0,xmax),'discrete':False}
  return{'ok':False,'error':'Unsupported Chi-square mode: '+str(mode)}
 if d=='binomial':
  n=int(round(float(p.get('n',10))));prob=float(p.get('p',p.get('prob',0.5)))
  if n<0 or prob<0.0 or prob>1.0:return{'ok':False,'error':'Binomial requires n >= 0 and 0 <= p <= 1'}
  pmf_fn=lambda k:_al(k,n,prob);mu=n*prob;sd=math.sqrt(n*prob*(1.0-prob));kmin=max(0,int(math.floor(mu-4.0*max(sd,1.0))))if n>40 else 0;kmax=min(n,int(math.ceil(mu+4.0*max(sd,1.0))))if n>40 else n
  if m in('pmf','pdf'):k=int(round(float(p.get('k',p.get('x',0)))));res=pmf_fn(k);curve=_q(pmf_fn,min(kmin,k),max(kmax,k),lambda t:t==k);return{'ok':True,'dist':'Binomial','mode':'pmf','result':res,'result_str':_fmt_num(res,6),'details':[('n',str(n)),('p',_fmt_num(prob)),('P(X = %d)'%k,_fmt_num(res,6)),('mean',_fmt_num(mu)),('sd',_fmt_num(sd,5))],'curve':curve,'x_range':(float(kmin),float(kmax)),'discrete':True}
  if m=='cdf':
   a=p.get('a',p.get('lo',p.get('lower',None)));b=p.get('b',p.get('hi',p.get('upper',None)));tail=str(p.get('tail','left')).lower()
   if a is not None and b is not None:a_i,b_i=int(math.ceil(float(a))),int(math.floor(float(b)));res=max(0.0,_G(b_i,n,prob)-_G(a_i-1,n,prob));shade=lambda t:a_i<=t<=b_i;label='P(%d <= X <= %d)'%(a_i,b_i)
   else:
    k=int(math.floor(float(p.get('k',p.get('x',b if b is not None else(a if a is not None else 0))))))
    if tail in('right','upper','>'):res=1.0-_G(k-1,n,prob);shade=lambda t:t>=k;label='P(X >= %d)'%k
    else:res=_G(k,n,prob);shade=lambda t:t<=k;label='P(X <= %d)'%k
   curve=_q(pmf_fn,kmin,kmax,shade);return{'ok':True,'dist':'Binomial','mode':'cdf','result':res,'result_str':_fmt_num(res,6),'details':[('n',str(n)),('p',_fmt_num(prob)),(label,_fmt_num(res,6)),('mean',_fmt_num(mu)),('sd',_fmt_num(sd,5))],'curve':curve,'x_range':(float(kmin),float(kmax)),'discrete':True}
  return{'ok':False,'error':'Unsupported Binomial mode: '+str(mode)}
 if d=='poisson':
  lam=float(p.get('lam',p.get('lambda',p.get('l',p.get('mu',1.0)))))
  if lam<0.0:return{'ok':False,'error':'Poisson lambda must be >= 0'}
  pmf_fn=lambda k:_ak(k,lam);sd=math.sqrt(lam);kmin=max(0,int(math.floor(lam-4.0*max(sd,1.0))))if lam>25.0 else 0;kmax=max(10,int(math.ceil(lam+4.0*max(sd,1.0))))
  if m in('pmf','pdf'):k=int(round(float(p.get('k',p.get('x',0)))));res=pmf_fn(k);curve=_q(pmf_fn,min(kmin,max(0,k)),max(kmax,k),lambda t:t==k);return{'ok':True,'dist':'Poisson','mode':'pmf','result':res,'result_str':_fmt_num(res,6),'details':[('lambda',_fmt_num(lam)),('P(X = %d)'%k,_fmt_num(res,6)),('sd',_fmt_num(sd,5))],'curve':curve,'x_range':(float(kmin),float(kmax)),'discrete':True}
  if m=='cdf':
   a=p.get('a',p.get('lo',p.get('lower',None)));b=p.get('b',p.get('hi',p.get('upper',None)));tail=str(p.get('tail','left')).lower()
   if a is not None and b is not None:a_i,b_i=int(math.ceil(float(a))),int(math.floor(float(b)));res=max(0.0,_M(b_i,lam)-_M(a_i-1,lam));shade=lambda t:a_i<=t<=b_i;label='P(%d <= X <= %d)'%(a_i,b_i)
   else:
    k=int(math.floor(float(p.get('k',p.get('x',b if b is not None else(a if a is not None else 0))))))
    if tail in('right','upper','>'):res=1.0-_M(k-1,lam);shade=lambda t:t>=k;label='P(X >= %d)'%k
    else:res=_M(k,lam);shade=lambda t:t<=k;label='P(X <= %d)'%k
   curve=_q(pmf_fn,kmin,max(kmax,k if 'k' in locals()else kmax),shade);return{'ok':True,'dist':'Poisson','mode':'cdf','result':res,'result_str':_fmt_num(res,6),'details':[('lambda',_fmt_num(lam)),(label,_fmt_num(res,6)),('sd',_fmt_num(sd,5))],'curve':curve,'x_range':(float(kmin),float(kmax)),'discrete':True}
  return{'ok':False,'error':'Unsupported Poisson mode: '+str(mode)}
 return{'ok':False,'error':'Unhandled distribution'}
def __(c):
 s=c.strip()
 if s.startswith('analyze(')and s.endswith(')'):s=s[8:-1].strip()
 a=0
 for i,d in enumerate(s):
  if d in '([':a+=1
  elif d in ')]':a-=1
  elif d=='=' and a==0:
   b=s[:i].strip()
   if b in('y','f(x)','g(x)','h(x)')or(len(b)>=4 and b.endswith(')')and '(' in b):return s[i+1:].strip()
 return s
def _Q(c,var='x',a='rad'):
 s=c.replace('^','**').replace('\u2212','-').replace('\u03c0','pi');e=[];n=len(s)
 for i,g in enumerate(s):
  e.append(g)
  if i+1<n:
   f=s[i+1]
   if(g.isdigit()or g==')')and(f.isalpha()or f=='('):
    if not(g.isdigit()and f in('e','E')and i+2<n and(s[i+2].isdigit()or s[i+2]in '+-')):e.append('*')
   elif g==var and f=='(':
    if i==0 or not s[i-1].isalpha():e.append('*')
 d=''.join(e)
 try:code_obj=compile(d,'<f>','eval')
 except Exception:return lambda xv:None
 scale=(_PI/180.0)if a=='deg' else 1.0;inv_scale=(180.0/_PI)if a=='deg' else 1.0;ns={'__builtins__':{},'pi':_PI,'e':_E,'sin':lambda u:math.sin(u*scale),'cos':lambda u:math.cos(u*scale),'tan':lambda u:math.tan(u*scale),'sec':lambda u:1.0/math.cos(u*scale),'csc':lambda u:1.0/math.sin(u*scale),'cot':lambda u:math.cos(u*scale)/math.sin(u*scale),'asin':lambda u:math.asin(u)*inv_scale,'acos':lambda u:math.acos(u)*inv_scale,'atan':lambda u:math.atan(u)*inv_scale,'arcsin':lambda u:math.asin(u)*inv_scale,'arccos':lambda u:math.acos(u)*inv_scale,'arctan':lambda u:math.atan(u)*inv_scale,'sqrt':lambda u:math.sqrt(u)if u>=0 else float('nan'),'abs':abs,'ln':lambda u:math.log(u)if u>0 else float('nan'),'log':lambda u,b=10.0:(math.log(u)/math.log(b))if(u>0 and b>0 and b!=1)else float('nan'),'exp':math.exp}
 def ev(xv):
  ns[var]=float(xv)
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
def _y(a,var='x',angle_mode='rad'):
 b,fecas=_get_cas();parsed=None
 if b is not None and fecas is not None:
  try:parsed=b.parse_expr(a)
  except Exception:parsed=None
 if parsed is not None and fecas is not None:
  def ev_cas(xv):
   try:
    v=fecas.eval_num(parsed,{var:float(xv)},angle_mode=angle_mode)
    if v is not None and not(math.isnan(v)or math.isinf(v)):return float(v)
    return None
   except Exception:return None
  return ev_cas
 return _Q(a,var,angle_mode)
def _Z(a,e='x',c=1,b='rad'):
 _,d=_get_cas()
 if d is not None:
  try:
   q='diff(%s, %s)'%(a,e)if c==1 else 'diff(%s, %s, %d)'%(a,e,c);r=d.eval_cas(q,simplify=True,angle_mode=b)
   if r.get('ok')and r.get('exact'):return r['exact']
  except Exception:pass
 return None
def _j(d,f='x',b='rad'):
 _,c=_get_cas();e=[]
 if c is not None:
  try:
   r=c.eval_cas('solve(%s = 0, %s)'%(d,f),simplify=True,angle_mode=b)
   if r.get('ok')and r.get('exact'):
    g=r['exact']
    for a in g.replace('[','').replace(']','').split(','):
     a=a.strip()
     if '=' in a:a=a.split('=',1)[1].strip()
     if not a or 'i' in a.replace('pi','')or 'no ' in a.lower():continue
     v=c.eval_num(a,{},angle_mode=b)
     if v is not None and not(math.isnan(v)or math.isinf(v)):e.append((float(v),a))
  except Exception:pass
 return e
def _s(pts,tol=1e-4):
 pts=sorted(pts,key=lambda item:item[0]);a=[]
 for v,s in pts:
  if not a or abs(v-a[-1][0])>tol*(1.0+abs(v)):
   if abs(v)<1e-8:v,s=0.0,'0'
   a.append((v,s if s else _i(v)))
  else:
   if len(s)<len(a[-1][1])or('pi' in s and 'pi' not in a[-1][1]):a[-1]=(a[-1][0],s)
 return a
def _I(b,x,a=1):
 h=1e-5*(1.0+abs(x))
 if a==1:
  e=b(x+h);c=b(x-h)
  if e is None or c is None:return None
  return(e-c)/(2.0*h)
 d=1e-4*(1.0+abs(x));f=b(x+d);c=b(x);g=b(x-d)
 if f is None or c is None or g is None:return None
 return(f-2.0*c+g)/(d*d)
def _K(fn,lo,hi,nsteps=240):
 xs=[lo+(hi-lo)*i/nsteps for i in range(nsteps+1)];e=[fn(x)for x in xs];d=[];c=0.0
 for y in e:
  if y is not None and abs(y)<1e6 and abs(y)>c:c=abs(y)
 if c==0.0:c=1.0
 for i in range(nsteps+1):
  f=e[i]
  if f is not None and abs(f)<1e-7*(1.0+c):d.append((xs[i],_i(xs[i])));continue
  if i>0 and e[i-1]is not None and f is not None:
   if(e[i-1]<0.0)!=(f<0.0):
    if abs(e[i-1])>1e4 and abs(f)>1e4:continue
    a,b=xs[i-1],xs[i];j=e[i-1]
    for _ in range(44):
     m=0.5*(a+b);h=fn(m)
     if h is None:break
     if(h<0.0)==(j<0.0):a,j=m,h
     else:b=m
    r=0.5*(a+b);g=fn(r)
    if g is not None and abs(g)<1e-3*(1.0+c):d.append((r,_i(r)))
  if 0<i<nsteps and e[i-1]is not None and f is not None and e[i+1]is not None:
   if abs(f)<abs(e[i-1])and abs(f)<=abs(e[i+1])and(e[i-1]<0)==(e[i+1]<0):
    if abs(f)<0.05*c:
     a,b=xs[i-1],xs[i+1]
     for _ in range(36):
      k=a+(b-a)/3.0;l=b-(b-a)/3.0;n,o=fn(k),fn(l)
      if n is None or o is None:break
      if abs(n)<abs(o):b=l
      else:a=k
     r=0.5*(a+b);g=fn(r)
     if g is not None and abs(g)<1e-4*(1.0+c):d.append((r,_i(r)))
 return d
def _N(fn,lo,hi,nsteps=240):
 xs=[lo+(hi-lo)*i/nsteps for i in range(nsteps+1)];e=[fn(x)for x in xs];c=[]
 for i in range(nsteps+1):
  if e[i]is None:
   if i>0 and e[i-1]is not None:
    a,b=xs[i-1],xs[i]
    for _ in range(40):
     m=0.5*(a+b)
     if fn(m)is None:b=m
     else:a=m
    c.append((b,_i(b)))
   if i+1<=nsteps and e[i+1]is not None:
    a,b=xs[i],xs[i+1]
    for _ in range(40):
     m=0.5*(a+b)
     if fn(m)is None:a=m
     else:b=m
    c.append((a,_i(a)))
  elif i>0 and e[i-1]is not None:
   f,h=e[i-1],e[i]
   if((f>0)!=(h>0))and(abs(f)>25.0 or abs(h)>25.0):
    a,b=xs[i-1],xs[i]
    for _ in range(40):
     m=0.5*(a+b);g=fn(m)
     if g is None:a=b=m;break
     if(g>0)==(f>0):a,f=m,g
     else:b,h=m,g
    p=0.5*(a+b);j=fn(p)
    if j is None or abs(j)>1e4:c.append((p,_i(p)))
 for k in range(-20,21):
  for d in(1,2):
   v=k/float(d)
   if lo<=v<=hi:
    if fn(v)is None:
     l=fn(v-1e-4);n=fn(v+1e-4)
     if l is not None or n is not None:c.append((v,_i(v)))
 return c
def _T(l,e):
 c=False;i=e.lower()
 for t in('sin','cos','tan','sec','csc','cot'):
  if t in i:c=True;break
 if not c:return False,None
 g=[(_PI/2.0,'pi/2'),(_PI,'pi'),(2.0*_PI,'2*pi'),(4.0*_PI,'4*pi')];j=(0.37,1.29,-2.13,2.71)
 for f,h in g:
  k=True;d=0
  for m in j:
   a=l(m);b=l(m+f)
   if(a is None)!=(b is None):k=False;break
   if a is not None:
    d+=1
    if abs(a-b)>1e-5*(1.0+abs(a)):k=False;break
  if k and d>=2:return True,(f,h)
 return True,None
def _n(pts,signs,def_at,target_sign,var='x',closed=False,win=None):
 k=len(pts);a=[];j=0
 while j<=k:
  if signs[j]!=target_sign:j+=1;continue
  e=j
  while e<k and def_at[e]and signs[e+1]==target_sign:e+=1
  f=(j>0)or(win is not None);b=(e<k)or(win is not None);c=pts[j-1][1]if j>0 else(win[0]if win else None);d=pts[e][1]if e<k else(win[1]if win else None);g=closed and(j>0)and def_at[j-1];h=closed and(e<k)and def_at[e]
  if not f and not b:a.append('all real numbers')
  elif not f:a.append('%s %s %s'%(var,'<=' if h else '<',d))
  elif not b:a.append('%s %s %s'%(var,'>=' if g else '>',c))
  else:a.append('%s %s %s %s %s'%(c,'<=' if g else '<',var,'<=' if h else '<',d))
  j=e+1
 if not a:return 'none'
 return ' or '.join(a)
def _J(a,f='x',b='rad'):
 g=[];n=len(a);i=0
 while i<n:
  if a[i]=='/':
   j=i+1
   while j<n and a[j]==' ':j+=1
   if j<n and a[j]=='(':
    c=1;k=j+1
    while k<n and c>0:
     if a[k]=='(':c+=1
     elif a[k]==')':c-=1
     k+=1
    d=a[j+1:k-1];g.extend(_j(d,f,b))
   else:
    k=j
    while k<n and(a[k].isalnum()or a[k]in '._^'):k+=1
    d=a[j:k]
    if f in d:g.extend(_j(d,f,b))
  for e in('sqrt(','ln(','log('):
   if a.startswith(e,i):
    j=i+len(e);c=1;k=j
    while k<n and c>0:
     if a[k]=='(':c+=1
     elif a[k]==')':c-=1
     k+=1
    d=a[j:k-1]
    if ',' in d:d=d.split(',',1)[0]
    g.extend(_j(d,f,b))
  i+=1
 return g
def analyze_func(text,var='x',angle_mode='rad'):
 e=__(str(text))
 if not e:return{'ok':False,'error':'Empty expression','rows':[]}
 f=_y(e,var,angle_mode);q,m=_T(f,e)
 if q:
  if m is not None:an,ac=0.0,m[0];win_str=('0',m[1])
  else:an,ac=-2.0*_PI,2.0*_PI;win_str=('-2*pi','2*pi')
  scan_lo,scan_hi=an,ac
 else:an,ac=-12.0,12.0;win_str=None;scan_lo,scan_hi=-12.0,12.0
 raw_edges=_J(e,var,angle_mode);raw_edges.extend(_N(f,scan_lo,scan_hi))
 if q:raw_edges=[(v,s)for(v,s)in raw_edges if scan_lo-1e-4<=v<=scan_hi+1e-4]
 B=_s(raw_edges,tol=1e-3)
 def _test_pt(pts_list,j):
  k=len(pts_list)
  if win_str is not None:a=pts_list[j-1][0]if j>0 else scan_lo;b=pts_list[j][0]if j<k else scan_hi;return a+0.47*(b-a)
  if k==0:return 0.37
  if j==0:return pts_list[0][0]-1.0-0.5*abs(pts_list[0][0])
  if j==k:return pts_list[-1][0]+1.0+0.5*abs(pts_list[-1][0])
  return pts_list[j-1][0]+0.47*(pts_list[j][0]-pts_list[j-1][0])
 sd=[]
 for j in range(len(B)+1):t=_test_pt(B,j);sd.append(1 if f(t)is not None else 0)
 dp=[f(p[0])is not None for p in B]
 if not any(sd):return{'ok':False,'error':'No real values','rows':[]}
 P=all(sd)and all(dp);Q=all(sd)and any(not d for d in dp)
 if P:n='all real numbers'
 elif Q and win_str is None:ad=[var+' != '+B[i][1]for i in range(len(B))if not dp[i]];n=', '.join(ad)
 else:n=_n(B,sd,dp,1,var=var,closed=True,win=win_str)
 g=[];G=f(0.0)if(win_str is None or(scan_lo<=0.0<=scan_hi))else None
 if G is not None:X=_i(G);x='(0, %s)'%X;g.append({'kind':'yint','x':0.0,'y':G,'x_str':'0','y_str':X})
 else:x='none'
 raw_zeros=_j(e,var,angle_mode);raw_zeros.extend(_K(f,scan_lo,scan_hi))
 if q:raw_zeros=[(v,s)for(v,s)in raw_zeros if scan_lo-1e-4<=v<=scan_hi+1e-4]
 Z=_s(raw_zeros,tol=1e-3);I=[]
 for zv,zs in Z:
  yz=f(zv)
  if yz is not None and abs(yz)<1e-2:I.append('(%s, 0)'%zs);g.append({'kind':'zero','x':zv,'y':0.0,'x_str':zs,'y_str':'0'})
 J,K,H=True,True,0
 for ts in(0.37,1.29,2.13,0.61,3.7):
  a,b=f(ts),f(-ts)
  if(a is None)!=(b is None):J=K=False;H=1;break
  if a is None:continue
  H+=1;av=1e-4*(1.0+abs(a))
  if abs(a-b)>av:J=False
  if abs(a+b)>av:K=False
 if H==0:z='Neither'
 elif J:z='Even (symmetric about y-axis)'
 elif K:z='Odd (symmetric about origin)'
 else:z='Neither even nor odd'
 A=[];r=[]
 for i,(bv,bs)in enumerate(B):
  if dp[i]:continue
  S=sd[i]==1;T=sd[i+1]==1
  if not S and not T:continue
  ah=1e-5;aw=f(bv-ah)if S else None;U=f(bv-ah*0.1)if S else None;ax=f(bv+ah)if T else None;Y=f(bv+ah*0.1)if T else None;V=False
  if aw is not None and U is not None and abs(U)>50.0 and abs(U)>2.0*abs(aw):V=True
  if ax is not None and Y is not None and abs(Y)>50.0 and abs(Y)>2.0*abs(ax):V=True
  if V:A.append('%s = %s'%(var,bs))
  elif U is not None and Y is not None and abs(U-Y)<1e-2*(1.0+abs(U)):hv=0.5*(U+Y);r.append('(%s, %s)'%(bs,_i(hv)))
 y=[];h=[]
 if win_str is None:
  for F,aQ in((1.0,'x -> oo'),(-1.0,'x -> -oo')):
   if(F>0 and sd[-1]==0)or(F<0 and sd[0]==0):continue
   y1=f(F*1e4);y2=f(F*1e5);y3=f(F*1e6)
   if y1 is not None and y2 is not None and y3 is not None:
    if abs(y3-y2)<1e-3*(1.0+abs(y3))and abs(y2-y1)<1e-2*(1.0+abs(y2))and abs(y3)<1e7:
     R='y = '+_i(y3)
     if R not in y:y.append(R)
     continue
    m1=y1/(F*1e4);m2=y2/(F*1e5);m3=y3/(F*1e6)
    if abs(m3)>1e-4 and abs(m3-m2)<1e-3*(1.0+abs(m3))and abs(m2-m1)<1e-2*(1.0+abs(m2)):
     b2=y2-m3*(F*1e5);b3=y3-m3*(F*1e6)
     if abs(b3-b2)<1e-2*(1.0+abs(b3))and abs(b3)<1e6:
      r1=f(F*37.3);r2=f(F*91.7)
      if r1 is not None and r2 is not None:
       if abs(r1-(m3*F*37.3+b3))>1e-4 or abs(r2-(m3*F*91.7+b3))>1e-4:
        R='y = '+_x([m3,b3])
        if R not in h:h.append(R)
 C=_Z(e,var,1,angle_mode)
 if C is not None:d1_fn=_y(C,var,angle_mode);raw_crit=_j(C,var,angle_mode)
 else:d1_fn=lambda xv:_I(f,xv,1);raw_crit=[]
 raw_crit.extend(_K(d1_fn,scan_lo,scan_hi))
 if q:raw_crit=[(v,s)for(v,s)in raw_crit if scan_lo-1e-4<=v<=scan_hi+1e-4]
 _=_s(raw_crit,tol=1e-3);crit_pts=[]
 for cv,cs in _:
  if f(cv)is not None and f(cv-1e-4)is not None and f(cv+1e-4)is not None:crit_pts.append((cv,cs))
 Q1=_s(list(B)+list(crit_pts),tol=1e-3);s1=[]
 for j in range(len(Q1)+1):
  t=_test_pt(Q1,j)
  if f(t)is None:s1.append(2)
  else:
   dv=d1_fn(t)
   if dv is None:s1.append(2)
   elif dv>1e-7:s1.append(1)
   elif dv<-1e-7:s1.append(-1)
   else:s1.append(0)
 ap=[f(p[0])is not None for p in Q1];L=_n(Q1,s1,ap,1,var=var,closed=False,win=win_str);M=_n(Q1,s1,ap,-1,var=var,closed=False,win=win_str);u=[];w=[]
 for i,(qv,qs)in enumerate(Q1):
  if not ap[i]:continue
  if q and m is not None and qv>=ac-1e-3:continue
  sl=s1[i];sr=s1[i+1]
  if sl==1 and sr==-1:yv=f(qv);ys=_i(yv);u.append('(%s, %s)'%(qs,ys));g.append({'kind':'max','x':qv,'y':yv,'x_str':qs,'y_str':ys})
  elif sl==-1 and sr==1:yv=f(qv);ys=_i(yv);w.append('(%s, %s)'%(qs,ys));g.append({'kind':'min','x':qv,'y':yv,'x_str':qs,'y_str':ys})
 D=_Z(e,var,2,angle_mode)
 if D is not None:W=_y(D,var,angle_mode);raw_inf=_j(D,var,angle_mode)
 else:W=lambda xv:_I(f,xv,2);raw_inf=[]
 raw_inf.extend(_K(W,scan_lo,scan_hi))
 if q:raw_inf=[(v,s)for(v,s)in raw_inf if scan_lo-1e-4<=v<=scan_hi+1e-4]
 ae=_s(raw_inf,tol=1e-3);N=[]
 for iv,aH in ae:
  if f(iv)is not None and f(iv-1e-4)is not None and f(iv+1e-4)is not None:N.append((iv,aH))
 Q2=_s(list(B)+list(N),tol=1e-3);s2=[]
 for j in range(len(Q2)+1):
  t=_test_pt(Q2,j)
  if f(t)is None:s2.append(2)
  else:
   ar=W(t)
   if ar is None:s2.append(2)
   elif ar>1e-6:s2.append(1)
   elif ar<-1e-6:s2.append(-1)
   else:s2.append(0)
 aA=[f(p[0])is not None and d1_fn(p[0])is not None for p in Q2];O=_n(Q2,s2,aA,1,var=var,closed=False,win=win_str);E=_n(Q2,s2,aA,-1,var=var,closed=False,win=win_str);l=[]
 for i,(qv,qs)in enumerate(Q2):
  if f(qv)is None:continue
  if q and m is not None and qv>=ac-1e-3:continue
  sl,sr=s2[i],s2[i+1]
  if(sl==1 and sr==-1)or(sl==-1 and sr==1):yv=f(qv);ys=_i(yv);l.append('(%s, %s)'%(qs,ys));g.append({'kind':'inflection','x':qv,'y':yv,'x_str':qs,'y_str':ys})
 rows=[]
 def _add_row(label,val_str,as_math=True):rows.append((label,val_str,_spec2d(val_str)if as_math else('sym',val_str)))
 _add_row('Function','f(%s) = %s'%(var,e),True)
 if m is not None:_add_row('Period',m[1],True)
 _add_row('Domain',n,n!='all real numbers');_add_row('Symmetry',z,False);_add_row('y-intercept',x,x!='none');aa=', '.join(I)if I else 'none';_add_row('x-intercepts',aa,bool(I));o=[]
 if A:_add_row('Vertical asymptote',', '.join(A),True);o.extend(A)
 if y:_add_row('Horizontal asymptote',', '.join(y),True);o.extend(y)
 if h:_add_row('Slant asymptote',', '.join(h),True);o.extend(h)
 if r:_add_row('Hole',', '.join(r),True);o.extend(r)
 if not o:_add_row('Asymptotes','none',False)
 if C is not None:_add_row("f'(%s)"%var,C,True)
 ab=', '.join([var+' = '+c[1]for c in crit_pts])if crit_pts else 'none';_add_row('Critical numbers',ab,bool(crit_pts));_add_row('Increasing',L,L not in('none','all real numbers'));_add_row('Decreasing',M,M not in('none','all real numbers'));_add_row('Local max',', '.join(u)if u else 'none',bool(u));_add_row('Local min',', '.join(w)if w else 'none',bool(w))
 if D is not None:_add_row("f''(%s)"%var,D,True)
 _add_row('Concave up',O,O not in('none','all real numbers'));_add_row('Concave down',E,E not in('none','all real numbers'));_add_row('Inflection points',', '.join(l)if l else 'none',bool(l));return{'ok':True,'expr_str':e,'var':var,'domain':n,'symmetry':z,'intercepts':{'x':I,'y':None if x=='none' else x},'asymptotes':{'vertical':A,'horizontal':y,'slant':h,'holes':r},'deriv1':C,'critical':[c[1]for c in crit_pts],'monotonicity':{'increasing':L,'decreasing':M},'extrema':{'max':u,'min':w},'deriv2':D,'concavity':{'up':O,'down':E},'inflections':l,'key_points':g,'rows':rows}
def _register_cmds():
 _,a=_get_cas()
 if a is not None and hasattr(a,'register_pack_cmd'):
  def _cmd_analyze(args,env=None,angle_mode='rad'):
   c=args[0]if isinstance(args,(list,tuple))and args else str(args);b=analyze_func(c,angle_mode=angle_mode)
   if not b.get('ok'):return{'ok':False,'error':b.get('error','analyze failed')}
   a='Domain: %s | Max: %s | Min: %s'%(b['domain'],', '.join(b['extrema']['max'])or 'none',', '.join(b['extrema']['min'])or 'none',);return{'ok':True,'exact':a,'approx':None,'spec2d':('sym',a),'analyze':b}
  try:a.register_pack_cmd('analyze',_cmd_analyze)
  except Exception:pass
_register_cmds()

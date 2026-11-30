import math;import festep as _fs;from festep import(_FUNCS,_MPoly,_ceval,_eval_num_str,_fnum,_no,_norm,_ok,_ppoly,_qd,_qstr,_split,_st,_subv,_unpar,)
def factor_steps(expr_str):return _fs.factor_steps(expr_str)
def _n(f):
 s=_norm(f).strip()
 if not s:return None
 d,i,n=[],0,len(s)
 while i<n:
  c=s[i]
  if c.isspace():i+=1
  elif c.isdigit()or(c=='.' and i+1<n and s[i+1].isdigit()):
   j=i+1
   while j<n and(s[j].isdigit()or s[j]=='.'):j+=1
   d.append(('N',s[i:j]));i=j
  elif c.isalpha():
   j=i+1
   while j<n and(s[j].isalnum()or s[j]=='_'):j+=1
   d.append(('I',s[i:j]));i=j
  elif c in '+-*/^(),':d.append((c,c));i+=1
  else:return None
 ft=[]
 for k,tk in enumerate(d):
  ft.append(tk)
  if k+1<len(d):
   a,g=tk;b=d[k+1][0]
   if(a in('N',')')and b in('I','('))or(a==')' and b=='N')or(a=='I' and g not in _FUNCS and b in('I','(')):ft.append(('*','*'))
 pos,L=[0],len(ft);pk=lambda:ft[pos[0]]if pos[0]<L else('EOF',None)
 def eat(t=None):
  a=pk()
  if t is not None and a[0]!=t:raise ValueError()
  pos[0]+=1;return a
 def pa():
  a=pm()
  while pk()[0]in '+-':b=eat()[0];a=(b,a,pm())
  return a
 def pm():
  a=pu()
  while pk()[0]in '*/':b=eat()[0];a=(b,a,pu())
  return a
 def pu():
  if pk()[0]=='-':eat('-');return('neg',pu())
  if pk()[0]=='+':eat('+');return pu()
  return pp()
 def pp():
  b=pat()
  if pk()[0]=='^':eat('^');return('^',b,pu())
  return b
 def pat():
  b=pk()
  if b[0]=='N':eat('N');return('num',b[1])
  if b[0]=='I':
   c=eat('I')[1]
   if pk()[0]=='(':
    eat('(');a=[pa()]
    while pk()[0]==',':eat(',');a.append(pa())
    eat(')');return('call',c,a)
   return('sym',c)
  if b[0]=='(':eat('(');e=pa();eat(')');return e
  raise ValueError()
 try:r=pa();return r if pos[0]==L else None
 except Exception:return None
def _j(nd,v):
 t=nd[0]
 if t=='num':return False
 if t=='sym':return nd[1]==v
 if t=='neg':return _j(nd[1],v)
 if t=='call':return any(_j(a,v)for a in nd[2])
 return _j(nd[1],v)or _j(nd[2],v)
def _i(nd,b=0):
 t=nd[0]
 if t in('num','sym'):return nd[1]
 if t=='neg':s='-'+_i(nd[1],3);return '('+s+')' if b>2 else s
 if t=='call':return '%s(%s)'%(nd[1],', '.join(_i(a,0)for a in nd[2]))
 if t in '+-':s='%s %s %s'%(_i(nd[1],1),t,_i(nd[2],2 if t=='-' else 1));return '('+s+')' if b>1 else s
 if t in '*/':s='%s%s%s'%(_i(nd[1],2),t,_i(nd[2],3 if t=='/' else 2));return '('+s+')' if b>2 else s
 if t=='^':s='%s^%s'%(_i(nd[1],4),_i(nd[2],3));return '('+s+')' if b>3 else s
 return str(nd)
def _simp(s,am='rad'):return _ceval('simplify(%s)'%s,am)or s
_q={'sin':('cos(%s)',"d/du sin(u)=cos(u)"),'cos':('-sin(%s)',"d/du cos(u)=-sin(u)"),'tan':('sec(%s)^2',"d/du tan(u)=sec(u)^2"),'csc':('-csc(%s)*cot(%s)',"d/du csc(u)=-csc*cot"),'sec':('sec(%s)*tan(%s)',"d/du sec(u)=sec*tan"),'cot':('-csc(%s)^2',"d/du cot(u)=-csc^2"),'exp':('e^(%s)',"d/du e^u=e^u"),'ln':('1/(%s)',"d/du ln(u)=1/u"),'sqrt':('1/(2*sqrt(%s))',"d/du sqrt(u)=1/(2*sqrt(u))"),'asin':('1/sqrt(1-(%s)^2)',"d/du arcsin(u)"),'arcsin':('1/sqrt(1-(%s)^2)',"d/du arcsin(u)"),'acos':('-1/sqrt(1-(%s)^2)',"d/du arccos(u)"),'arccos':('-1/sqrt(1-(%s)^2)',"d/du arccos(u)"),'atan':('1/(1+(%s)^2)',"d/du arctan(u)"),'arctan':('1/(1+(%s)^2)',"d/du arctan(u)")}
def _f(c,v):
 o=_i(c)
 if not _j(c,v):return '0',[_st('Constant rule','Derivative of constant is 0','diff(%s, %s)'%(o,v),'0')]
 t=c[0]
 if t=='sym':return '1',[_st('Identity rule','d/d%s(%s) = 1'%(v,v),'diff(%s, %s)'%(v,v),'1')]
 if t=='neg':q,s=_f(c[1],v);r=q[1:]if q.startswith('-')else('-('+q+')' if('+' in q or '-' in q[1:])else '-'+q);return r,[_st('Constant multiple rule','Factor out -1','diff(%s, %s)'%(o,v),r,s)]
 if t in '+-':z,J=_f(c[1],v);l,K=_f(c[2],v);C=(l if t=='+' else(l[1:]if l.startswith('-')else '-'+l))if z=='0' else(z if l=='0' else '%s %s %s'%(z,t,('('+l+')')if(t=='-' and('+' in l or '-' in l[1:]))else l));return C,[_st('Sum rule' if t=='+' else 'Difference rule','Differentiate term by term','diff(%s, %s)'%(o,v),C,J+K)]
 if t=='*':
  u,w=c[1],c[2]
  if not _j(u,v):n,x=_f(w,v);g=_i(u,2);r=_simp('0' if n=='0' else(g if n=='1' else '%s*(%s)'%(g,n)));return r,[_st('Constant multiple rule','Pull constant %s outside'%g,'diff(%s, %s)'%(o,v),r,x)]
  if not _j(w,v):d,h=_f(u,v);m=_i(w,2);r=_simp('0' if d=='0' else(m if d=='1' else '(%s)*%s'%(d,m)));return r,[_st('Constant multiple rule','Pull constant %s outside'%m,'diff(%s, %s)'%(o,v),r,h)]
  d,h=_f(u,v);n,x=_f(w,v);a='(%s)*(%s) + (%s)*(%s)'%(d,_i(w,2),_i(u,2),n);r=_simp(a);i=[_st('Product rule',"(u*v)' = u'*v + u*v'",'diff(%s, %s)'%(o,v),a,h+x)]
  if r!=a:i.append(_st('Simplify','Combine terms',a,r))
  return r,i
 if t=='/':
  u,w=c[1],c[2]
  if not _j(w,v):d,h=_f(u,v);m=_i(w,3);r=_simp('(%s)/(%s)'%(d,m));return r,[_st('Constant multiple rule','Pull 1/%s outside'%m,'diff(%s, %s)'%(o,v),r,h)]
  d,h=_f(u,v);n,x=_f(w,v);g,m=_i(u,2),_i(w,2);a='((%s)*(%s) - (%s)*(%s))/(%s)^2'%(d,m,g,n,m);r=_simp(a);i=[_st('Quotient rule',"(u/v)' = (u'*v - u*v')/v^2",'diff(%s, %s)'%(o,v),a,h+x)]
  if r!=a:i.append(_st('Simplify','Simplify quotient',a,r))
  return r,i
 if t=='^':
  b,e=c[1],c[2];D,E=_j(b,v),_j(e,v);j,y=_i(b,3),_i(e,3)
  if D and not E:
   F=_eval_num_str(y);p=_fnum(F-1.0)if F is not None else '(%s-1)'%y;G='1' if p=='0' else(j if p=='1' else '%s^%s'%(j,p));f=y if G=='1' else '%s*%s'%(y,G)
   if b==('sym',v):r=_simp(f);return r,[_st('Power rule','d/d%s(%s^n) = n*%s^(n-1)'%(v,v,v),'diff(%s, %s)'%(o,v),r)]
   L,M=_f(b,v);a='(%s)*(%s)'%(f,L);r=_simp(a);i=[_st('Chain rule','Power rule with u = '+j,'diff(%s, %s)'%(o,v),a,M)]
   if r!=a:i.append(_st('Simplify','Simplify product',a,r))
   return r,i
  if not D and E:H,N=_f(e,v);I='' if j=='e' else '*ln(%s)'%j;r=_simp('%s%s'%(o,I)if H=='1' else '%s%s*(%s)'%(o,I,H));return r,[_st('Exponential rule' if e==('sym',v)else 'Chain rule','d/d%s(%s^u)'%(v,j),'diff(%s, %s)'%(o,v),r,[]if e==('sym',v)else N)]
  d,h=_f(b,v);O,P=_f(e,v);r=_simp('(%s)*((%s)*ln(%s) + (%s)*(%s)/(%s))'%(o,O,j,y,d,j));return r,[_st('Logarithmic differentiation','Rewrite u^v = e^(v*ln(u))','diff(%s, %s)'%(o,v),r,h+P)]
 if t=='call':
  A,k=c[1].lower(),c[2];u=k[0];g=_i(u)
  if A=='log':j=_i(k[1])if len(k)>1 else '10';f,s='1/((%s)*ln(%s))'%(g,j),'d/du log_%s(u)'%j
  elif A in _q:B,s=_q[A];f=B%(g,g)if B.count('%s')==2 else B%g
  else:return(_ceval('diff(%s, %s)'%(o,v))or o),[]
  if u==('sym',v):r=_simp(f);return r,[_st('Known derivative',s,'diff(%s, %s)'%(o,v),r)]
  d,h=_f(u,v);a='(%s)*(%s)'%(f,d);r=_simp(a);i=[_st('Chain rule','%s with u = %s'%(s,g),'diff(%s, %s)'%(o,v),a,h)]
  if r!=a:i.append(_st('Simplify','Multiply outer and inner derivatives',a,r))
  return r,i
 return '0',[]
def deriv_steps(ex,v='x',order=1,am='rad'):
 b,d=ex,[];a='diff(%s, %s)'%(ex,v)if order==1 else 'diff(%s, %s, %d)'%(ex,v,order)
 for k in range(1,order+1):
  c=_n(b)
  if c is None:return _no('Derivative',a)
  r,f=_f(c,v)
  if order>1:d.append(_st('Derivative #%d'%k,'Differentiate wrt '+v,'diff(%s, %s)'%(b,v),r,f))
  else:d.extend(f)
  b=r
 e=_ceval(a,am);return _ok('Derivative',a,e if(e and 'diff(' not in e)else b,d,['Differentiation Rules'])
def _p(V,v='x',W='rad'):
 s=_norm(V).strip();h=s.replace(' ','');e='integrate(%s, %s)'%(s,v);f=_ceval(e,W)
 if f:
  f=f.strip()
  if f.endswith('+ C'):f=f[:-3].strip()
  elif f.endswith('+C'):f=f[:-2].strip()
  if 'integrate(' in f or 'int(' in f:f=None
 F=(('x*sin(x)','x','sin(x)*dx','dx','-cos(x)','-cos(x)','-x*cos(x) + sin(x)'),('x*cos(x)','x','cos(x)*dx','dx','sin(x)','sin(x)','x*sin(x) + cos(x)'),('x*e^x','x','e^x*dx','dx','e^x','e^x','(x - 1)*e^x'),('x*exp(x)','x','e^x*dx','dx','e^x','e^x','(x - 1)*e^x'),('ln(x)','ln(x)','dx','(1/x)*dx','x','1','x*ln(x) - x'),('x*ln(x)','ln(x)','x*dx','(1/x)*dx','x^2/2','x/2','(x^2/2)*ln(x) - x^2/4'),('arctan(x)','arctan(x)','dx','1/(1+x^2)*dx','x','x/(1+x^2)','x*arctan(x) - ln(1+x^2)/2'),('atan(x)','arctan(x)','dx','1/(1+x^2)*dx','x','x/(1+x^2)','x*arctan(x) - ln(1+x^2)/2'),('arcsin(x)','arcsin(x)','dx','1/sqrt(1-x^2)*dx','x','x/sqrt(1-x^2)','x*arcsin(x) + sqrt(1-x^2)'),('x^2*e^x','x^2','e^x*dx','2*x*dx','e^x','2*x*e^x','(x^2 - 2*x + 2)*e^x'),('x^2*sin(x)','x^2','sin(x)*dx','2*x*dx','-cos(x)','-2*x*cos(x)','(2 - x^2)*cos(x) + 2*x*sin(x)'),('x^2*cos(x)','x^2','cos(x)*dx','2*x*dx','sin(x)','2*x*sin(x)','(x^2 - 2)*sin(x) + 2*x*cos(x)'),('e^x*sin(x)','sin(x)','e^x*dx','cos(x)*dx','e^x','e^x*cos(x)','e^x*(sin(x) - cos(x))/2'),('e^x*cos(x)','cos(x)','e^x*dx','-sin(x)*dx','e^x','-e^x*sin(x)','e^x*(sin(x) + cos(x))/2'),('sec(x)^3','sec(x)','sec(x)^2*dx','sec(x)*tan(x)*dx','tan(x)','sec(x)*tan(x)^2','(sec(x)*tan(x) + ln(abs(sec(x)+tan(x))))/2'),);G=h if v=='x' else _subv(h,v,'x').replace('(','').replace(')','')
 for X,u,dv,du,vv,vdu,ant in F:
  if G==X:
   if v!='x':u,dv,du,vv,vdu,ant=[_subv(z,'x',v)for z in(u,dv,du,vv,vdu,ant)]
   d=f or ant;return d,[_st('Integration by parts (LIATE)','u = %s, dv = %s => du = %s, v = %s'%(u,dv,du,vv),e,'u=%s, dv=%s, du=%s, v=%s'%(u,dv,du,vv)),_st('Apply u*v - int(v*du)','Substitute into IBP formula',None,'(%s)*(%s) - integrate(%s, %s)'%(u,vv,vdu,v)),_st('Evaluate remaining integral','Finish antiderivative',None,d+' + C')]
 g={'sin(%s)^2'%v:('Half-angle identity','sin^2 = (1-cos(2%s))/2'%v,'%s/2 - sin(2*%s)/4'%(v,v)),'cos(%s)^2'%v:('Half-angle identity','cos^2 = (1+cos(2%s))/2'%v,'%s/2 + sin(2*%s)/4'%(v,v)),'tan(%s)^2'%v:('Pythagorean identity','tan^2 = sec^2 - 1','tan(%s) - %s'%(v,v))}
 if h in g:H,Y,ant=g[h];d=f or ant;return d,[_st(H,Y,e,d+' + C')]
 if h.startswith('sqrt(')and h.endswith(')')and '%s^2'%v in h:
  p=h[5:-1];o=_ppoly(p)
  if o is not None and o.tdeg()==2 and o.vars()==[v]:
   Z,c1,r=o.terms.get(((v,2),),(0,1)),o.terms.get(((v,1),),(0,1)),o.terms.get((),(0,1))
   if c1[0]==0 and Z==(-1,1)and r[0]>0:w=_fnum(math.sqrt(r[0]/r[1]));d=f or '(%s/2)*sqrt(%s) + (%s/2)*arcsin(%s/%s)'%(v,p,_qstr(r),v,w);return d,[_st('Trigonometric substitution','Let %s = %s*sin(t)'%(v,w),e,'integrate(%s*cos(t)^2, t)'%_qstr(r)),_st('Back-substitute','Use right triangle for t',None,d+' + C')]
 x=_split(s,'/')
 if len(x)==2:
  y,k=_ppoly(x[0]),_ppoly(x[1])
  if y is not None and k is not None and k.vars()==[v]and k.tdeg()==2 and y.tdeg()<2:
   a,b,c=k.terms.get(((v,2),),(0,1)),k.terms.get(((v,1),),(0,1)),k.terms.get((),(0,1));j,A,I=a[0]/a[1],b[0]/b[1],c[0]/c[1];D=A*A-4*j*I
   if D>1e-9:
    O=math.sqrt(D);l,n=(-A-O)/(2*j),(-A+O)/(2*j);Q,R=_eval_num_str(x[0],{v:l}),_eval_num_str(x[0],{v:n})
    if Q is not None and R is not None:Ac,Bc=Q/(j*(l-n)),R/(j*(n-l));J,K=_fnum(Ac),_fnum(Bc);L=v if abs(l)<1e-9 else('%s - %s'%(v,_fnum(l))if l>0 else '%s + %s'%(v,_fnum(-l)));M=v if abs(n)<1e-9 else('%s - %s'%(v,_fnum(n))if n>0 else '%s + %s'%(v,_fnum(-n)));S='(%s)/(%s) + (%s)/(%s)'%(J,L,K,M);ant=('%s*ln(abs(%s)) + %s*ln(abs(%s))'%(J,L,K,M)).replace('+ -','- ');d=f or ant;return d,[_st('Factor denominator','Split into linear factors',k.to_str(),'(%s)*(%s)'%(L,M)),_st('Partial fraction decomposition','A=%s, B=%s via cover-up'%(J,K),s,S),_st('Integrate each term','int(1/(x-r)) = ln|x-r|','integrate(%s, %s)'%(S,v),d+' + C')]
   elif abs(A)<1e-9 and j>0 and I>0 and y.is_const():T=math.sqrt(I/j);d=f or '%s*arctan(%s/%s)'%(_fnum((y.cval()[0]/y.cval()[1])/(j*T)),v,_fnum(T));return d,[_st('Arctangent formula','int(1/(a^2+x^2))=(1/a)*arctan(x/a)',e,d+' + C')]
 B=_n(s)
 if B is not None and f is not None:
  cands=[]
  def gather(nd):
   t=nd[0]
   if t=='call' and nd[2]:
    if _j(nd[2][0],v)and nd[2][0]!=('sym',v):cands.append(nd[2][0])
    for a in nd[2]:gather(a)
   elif t in('^','/'):
    for b in(nd[1],nd[2]):
     if t=='^' or b is nd[2]:
      if _j(b,v)and b!=('sym',v):cands.append(b)
     gather(b)
   elif t in '+-*':gather(nd[1]);gather(nd[2])
   elif t=='neg':gather(nd[1])
  gather(B)
  if 'ln(%s)'%v in h and '/'+v in h:cands.insert(0,('call','ln',[('sym',v)]))
  N=f.replace(' ','')
  for U in cands:
   E=_i(U);du,_=_f(U,v)
   if du!='0' and E.replace(' ','')in N:return f,[_st('u-Substitution','Let u = %s, du = (%s)*d%s'%(E,du,v),e,'u = %s, du = (%s)*d%s'%(E,du,v)),_st('Integrate in u & back-substitute','Replace u with '+E,None,f+' + C')]
 P=_ppoly(s)
 if P is not None and(not P.vars()or P.vars()==[v]):
  rts,i=[],[]
  for m in P.ckeys():q=P.terms[m];pw=m[0][1]if m else 0;nq=_qd(q,(pw+1,1));tm=_MPoly({((v,pw+1),):nq}).to_str();i.append(_st('Constant rule' if pw==0 else 'Power rule','int(%s^%d)'%(v,pw),'integrate(%s, %s)'%(_MPoly({m:q}).to_str(),v),tm));rts.append((nq,pw+1))
  ant=_MPoly({((v,pw),):nq for nq,pw in rts}).to_str();st=(i if len(rts)==1 else[_st('Sum and power rules','Integrate term by term',e,ant,i)])+[_st('Add + C','Constant of integration',None,ant+' + C')];return ant,st
 C={'1/'+v:('ln(abs(%s))'%v,'Integral of 1/x'),'sin('+v+')':('-cos(%s)'%v,'Known integral'),'cos('+v+')':('sin(%s)'%v,'Known integral'),'sec('+v+')^2':('tan(%s)'%v,'Known integral'),'e^'+v:('e^'+v,'Known integral'),'exp('+v+')':('e^'+v,'Known integral'),'1/(1+%s^2)'%v:('arctan(%s)'%v,'Arctangent formula'),'1/sqrt(1-%s^2)'%v:('arcsin(%s)'%v,'Arcsine formula')}
 if h in C:ant,H=C[h];d=f or ant;return d,[_st(H,'Apply standard antiderivative',e,d+' + C')]
 if f is not None:return f,[_st('Evaluate antiderivative','Standard integration rules',e,f+' + C')]
 return None,[]
def integral_steps(ex,v='x',lo=None,hi=None,am='rad'):
 if lo is None or hi is None:a='integrate(%s, %s)'%(ex,v);b,h=_p(ex,v,am);return _ok('Indefinite Integral',a,b+' + C',h,['Antiderivative'])if b is not None else _no('Integral',a)
 a='integrate(%s, %s, %s, %s)'%(ex,v,lo,hi);b,h=_p(ex,v,am)
 if b is None:return _no('Definite Integral',a)
 f,g=str(lo).strip(),str(hi).strip();d=_ceval(a,am);c=[_st('Find antiderivative F(%s)'%v,'Indefinite integral first','integrate(%s, %s)'%(ex,v),'F(%s) = %s'%(v,b),h)]
 if f.lower()in('-oo','oo','-inf','inf')or g.lower()in('oo','-oo','inf','-inf'):c.append(_st('Improper integral as limit','Replace infinite bound with t -> oo',a,d or 'limit'));return _ok('Improper Integral',a,d,c,['Improper FTC'])if d else _no('Improper Integral',a)
 c.append(_st('Fundamental Theorem of Calculus','Evaluate F(%s) - F(%s)'%(g,f),a,'(%s) - (%s)'%(_subv(b,v,g),_subv(b,v,f))))
 if d and 'integrate(' not in d and 'int(' not in d:e=d
 else:i,j=_eval_num_str(b,{v:_eval_num_str(g,am=am)},am),_eval_num_str(b,{v:_eval_num_str(f,am=am)},am);e=_fnum(i-j)if(i is not None and j is not None)else '(%s)-(%s)'%(_subv(b,v,g),_subv(b,v,f))
 c.append(_st('Simplify','Exact definite integral',None,e));return _ok('Definite Integral',a,e,c,['Fundamental Theorem of Calculus'])
def limit_steps(ex,v='x',tgt='0',direc=None,am='rad'):
 s,h=_norm(ex).strip(),_norm(str(tgt)).strip();b='limit(%s, %s, %s)'%(s,v,h)if not direc else 'limit(%s, %s, %s, %s)'%(s,v,h,direc);a,e=[],_ceval(b,am)
 if h.lower()in('oo','+oo','inf','+inf','-oo','-inf'):
  H=-1.0 if h.startswith('-')else 1.0;j=_split(s,'/')
  if len(j)==2:
   o,p=_ppoly(j[0]),_ppoly(j[1])
   if o is not None and p is not None and len(set(o.vars())|set(p.vars()))<=1:
    u,w=o.tdeg(),p.tdeg();a.append(_st('Divide by highest power','Divide top & bottom by %s^%d'%(v,max(u,w)),b,'deg %d vs %d'%(u,w)))
    if u<w:c='0'
    elif u==w:c=_qstr(_qd(o.lc(),p.lc()))
    else:I=_qd(o.lc(),p.lc());c='oo' if((1 if I[0]>0 else-1)*(1 if(H>0 or(u-w)%2==0)else-1))>0 else '-oo'
    a.append(_st('Evaluate limit at infinity','Lower-order terms -> 0',None,c));return _ok('Limit at Infinity',b,c,a,['Leading Terms'])
  if len(j)==2 and e:f=_ceval('diff(%s, %s)'%(j[0],v))or _f(_n(j[0]),v)[0];g=_ceval('diff(%s, %s)'%(j[1],v))or _f(_n(j[1]),v)[0];a.append(_st("L'Hopital's rule",'oo/oo: differentiate top & bottom',b,'limit((%s)/(%s), %s, %s)'%(f,g,v,h)));a.append(_st('Evaluate limit','Simplify limit',None,e));return _ok('Limit at Infinity',b,e,a,["L'Hopital's Rule"])
  return _ok('Limit at Infinity',b,e,[_st('Evaluate limit','Asymptotic behavior',b,e)],['Asymptotics'])if e else _no('Limit',b)
 i=_eval_num_str(h,am=am)
 if i is None:return _no('Limit',b)
 d=_eval_num_str(s,{v:i},am)
 if d is not None:
  D,E=_eval_num_str(s,{v:i-1e-6},am),_eval_num_str(s,{v:i+1e-6},am)
  if(D is None or abs(D-d)<1e-2*(1+abs(d)))and(E is None or abs(E-d)<1e-2*(1+abs(d))):c=e if(e and 'limit(' not in e)else _fnum(d);return _ok('Limit',b,c,[_st('Direct substitution','Continuous at %s = %s'%(v,h),b,c)],['Direct Substitution'])
 j=_split(s,'/')
 if len(j)==2:
  k,r=_unpar(j[0]),_unpar(j[1]);z,A=_eval_num_str(k,{v:i},am),_eval_num_str(r,{v:i},am)
  if z is not None and A is not None and abs(z)<1e-7 and abs(A)<1e-7:
   o,p=_ppoly(k),_ppoly(r)
   if o is not None and p is not None:J,K=factor_steps(k),factor_steps(r);a.append(_st('Check form','Direct substitution gives 0/0',b,'0/0'));a.append(_st('Factor and cancel','Cancel common factor (%s - %s)'%(v,h),s,'(%s)/(%s)'%(J['answer_str']or k,K['answer_str']or r)));L=_eval_num_str(s,{v:i+1e-6},am);c=e if(e and 'limit(' not in e)else _fnum(L);a.append(_st('Direct substitution','Substitute %s = %s'%(v,h),None,c));return _ok('Limit (Factor & Cancel)',b,c,a,['Factor and Cancel'])
   if 'sqrt(' in k and('-' in k or '+' in k):l=k.replace('-','+')if '-' in k else k.replace('+','-');a.append(_st('Check form','0/0 indeterminate form',b,'0/0'));a.append(_st('Multiply by conjugate','Multiply top & bottom by (%s)'%l,s,'((%s)*(%s))/((%s)*(%s))'%(k,l,r,l)));c=e if(e and 'limit(' not in e)else _fnum(_eval_num_str(s,{v:i+1e-6},am));a.append(_st('Cancel & substitute','Evaluate at %s = %s'%(v,h),None,c));return _ok('Limit (Conjugate)',b,c,a,['Conjugate'])
   a.append(_st('Check form','0/0 indeterminate form',b,'0/0'));B,C=k,r
   for _ in range(3):
    F,G=_n(B),_n(C)
    if F is None or G is None:break
    f,_=_f(F,v);g,_=_f(G,v);a.append(_st("L'Hopital's rule",'Differentiate top & bottom','limit((%s)/(%s), %s, %s)'%(B,C,v,h),'limit((%s)/(%s), %s, %s)'%(f,g,v,h)));x,q=_eval_num_str(f,{v:i},am),_eval_num_str(g,{v:i},am)
    if x is not None and q is not None and abs(q)>1e-8:c=e if(e and 'limit(' not in e)else _fnum(x/q);a.append(_st('Direct substitution','Substitute %s = %s'%(v,h),None,c));return _ok("Limit (L'Hopital's Rule)",b,c,a,["L'Hopital's Rule"])
    B,C=f,g
  if A is not None and abs(A)<1e-7 and(z is None or abs(z)>1e-6):
   m,n=_eval_num_str(s,{v:i-1e-5},am),_eval_num_str(s,{v:i+1e-5},am);t,y=('oo' if(m and m>0)else '-oo'),('oo' if(n and n>0)else '-oo')
   if direc in('-',-1,'-1'):return _ok('One-Sided Limit',b,t,[_st('Left-hand limit','c/0 pole',b,t)],['One-Sided Check'])
   if direc in('+',1,'+1','1'):return _ok('One-Sided Limit',b,y,[_st('Right-hand limit','c/0 pole',b,y)],['One-Sided Check'])
   a.append(_st('Check one-sided limits','Evaluate left & right at pole',b,'left=%s, right=%s'%(t,y)));c=t if t==y else 'does not exist';a.append(_st('One-sided conclusion','Both sides agree' if t==y else 'Left != right limit',None,c));return _ok('Limit',b,c,a,['One-Sided Check'])
 m,n=_eval_num_str(s,{v:i-1e-5},am),_eval_num_str(s,{v:i+1e-5},am)
 if m is not None and n is not None:
  if abs(m-n)>1e-3*(1+abs(m)+abs(n)):return _ok('Limit (DNE)',b,'does not exist',[_st('One-sided limits differ','left=%s, right=%s'%(_fnum(m),_fnum(n)),b,'does not exist')],['One-Sided Check'])
  c=e if(e and 'limit(' not in e)else _fnum(0.5*(m+n));return _ok('Limit',b,c,[_st('Evaluate limit','Approach %s = %s'%(v,h),b,c)],['Limit'])
 return _no('Limit',b)
def _fb_sum(ts,v,lo,hi):
 a='sum(%s, %s, %s, %s)'%(ts,v,lo,hi);b=int(round(float(lo)))
 if hi.strip().lower()not in('oo','inf','+oo','infinity'):
  d=0.0
  for k in range(b,int(round(float(hi)))+1):
   f=_eval_num_str(ts,{v:k})
   if f is None:return _no('Sum',a)
   d+=f
  c=_fnum(d);return _ok('Finite Sum',a,c,[_st('Direct summation','Add terms',a,c)],['Direct Summation'])
 rvs=[]
 for k in range(max(b,1),max(b,1)+4):
  e,g=_eval_num_str(ts,{v:k}),_eval_num_str(ts,{v:k+1})
  if e is None or g is None or abs(e)<1e-12:rvs=[];break
  rvs.append(g/e)
 if len(rvs)==4 and all(abs(r-rvs[0])<1e-7 for r in rvs[1:]):
  r=rvs[0]
  if abs(r)<1.0:c=_fnum(_eval_num_str(ts,{v:b})/(1.0-r));return _ok('Geometric Series',a,c,[_st('Common ratio','r = '+_fnum(r),a,'r = '+_fnum(r)),_st('Geometric sum','|r| < 1 => a_0/(1-r)',None,c)],['Geometric Series'])
  return _ok('Geometric Series',a,'diverges',[_st('Common ratio','|r| >= 1 => diverges',a,'diverges')],['Geometric Series'])
 h=ts.replace(' ','')
 if h in('1/(%s*(%s+1))'%(v,v),'1/(%s^2+%s)'%(v,v)):c=_fnum(1.0/b);return _ok('Telescoping Series',a,c,[_st('Partial fractions','1/%s - 1/(%s+1)'%(v,v),ts,'1/%s - 1/(%s+1)'%(v,v)),_st('Telescoping sum','Middle terms cancel',None,c)],['Telescoping'])
 if h=='1/%s^2'%v and b==1:return _ok('p-Series',a,'pi^2/6',[_st('p-Series Test','p = 2 > 1 converges',a,'p = 2 > 1'),_st('Basel sum','Exact Euler value',a,'pi^2/6')],['p-Series'])
 i=_eval_num_str(ts,{v:500})
 if i is not None and abs(i)>1e-3:return _ok('Test for Divergence',a,'diverges',[_st('Test for Divergence','Terms do not go to 0','lim(%s, %s, oo)'%(ts,v),'diverges')],['Divergence Test'])
 return _no('Series',a)
def _fb_taylor(ex,v='x',ctr='0',ord_s='4',am='rad'):
 a=_eval_num_str(ctr,am=am)
 if a is None:return _no('Taylor Polynomial',ex)
 m=max(1,min(6,int(float(ord_s))));c='taylor(%s, %s, %s, %d)'%(ex,v,ctr,m);d,n,b,e=ex,[],[],1;f=v if abs(a)<1e-11 else '(%s - %s)'%(v,ctr)
 for k in range(m+1):
  if k>0:
   e*=k;g=_n(d)
   if g is None:return _no('Taylor Polynomial',c)
   d,_=_f(g,v);n.append(_st('Derivative #%d'%k,'Differentiate wrt '+v,None,'f^(%d)(%s) = %s'%(k,v,d)))
  p=_eval_num_str(d,{v:a},am)
  if p is None:return _no('Taylor Polynomial',c)
  o=p/e
  if abs(o)>1e-10:h,i=o<0,_fnum(abs(o));l=i if k==0 else(f if(k==1 and i=='1')else('%s*%s'%(i,f)if k==1 else('%s^%d'%(f,k)if i=='1' else '%s*%s^%d'%(i,f,k))));b.append((('-'+l)if h else l)if not b else((' - '+l)if h else(' + '+l)))
 j=(''.join(b)if b else '0')+' + O(%s^%d)'%(f,m+1);n.append(_st('Taylor polynomial','Assemble f^(k)(a)/k!*(%s)^k'%f,None,j));return _ok('Taylor Polynomial',c,j,n,['Taylor Formula'])

import math;import festep as _fs;from festep import(_FUNCS,_MPoly,_ceval,_eval_num_str,_fnum,_no,_norm,_ok,_ppoly,_qd,_qstr,_split,_st,_subv,_unpar,)
def factor_steps(expr_str):return _fs.factor_steps(expr_str)
def _pcast(text):
 s=_norm(text).strip()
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
   a,f=tk;b=d[k+1][0]
   if(a in('N',')')and b in('I','('))or(a==')' and b=='N')or(a=='I' and f not in _FUNCS and b in('I','(')):ft.append(('*','*'))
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
def _b(nd,v):
 t=nd[0]
 if t=='num':return False
 if t=='sym':return nd[1]==v
 if t=='neg':return _b(nd[1],v)
 if t=='call':return any(_b(a,v)for a in nd[2])
 return _b(nd[1],v)or _b(nd[2],v)
def _a(nd,b=0):
 t=nd[0]
 if t in('num','sym'):return nd[1]
 if t=='neg':s='-'+_a(nd[1],3);return '('+s+')' if b>2 else s
 if t=='call':return '%s(%s)'%(nd[1],', '.join(_a(a,0)for a in nd[2]))
 if t in '+-':s='%s %s %s'%(_a(nd[1],1),t,_a(nd[2],2 if t=='-' else 1));return '('+s+')' if b>1 else s
 if t in '*/':s='%s%s%s'%(_a(nd[1],2),t,_a(nd[2],3 if t=='/' else 2));return '('+s+')' if b>2 else s
 if t=='^':s='%s^%s'%(_a(nd[1],4),_a(nd[2],3));return '('+s+')' if b>3 else s
 return str(nd)
def _c(s,a='rad'):
 t=s.strip()
 if not t or not any(c in t for c in '+-*/^'):return s
 i=t.find('(')
 if i>0 and t.count('(')==1 and t.endswith(')')and t[:i].lstrip('-').isalnum()and t[i+1:-1].isalnum():return s
 return _ceval('simplify(%s)'%s,a)or s
_f={'sin':('cos(%s)',"d/du sin(u)=cos(u)"),'cos':('-sin(%s)',"d/du cos(u)=-sin(u)"),'tan':('sec(%s)^2',"d/du tan(u)=sec(u)^2"),'csc':('-csc(%s)*cot(%s)',"d/du csc(u)=-csc*cot"),'sec':('sec(%s)*tan(%s)',"d/du sec(u)=sec*tan"),'cot':('-csc(%s)^2',"d/du cot(u)=-csc^2"),'exp':('e^(%s)',"d/du e^u=e^u"),'ln':('1/(%s)',"d/du ln(u)=1/u"),'sqrt':('1/(2*sqrt(%s))',"d/du sqrt(u)=1/(2*sqrt(u))"),'asin':('1/sqrt(1-(%s)^2)',"d/du arcsin(u)"),'arcsin':('1/sqrt(1-(%s)^2)',"d/du arcsin(u)"),'acos':('-1/sqrt(1-(%s)^2)',"d/du arccos(u)"),'arccos':('-1/sqrt(1-(%s)^2)',"d/du arccos(u)"),'atan':('1/(1+(%s)^2)',"d/du arctan(u)"),'arctan':('1/(1+(%s)^2)',"d/du arctan(u)")}
def _dnode(nd,v):
 o=_a(nd)
 if not _b(nd,v):return '0',[_st('Constant rule','Derivative of constant is 0','diff(%s, %s)'%(o,v),'0')]
 t=nd[0]
 if t=='sym':return '1',[_st('Identity rule','d/d%s(%s) = 1'%(v,v),'diff(%s, %s)'%(v,v),'1')]
 if t=='neg':p,q=_dnode(nd[1],v);r=p[1:]if p.startswith('-')else('-('+p+')' if('+' in p or '-' in p[1:])else '-'+p);return r,[_st('Constant multiple rule','Factor out -1','diff(%s, %s)'%(o,v),r,q)]
 if t in '+-':y,I=_dnode(nd[1],v);k,J=_dnode(nd[2],v);B=(k if t=='+' else(k[1:]if k.startswith('-')else '-'+k))if y=='0' else(y if k=='0' else '%s %s %s'%(y,t,('('+k+')')if(t=='-' and('+' in k or '-' in k[1:]))else k));return B,[_st('Sum rule' if t=='+' else 'Difference rule','Differentiate term by term','diff(%s, %s)'%(o,v),B,I+J)]
 if t=='*':
  u,w=nd[1],nd[2]
  if not _b(u,v):m,s=_dnode(w,v);f=_a(u,2);r=_c('0' if m=='0' else(f if m=='1' else '%s*(%s)'%(f,m)));return r,[_st('Constant multiple rule','Pull constant %s outside'%f,'diff(%s, %s)'%(o,v),r,s)]
  if not _b(w,v):c,g=_dnode(u,v);l=_a(w,2);r=_c('0' if c=='0' else(l if c=='1' else '(%s)*%s'%(c,l)));return r,[_st('Constant multiple rule','Pull constant %s outside'%l,'diff(%s, %s)'%(o,v),r,g)]
  c,g=_dnode(u,v);m,s=_dnode(w,v);a='(%s)*(%s) + (%s)*(%s)'%(c,_a(w,2),_a(u,2),m);r=_c(a);h=[_st('Product rule',"(u*v)' = u'*v + u*v'",'diff(%s, %s)'%(o,v),a,g+s)]
  if r!=a:h.append(_st('Simplify','Combine terms',a,r))
  return r,h
 if t=='/':
  u,w=nd[1],nd[2]
  if not _b(w,v):c,g=_dnode(u,v);l=_a(w,3);r=_c('(%s)/(%s)'%(c,l));return r,[_st('Constant multiple rule','Pull 1/%s outside'%l,'diff(%s, %s)'%(o,v),r,g)]
  c,g=_dnode(u,v);m,s=_dnode(w,v);f,l=_a(u,2),_a(w,2);a='((%s)*(%s) - (%s)*(%s))/(%s)^2'%(c,l,f,m,l);r=_c(a);h=[_st('Quotient rule',"(u/v)' = (u'*v - u*v')/v^2",'diff(%s, %s)'%(o,v),a,g+s)]
  if r!=a:h.append(_st('Simplify','Simplify quotient',a,r))
  return r,h
 if t=='^':
  b,e=nd[1],nd[2];C,D=_b(b,v),_b(e,v);i,x=_a(b,3),_a(e,3)
  if C and not D:
   E=_eval_num_str(x);n=_fnum(E-1.0)if E is not None else '(%s-1)'%x;F='1' if n=='0' else(i if n=='1' else '%s^%s'%(i,n));d=x if F=='1' else '%s*%s'%(x,F)
   if b==('sym',v):r=_c(d);return r,[_st('Power rule','d/d%s(%s^n) = n*%s^(n-1)'%(v,v,v),'diff(%s, %s)'%(o,v),r)]
   K,L=_dnode(b,v);a='(%s)*(%s)'%(d,K);r=_c(a);h=[_st('Chain rule','Power rule with u = '+i,'diff(%s, %s)'%(o,v),a,L)]
   if r!=a:h.append(_st('Simplify','Simplify product',a,r))
   return r,h
  if not C and D:G,M=_dnode(e,v);H='' if i=='e' else '*ln(%s)'%i;r=_c('%s%s'%(o,H)if G=='1' else '%s%s*(%s)'%(o,H,G));return r,[_st('Exponential rule' if e==('sym',v)else 'Chain rule','d/d%s(%s^u)'%(v,i),'diff(%s, %s)'%(o,v),r,[]if e==('sym',v)else M)]
  c,g=_dnode(b,v);N,O=_dnode(e,v);r=_c('(%s)*((%s)*ln(%s) + (%s)*(%s)/(%s))'%(o,N,i,x,c,i));return r,[_st('Logarithmic differentiation','Rewrite u^v = e^(v*ln(u))','diff(%s, %s)'%(o,v),r,g+O)]
 if t=='call':
  z,j=nd[1].lower(),nd[2];u=j[0];f=_a(u)
  if z=='log':i=_a(j[1])if len(j)>1 else '10';d,q='1/((%s)*ln(%s))'%(f,i),'d/du log_%s(u)'%i
  elif z in _f:A,q=_f[z];d=A%(f,f)if A.count('%s')==2 else A%f
  else:return(_ceval('diff(%s, %s)'%(o,v))or o),[]
  if u==('sym',v):r=_c(d);return r,[_st('Known derivative',q,'diff(%s, %s)'%(o,v),r)]
  c,g=_dnode(u,v);a='(%s)*(%s)'%(d,c);r=_c(a);h=[_st('Chain rule','%s with u = %s'%(q,f),'diff(%s, %s)'%(o,v),a,g)]
  if r!=a:h.append(_st('Simplify','Multiply outer and inner derivatives',a,r))
  return r,h
 return '0',[]
def deriv_steps(ex,v='x',order=1,am='rad'):
 b,d=ex,[];a='diff(%s, %s)'%(ex,v)if order==1 else 'diff(%s, %s, %d)'%(ex,v,order)
 for k in range(1,order+1):
  c=_pcast(b)
  if c is None:return _no('Derivative',a)
  r,f=_dnode(c,v)
  if order>1:d.append(_st('Derivative #%d'%k,'Differentiate wrt '+v,'diff(%s, %s)'%(b,v),r,f))
  else:d.extend(f)
  b=r
 e=_ceval(a,am);return _ok('Derivative',a,e if(e and 'diff(' not in e)else b,d,['Differentiation Rules'])
def _d(U,v='x',V='rad'):
 s=_norm(U).strip();g=s.replace(' ','');d='integrate(%s, %s)'%(s,v);E=(('x*sin(x)','x','sin(x)*dx','dx','-cos(x)','-cos(x)','-x*cos(x) + sin(x)'),('x*cos(x)','x','cos(x)*dx','dx','sin(x)','sin(x)','x*sin(x) + cos(x)'),('x*e^x','x','e^x*dx','dx','e^x','e^x','(x - 1)*e^x'),('x*exp(x)','x','e^x*dx','dx','e^x','e^x','(x - 1)*e^x'),('ln(x)','ln(x)','dx','(1/x)*dx','x','1','x*ln(x) - x'),('x*ln(x)','ln(x)','x*dx','(1/x)*dx','x^2/2','x/2','(x^2/2)*ln(x) - x^2/4'),('arctan(x)','arctan(x)','dx','1/(1+x^2)*dx','x','x/(1+x^2)','x*arctan(x) - ln(1+x^2)/2'),('atan(x)','arctan(x)','dx','1/(1+x^2)*dx','x','x/(1+x^2)','x*arctan(x) - ln(1+x^2)/2'),('arcsin(x)','arcsin(x)','dx','1/sqrt(1-x^2)*dx','x','x/sqrt(1-x^2)','x*arcsin(x) + sqrt(1-x^2)'),('x^2*e^x','x^2','e^x*dx','2*x*dx','e^x','2*x*e^x','(x^2 - 2*x + 2)*e^x'),('x^2*sin(x)','x^2','sin(x)*dx','2*x*dx','-cos(x)','-2*x*cos(x)','(2 - x^2)*cos(x) + 2*x*sin(x)'),('x^2*cos(x)','x^2','cos(x)*dx','2*x*dx','sin(x)','2*x*sin(x)','(x^2 - 2)*sin(x) + 2*x*cos(x)'),('e^x*sin(x)','sin(x)','e^x*dx','cos(x)*dx','e^x','e^x*cos(x)','e^x*(sin(x) - cos(x))/2'),('e^x*cos(x)','cos(x)','e^x*dx','-sin(x)*dx','e^x','-e^x*sin(x)','e^x*(sin(x) + cos(x))/2'),('sec(x)^3','sec(x)','sec(x)^2*dx','sec(x)*tan(x)*dx','tan(x)','sec(x)*tan(x)^2','(sec(x)*tan(x) + ln(abs(sec(x)+tan(x))))/2'),);F=g if v=='x' else _subv(g,v,'x').replace('(','').replace(')','')
 for W,u,dv,du,vv,vdu,ant in E:
  if F==W:
   if v!='x':u,dv,du,vv,vdu,ant=[_subv(z,'x',v)for z in(u,dv,du,vv,vdu,ant)]
   return ant,[_st('Integration by parts (LIATE)','u = %s, dv = %s => du = %s, v = %s'%(u,dv,du,vv),d,'u=%s, dv=%s, du=%s, v=%s'%(u,dv,du,vv)),_st('Apply u*v - int(v*du)','Substitute into IBP formula',None,'(%s)*(%s) - integrate(%s, %s)'%(u,vv,vdu,v)),_st('Evaluate remaining integral','Finish antiderivative',None,ant+' + C')]
 f={'sin(%s)^2'%v:('Half-angle identity','sin^2 = (1-cos(2%s))/2'%v,'%s/2 - sin(2*%s)/4'%(v,v)),'cos(%s)^2'%v:('Half-angle identity','cos^2 = (1+cos(2%s))/2'%v,'%s/2 + sin(2*%s)/4'%(v,v)),'tan(%s)^2'%v:('Pythagorean identity','tan^2 = sec^2 - 1','tan(%s) - %s'%(v,v))}
 if g in f:G,X,ant=f[g];return ant,[_st(G,X,d,ant+' + C')]
 if g.startswith('sqrt(')and g.endswith(')')and '%s^2'%v in g:
  o=g[5:-1];n=_ppoly(o)
  if n is not None and n.tdeg()==2 and n.vars()==[v]:
   Y,Z,p=n.terms.get(((v,2),),(0,1)),n.terms.get(((v,1),),(0,1)),n.terms.get((),(0,1))
   if Z[0]==0 and Y==(-1,1)and p[0]>0:r=_fnum(math.sqrt(p[0]/p[1]));ant='(%s/2)*sqrt(%s) + (%s/2)*arcsin(%s/%s)'%(v,o,_qstr(p),v,r);return ant,[_st('Trigonometric substitution','Let %s = %s*sin(t)'%(v,r),d,'integrate(%s*cos(t)^2, t)'%_qstr(p)),_st('Back-substitute','Use right triangle for t',None,ant+' + C')]
 w=_split(s,'/')
 if len(w)==2:
  x,j=_ppoly(w[0]),_ppoly(w[1])
  if x is not None and j is not None and j.vars()==[v]and j.tdeg()==2 and x.tdeg()<2:
   a,b,c=j.terms.get(((v,2),),(0,1)),j.terms.get(((v,1),),(0,1)),j.terms.get((),(0,1));i,y,H=a[0]/a[1],b[0]/b[1],c[0]/c[1];D=y*y-4*i*H
   if D>1e-9:
    N=math.sqrt(D);k,l=(-y-N)/(2*i),(-y+N)/(2*i);O,Q=_eval_num_str(w[0],{v:k}),_eval_num_str(w[0],{v:l})
    if O is not None and Q is not None:Ac,Bc=O/(i*(k-l)),Q/(i*(l-k));I,J=_fnum(Ac),_fnum(Bc);K=v if abs(k)<1e-9 else('%s - %s'%(v,_fnum(k))if k>0 else '%s + %s'%(v,_fnum(-k)));L=v if abs(l)<1e-9 else('%s - %s'%(v,_fnum(l))if l>0 else '%s + %s'%(v,_fnum(-l)));R='(%s)/(%s) + (%s)/(%s)'%(I,K,J,L);ant=('%s*ln(abs(%s)) + %s*ln(abs(%s))'%(I,K,J,L)).replace('+ -','- ');return ant,[_st('Factor denominator','Split into linear factors',j.to_str(),'(%s)*(%s)'%(K,L)),_st('Partial fraction decomposition','A=%s, B=%s via cover-up'%(I,J),s,R),_st('Integrate each term','int(1/(x-r)) = ln|x-r|','integrate(%s, %s)'%(R,v),ant+' + C')]
   elif abs(y)<1e-9 and i>0 and H>0 and x.is_const():S=math.sqrt(H/i);ant='%s*arctan(%s/%s)'%(_fnum((x.cval()[0]/x.cval()[1])/(i*S)),v,_fnum(S));return ant,[_st('Arctangent formula','int(1/(a^2+x^2))=(1/a)*arctan(x/a)',d,ant+' + C')]
 P=_ppoly(s)
 if P is not None and(not P.vars()or P.vars()==[v]):
  rts,h=[],[]
  for m in P.ckeys():q=P.terms[m];pw=m[0][1]if m else 0;nq=_qd(q,(pw+1,1));tm=_MPoly({((v,pw+1),):nq}).to_str();h.append(_st('Constant rule' if pw==0 else 'Power rule','int(%s^%d)'%(v,pw),'integrate(%s, %s)'%(_MPoly({m:q}).to_str(),v),tm));rts.append((nq,pw+1))
  ant=_MPoly({((v,pw),):nq for nq,pw in rts}).to_str();st=(h if len(rts)==1 else[_st('Sum and power rules','Integrate term by term',d,ant,h)])+[_st('Add + C','Constant of integration',None,ant+' + C')];return ant,st
 A={'1/'+v:('ln(abs(%s))'%v,'Integral of 1/x'),'sin('+v+')':('-cos(%s)'%v,'Known integral'),'cos('+v+')':('sin(%s)'%v,'Known integral'),'sec('+v+')^2':('tan(%s)'%v,'Known integral'),'e^'+v:('e^'+v,'Known integral'),'exp('+v+')':('e^'+v,'Known integral'),'1/(1+%s^2)'%v:('arctan(%s)'%v,'Arctangent formula'),'1/sqrt(1-%s^2)'%v:('arcsin(%s)'%v,'Arcsine formula')}
 if g in A:ant,G=A[g];return ant,[_st(G,'Apply standard antiderivative',d,ant+' + C')]
 e=_ceval(d,V)
 if e:
  e=e.strip()
  if e.endswith('+ C'):e=e[:-3].strip()
  elif e.endswith('+C'):e=e[:-2].strip()
  if 'integrate(' in e or 'int(' in e:e=None
 B=_pcast(s)
 if B is not None and e is not None:
  cands=[]
  def gather(nd):
   t=nd[0]
   if t=='call' and nd[2]:
    if _b(nd[2][0],v)and nd[2][0]!=('sym',v):cands.append(nd[2][0])
    for a in nd[2]:gather(a)
   elif t in('^','/'):
    for b in(nd[1],nd[2]):
     if t=='^' or b is nd[2]:
      if _b(b,v)and b!=('sym',v):cands.append(b)
     gather(b)
   elif t in '+-*':gather(nd[1]);gather(nd[2])
   elif t=='neg':gather(nd[1])
  gather(B)
  if 'ln(%s)'%v in g and '/'+v in g:cands.insert(0,('call','ln',[('sym',v)]))
  M=e.replace(' ','')
  for T in cands:
   C=_a(T);du,_=_dnode(T,v)
   if du!='0' and C.replace(' ','')in M:return e,[_st('u-Substitution','Let u = %s, du = (%s)*d%s'%(C,du,v),d,'u = %s, du = (%s)*d%s'%(C,du,v)),_st('Integrate in u & back-substitute','Replace u with '+C,None,e+' + C')]
 if e is not None:return e,[_st('Evaluate antiderivative','Standard integration rules',d,e+' + C')]
 return None,[]
def integral_steps(ex,v='x',lo=None,hi=None,am='rad'):
 if lo is None or hi is None:a='integrate(%s, %s)'%(ex,v);b,h=_d(ex,v,am);return _ok('Indefinite Integral',a,b+' + C',h,['Antiderivative'])if b is not None else _no('Integral',a)
 a='integrate(%s, %s, %s, %s)'%(ex,v,lo,hi);b,h=_d(ex,v,am)
 if b is None:return _no('Definite Integral',a)
 f,g=str(lo).strip(),str(hi).strip();c=[_st('Find antiderivative F(%s)'%v,'Indefinite integral first','integrate(%s, %s)'%(ex,v),'F(%s) = %s'%(v,b),h)]
 if f.lower()in('-oo','oo','-inf','inf')or g.lower()in('oo','-oo','inf','-inf'):d=_ceval(a,am);c.append(_st('Improper integral as limit','Replace infinite bound with t -> oo',a,d or 'limit'));return _ok('Improper Integral',a,d,c,['Improper FTC'])if d else _no('Improper Integral',a)
 c.append(_st('Fundamental Theorem of Calculus','Evaluate F(%s) - F(%s)'%(g,f),a,'(%s) - (%s)'%(_subv(b,v,g),_subv(b,v,f))));d=_ceval(a,am)
 if d and 'integrate(' not in d and 'int(' not in d:e=d
 else:i,j=_eval_num_str(b,{v:_eval_num_str(g,am=am)},am),_eval_num_str(b,{v:_eval_num_str(f,am=am)},am);e=_fnum(i-j)if(i is not None and j is not None)else '(%s)-(%s)'%(_subv(b,v,g),_subv(b,v,f))
 c.append(_st('Simplify','Exact definite integral',None,e));return _ok('Definite Integral',a,e,c,['Fundamental Theorem of Calculus'])
def limit_steps(ex,v='x',tgt='0',direc=None,am='rad'):import festlim;return festlim.limit_steps(ex,v,tgt,direc,am)
def _fb_sum(ts,v,lo,hi):import festlim;return festlim._fb_sum(ts,v,lo,hi)
def _fb_taylor(ex,v='x',ctr='0',ord_s='4',am='rad'):import festlim;return festlim._fb_taylor(ex,v,ctr,ord_s,am)

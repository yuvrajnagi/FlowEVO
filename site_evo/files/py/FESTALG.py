import math;import festep as _fs;from festep import(_PI,_MPoly,_ceval,_eval_num_str,_find_vars,_fnum,_gcd,_isqrt,_lcm,_norm,_ok,_pcall,_ppoly,_qa,_qd,_qm,_qn,_qneg,_qs,_qstr,_split,_srad,_st,_unpar,)
def _a(cs,v):d=len(cs)-1;return _MPoly({(((v,d-i),)if d-i>0 else()):q for i,q in enumerate(cs)if q[0]!=0})
def factor_steps(expr_str):return _fs.factor_steps(expr_str)
def poly_div_steps(ns,ds,var=None,mi=0):return _fs.poly_div_steps(ns,ds,var,mi)
def _b(i,v,a,b,c,n=0):
 e=['Quadratic Formula','Factoring','Completing the Square'];n%=3;x=_a([a,b,c],v);s=x.to_str()+' = 0';d=[_st('Standard form','Write as a*%s^2 + b*%s + c = 0'%(v,v),i,s)];u=_lcm(_lcm(a[1],b[1]),c[1]);A,B,C=a[0]*(u//a[1]),b[0]*(u//b[1]),c[0]*(u//c[1])
 if A<0:A,B,C=-A,-B,-C
 D=B*B-4*A*C
 if D==0:f='%s = %s'%(v,_qstr(_qn(-B,2*A)))
 elif D>0:
  w=_isqrt(D)
  if w>=0:f='%s = %s, %s = %s'%(v,_qstr(_qn(-B+w,2*A)),v,_qstr(_qn(-B-w,2*A)))
  else:
   o,r=_srad(D);g=_gcd(_gcd(abs(B),o),2*A);j,m,k=-B//g,o//g,(2*A)//g;h=('sqrt(%d)'%r)if m==1 else('%d*sqrt(%d)'%(m,r))
   if k==1:f=('%s = %d + %s, %s = %d - %s'%(v,j,h,v,j,h))if j else('%s = %s, %s = -%s'%(v,h,v,h))
   else:f=('%s = (%d + %s)/%d, %s = (%d - %s)/%d'%(v,j,h,k,v,j,h,k))if j else('%s = %s/%d, %s = -%s/%d'%(v,h,k,v,h,k))
 else:
  o,r=_srad(-D);g=_gcd(_gcd(abs(B),o),2*A);j,m,k=-B//g,o//g,(2*A)//g;l=('i' if m==1 else '%d*i'%m)if r==1 else(('sqrt(%d)*i'%r)if m==1 else '%d*sqrt(%d)*i'%(m,r))
  if k==1:f=('%s = %d + %s, %s = %d - %s'%(v,j,l,v,j,l))if j else('%s = %s, %s = -%s'%(v,l,v,l))
  else:f=('%s = (%d + %s)/%d, %s = (%d - %s)/%d'%(v,j,l,k,v,j,l,k))if j else('%s = %s/%d, %s = -%s/%d'%(v,l,k,v,l,k))
 if n==1:
  t=factor_steps(x.to_str())
  if t['has_steps']and 'Does not factor' not in t['steps'][-1]['rule']:d.extend(t['steps'][:-1]);d.append(_st('Zero product property','Set each factor equal to 0',t['answer_str']+' = 0',f));return _ok('Quadratic Equation',i,f,d,e,n)
  d.append(_st('Factoring check','Irreducible over Q; using Quadratic Formula',s,'D = %d'%D))
 if n==2:
  y,z=_qn(B,A),_qn(C,A)
  if A!=1:d.append(_st('Divide by leading coeff','Divide by %d'%A,s,'%s^2 + (%s)*%s + (%s) = 0'%(v,_qstr(y),v,_qstr(z))))
  p=_qd(y,(2,1));q=_qa(_qneg(z),_qm(p,p));d.append(_st('Complete the square','Move constant and add (b/2)^2 = %s'%_qstr(_qm(p,p)),None,'(%s + %s)^2 = %s'%(v,_qstr(p),_qstr(q))));d.append(_st('Take square root and solve','Isolate '+v,None,f));return _ok('Quadratic Equation',i,f,d,e,n)
 d.append(_st('Identify coefficients','a=%d, b=%d, c=%d'%(A,B,C),s,'D = b^2 - 4ac = %d'%D));d.append(_st('Quadratic formula','%s = (-b +- sqrt(D)) / (2a)'%v,None,'(%d +- sqrt(%d))/(%d)'%(-B,D,2*A)));d.append(_st('Simplify solutions','Reduce radical and fraction',None,f));return _ok('Quadratic Equation',i,f,d,e,0)
def _sys2_steps(e1,e2,mi=0):
 q,r=_split(e1,'='),_split(e2,'=')
 if len(q)!=2 or len(r)!=2:return None
 u,v,w,x=_ppoly(q[0]),_ppoly(q[1]),_ppoly(r[0]),_ppoly(r[1])
 if None in(u,v,w,x):return None
 n,o=u.sub(v),w.sub(x);y=sorted(set(n.vars())|set(o.vars()))
 if len(y)!=2 or n.tdeg()>1 or o.tdeg()>1:return None
 c,d=y;h,i,j=n.terms.get(((c,1),),(0,1)),n.terms.get(((d,1),),(0,1)),_qneg(n.terms.get((),(0,1)));p,l,m=o.terms.get(((c,1),),(0,1)),o.terms.get(((d,1),),(0,1)),_qneg(o.terms.get((),(0,1)));f,b='%s, %s'%(e1,e2),['Elimination','Substitution'];mi%=2;k=_qs(_qm(h,l),_qm(p,i));a=[_st('Standard form','Align both equations in %s, %s'%(c,d),f,'%s*%s + %s*%s = %s, %s*%s + %s*%s = %s'%(_qstr(h),c,_qstr(i),d,_qstr(j),_qstr(p),c,_qstr(l),d,_qstr(m)))]
 if k[0]==0:g=_qs(_qm(h,m),_qm(p,j))[0]==0 and _qs(_qm(i,m),_qm(l,j))[0]==0;e='infinitely many solutions' if g else 'no solution';a.append(_st('Dependent' if g else 'Inconsistent','Same line' if g else 'Parallel lines',None,e));return _ok('2x2 Linear System',f,e,a,b,mi)
 s,t=_qd(_qs(_qm(j,l),_qm(m,i)),k),_qd(_qs(_qm(h,m),_qm(p,j)),k);e='%s = %s, %s = %s'%(c,_qstr(s),d,_qstr(t))
 if mi==0 and i[0]!=0 and l[0]!=0:z,A=l,_qneg(i);B,C=_qa(_qm(z,h),_qm(A,p)),_qa(_qm(z,j),_qm(A,m));a.append(_st('Eliminate '+d,'Scale equations and add to cancel '+d,None,'%s*%s = %s'%(_qstr(B),c,_qstr(C))));a.append(_st('Solve for '+c,'Divide by '+_qstr(B),None,'%s = %s'%(c,_qstr(s))));a.append(_st('Back-substitute','Substitute into eq 1 to find '+d,e1,'%s = %s'%(d,_qstr(t))))
 else:
  if h[0]!=0:a.append(_st('Isolate '+c,'Solve eq 1 for '+c,e1,'%s = (%s - (%s)*%s)/(%s)'%(c,_qstr(j),_qstr(i),d,_qstr(h))));a.append(_st('Substitute into eq 2','Solve for '+d,e2,'%s = %s'%(d,_qstr(t))));a.append(_st('Back-substitute','Find '+c,None,'%s = %s'%(c,_qstr(s))))
  else:a.append(_st('Solve directly','Use eq 1 then eq 2',e1,e))
 a.append(_st('Solution','Ordered solution',None,e));return _ok('2x2 Linear System',f,e,a,b,mi)
def _eq_steps(eq_s,var=None,mi=0,am='rad'):
 s=_norm(eq_s);Z=_split(s,'=')
 if len(Z)!=2:return None
 L,R=Z[0].strip(),Z[1].strip();vs=_find_vars(s);v=var or(vs[0]if vs else 'x');_,Rp=_ppoly(L),_ppoly(R)
 if _ is not None and Rp is not None and len(set(_.vars())|set(Rp.vars()))<=1:
  P=_.sub(Rp);J=P.tdeg()
  if J<=0:c='all real numbers' if P.is_zero()else 'no solution';return _ok('Linear Equation',s,c,[_st('Identity' if P.is_zero()else 'Contradiction',c,s,c)],['Linear Isolation'])
  if J==1:a,b=P.terms.get(((v,1),),(0,1)),P.terms.get((),(0,1));m=_qneg(b);Q=_qd(m,a);return _ok('Linear Equation',s,'%s = %s'%(v,_qstr(Q)),[_st('Isolate variable term','Collect %s terms on left, constants on right'%v,s,'%s*%s = %s'%(_qstr(a),v,_qstr(m))),_st('Divide both sides','Divide by '+_qstr(a),None,'%s = %s'%(v,_qstr(Q)))],['Linear Isolation'])
  if J==2:return _b(s,v,P.terms.get(((v,2),),(0,1)),P.terms.get(((v,1),),(0,1)),P.terms.get((),(0,1)),mi)
  S=factor_steps(P.to_str())
  if S['has_steps']and 'Does not factor' not in S['steps'][-1]['rule']:c=_ceval('solve(%s, %s)'%(s,v),am)or(S['answer_str']+' = 0');n=[_st('Move terms to one side','Set equal to 0',s,P.to_str()+' = 0')]+S['steps'][:-1]+[_st('Zero product property','Set each factor to 0',S['answer_str']+' = 0',c)];return _ok('Polynomial Equation',s,c,n,['Factoring'])
 if 'abs(' in s or '|' in s:
  B=s
  if '|' in B:
   W,p2=B.find('|'),B.find('|',B.find('|')+1)
   if W>=0 and p2>W:B=B[:W]+'abs('+B[W+1:p2]+')'+B[p2+1:]
  T=_split(B,'=')
  if len(T)==2 and T[0].strip().startswith('abs(')and T[0].strip().endswith(')'):
   u=T[0].strip()[4:-1];D=_eval_num_str(T[1],am=am)
   if D is not None:
    O=_fnum(D)
    if D<-1e-11:return _ok('Absolute Value Equation',s,'no solution',[_st('Sign check','Absolute value cannot be negative',s,'no solution')],['Case Split'])
    if abs(D)<1e-11:
     E=_eq_steps(u+' = 0',v,0,am)
     if E:return _ok('Absolute Value Equation',s,E['answer_str'],[_st('Zero absolute value','|u|=0 => u=0',s,u+' = 0')]+E['steps'],['Case Split'])
    E,X=_eq_steps('%s = %s'%(u,O),v,0,am),_eq_steps('%s = -(%s)'%(u,O),v,0,am)
    if E and X:c=E['answer_str']+', '+X['answer_str'];return _ok('Absolute Value Equation',s,c,[_st('Split into two cases','|u| = c => u = c or u = -c',s,'%s = %s or %s = -%s'%(u,O,u,O)),_st('Case 1','Solve %s = %s'%(u,O),None,E['answer_str'],E['steps']),_st('Case 2','Solve %s = -%s'%(u,O),None,X['answer_str'],X['steps'])],['Case Split'])
 if 'sqrt(' in L or 'sqrt(' in R:
  F,os=(L,R)if 'sqrt(' in L else(R,L);C=F.find('sqrt(');d,j=1,C+5
  while j<len(F)and d>0:d+=(F[j]=='(')-(F[j]==')');j+=1
  K,U,o=F[C:j],F[C+5:j-1],(F[:C]+F[j:]).strip();M=os if o in('','+')else(('(%s)-(%s)'%(os,o[1:]))if o.startswith('+')else(('(%s)+(%s)'%(os,o[1:]))if o.startswith('-')else None))
  if M is not None:
   sq='%s = (%s)^2'%(U,M);e=_eq_steps(sq,v,mi,am)
   if e:
    n=[_st('Isolate radical','Keep sqrt alone on one side',s,'%s = %s'%(K,M)),_st('Square both sides','Remove square root',None,sq)]+e['steps'];l,f=[],[]
    for p in e['answer_str'].split(','):
     t=p.split('=',1)[1].strip()if '=' in p else p.strip();fv=_eval_num_str(t,am=am)
     if fv is None:continue
     lv,m=_eval_num_str(L,{v:fv},am),_eval_num_str(R,{v:fv},am)
     if lv is not None and m is not None and abs(lv-m)<1e-4*(1+abs(lv)):l.append('%s = %s'%(v,t))
     else:f.append(t)
    c=', '.join(l)if(l or f)else e['answer_str'];c=c or 'no solution';n.append(_st('Check extraneous roots',('Rejected: '+', '.join(f))if f else 'All roots satisfy original equation',None,c));return _ok('Radical Equation',s,c,n,['Isolate & Square'])
 if 'ln(' in L or 'log(' in L:
  fn,G=_pcall(L);D=_eval_num_str(R,am=am)
  if fn in('ln','log')and G and D is not None:
   u=G[0]
   if fn=='ln':x,h='e',('e' if R=='1' else 'e^(%s)'%R)
   elif len(G)==2:x=G[1];H=_eval_num_str(x);h=_fnum(H**D)if(H is not None and H>0)else '(%s)^(%s)'%(x,R)
   else:x,h='10',_fnum(10.0**D)
   n=[_st('Exponential form','log_b(u) = c <=> u = b^c (base %s)'%x,s,'%s = %s'%(u,h))];e=_eq_steps('%s = %s'%(u,h),v,0,am)
   if e:n.extend(e['steps']);c=e['answer_str']
   else:
    c=_ceval('solve(%s = %s, %s)'%(u,h,v),am)or '%s = %s'%(u,h)
    if c!='%s = %s'%(u,h):n.append(_st('Solve for '+v,'Isolate '+v,'%s = %s'%(u,h),c))
   n.append(_st('Domain check','Verify log argument %s > 0'%u,None,c));return _ok('Logarithmic Equation',s,c,n,['Exponential Form'])
 if '^' in L and v in L and v not in R:
  i=L.find('^');x,z=_unpar(L[:i]),_unpar(L[i+1:]);H,m=_eval_num_str(x),_eval_num_str(R)
  if H is not None and m is not None and H>0 and H!=1:
   if m<=0:return _ok('Exponential Equation',s,'no real solution',[_st('Range check','Positive base power is always > 0',s,'no real solution')],['Logarithms'])
   V=math.log(m)/math.log(H);N=None
   for q in range(1,13):
    p=round(V*q)
    if abs(V-p/q)<1e-8:N=_qstr(_qn(int(p),q));break
   if N is not None:
    n=[_st('Same base','Write %s = %s^(%s)'%(R,x,N),s,'%s^(%s) = %s^(%s)'%(x,z,x,N)),_st('Equate exponents','Same base => equal exponents',None,'%s = %s'%(z,N))];e=_eq_steps('%s = %s'%(z,N),v,0,am);c=e['answer_str']if e else '%s = %s'%(z,N)
    if e and z!=v:n.extend(e['steps'])
   else:
    rl='ln(%s)'%R if x=='e' else 'ln(%s)/ln(%s)'%(R,x);n=[_st('Take log of both sides','Use ln(a^u) = u*ln(a)',s,'(%s)*ln(%s) = ln(%s)'%(z,x,R)),_st('Isolate exponent','Divide by ln(%s)'%x,None,'%s = %s'%(z,rl))];c=('%s = %s'%(v,rl))if z==v else(_ceval('solve(%s, %s)'%(s,v),am)or '%s = %s'%(z,rl))
    if z!=v:n.append(_st('Solve for '+v,'Isolate '+v,None,c))
   return _ok('Exponential Equation',s,c,n,['Logarithms'])
 if '/' in s and not any(fn in s for fn in('sin(','cos(','tan(','ln(','log(','sqrt(')):
  w,y=_split(L,'/'),_split(R,'/');excl=[]
  for sp in(w,y):
   if len(sp)==2:
    Y=_ppoly(sp[1])
    if Y is not None and Y.tdeg()==1:
     r=_qd(_qneg(Y.terms.get((),(0,1))),Y.terms.get(((v,1),),(0,1)))
     if r not in excl:excl.append(r)
  cl=('(%s) = (%s)*(%s)'%(w[0],y[0],w[1]))if(len(w)==2 and len(y)==1)else(('(%s)*(%s) = (%s)*(%s)'%(w[0],y[1],y[0],w[1]))if(len(w)==2 and len(y)==2)else None)
  if cl and excl:
   e=_eq_steps(cl,v,mi,am)
   if e:
    z=', '.join('%s != %s'%(v,_qstr(r))for r in excl);n=[_st('Excluded values','Denominators != 0',s,z),_st('Multiply by LCD','Clear denominators',s,cl)]+e['steps'];l,f=[],[]
    for p in e['answer_str'].split(','):
     t=p.split('=',1)[1].strip()if '=' in p else p.strip();fv=_eval_num_str(t)
     if fv is not None and any(abs(fv-r[0]/r[1])<1e-7 for r in excl):f.append(t)
     else:l.append('%s = %s'%(v,t))
    c=', '.join(l)if l else 'no solution';n.append(_st('Check excluded values',('Rejected: '+', '.join(f))if f else 'No extraneous roots',None,c));return _ok('Rational Equation',s,c,n,['Clear LCD'])
 for fn in('sin','cos','tan'):
  if fn+'(' in s:
   fc,G=_pcall(L);m=_eval_num_str(R)
   if fc==fn and G and len(G)==1 and m is not None:
    u=G[0]
    if fn in('sin','cos')and abs(m)>1.0+1e-9:return _ok('Trigonometric Equation',s,'no real solution',[_st('Range check','%s is in [-1, 1]'%fn,s,'no real solution')],['Unit Circle'])
    if fn=='sin':I=math.asin(max(-1.0,min(1.0,m)));A,qn=[I%(2*_PI),(_PI-I)%(2*_PI)],'Q I & II' if m>=0 else 'Q III & IV'
    elif fn=='cos':I=math.acos(max(-1.0,min(1.0,m)));A,qn=[I%(2*_PI),(2*_PI-I)%(2*_PI)],'Q I & IV' if m>=0 else 'Q II & III'
    else:I=math.atan(m);A,qn=[I%_PI,(I%_PI)+_PI],'Q I & III' if m>=0 else 'Q II & IV'
    uq=[]
    for ag in sorted(A):
     if not uq or abs(ag-uq[-1])>1e-6:uq.append(ag)
    def angs(rad):
     if am=='deg':return _fnum(rad*180.0/_PI,5)+' deg'
     k=round(rad*12.0/_PI)
     if abs(rad-k*_PI/12.0)<1e-6:
      if k==0:return '0'
      g=_gcd(k,12);a,b=k//g,12//g;c='pi' if a==1 else '%d*pi'%a;return c if b==1 else '%s/%d'%(c,b)
     return _fnum(rad,5)
    c=', '.join('%s = %s'%(u,angs(a))for a in uq);return _ok('Trigonometric Equation',s,c,[_st('Reference angle','Use unit circle (%s)'%qn,s,c),_st('Solutions in [0, 2*pi)','Add %s*k for all solutions'%('pi' if fn=='tan' else '2*pi'),None,c)],['Unit Circle'])
   cr=_ceval('solve(%s, %s)'%(s,v),am)
   if cr:return _ok('Trigonometric Equation',s,cr,[_st('Solve trig equation','Isolate '+fn,s,cr)],['Unit Circle'])
 return None
def _ineq_steps(is_,am='rad'):
 s=_norm(is_);l,o=None,-1
 for c in('<=','>=','<','>'):
  d=0
  for i in range(len(s)-len(c)+1):
   d+=(s[i]in '([')-(s[i]in ')]')
   if d==0 and s[i:i+len(c)]==c:l,o=c,i;break
  if l:break
 if l is None:return None
 L,R=s[:o].strip(),s[o+len(l):].strip();I=_find_vars(s);v=I[0]if I else 'x';e,m=l in('<','>'),l in('>','>=');A,B=_ppoly(L),_ppoly(R)
 if A is not None and B is not None and len(set(A.vars())|set(B.vars()))<=1:
  P=A.sub(B)
  if P.tdeg()==1:a,b=P.terms.get(((v,1),),(0,1)),P.terms.get((),(0,1));rv=_qneg(b);K=_qd(rv,a);C={'<':'>','<=':'>=','>':'<','>=':'<='}[l]if a[0]<0 else l;h='%s %s %s'%(v,C,_qstr(K));return _ok('Linear Inequality',s,h,[_st('Isolate variable term','Collect terms',s,'%s*%s %s %s'%(_qstr(a),v,l,_qstr(rv))),_st('Divide by '+_qstr(a),'Flip sign (negative divisor)' if a[0]<0 else 'Divide both sides',None,h)],['Linear Isolation'])
 E='(%s)-(%s)'%(L,R)if R!='0' else L;f=[_st('Move terms to one side','Compare against 0',s,'%s %s 0'%(E,l))];F=_split(L,'/');Np,Dp=(_ppoly(F[0]),_ppoly(F[1]))if(R=='0' and len(F)==2)else(_ppoly(E),None)
 if Np is not None and Np.tdeg()>=2:
  G=factor_steps(Np.to_str())
  if G['has_steps']and 'Does not factor' not in G['steps'][-1]['rule']:f.append(_st('Factor expression','Locate zeros',Np.to_str(),G['answer_str']))
 def proots(p):
  if p is None or len(p.vars())!=1:return[]
  d=p.tdeg()
  if d==1:r=_qd(_qneg(p.terms.get((),(0,1))),p.terms.get(((v,1),),(0,1)));return[(r[0]/r[1],_qstr(r))]
  if d==2:
   a,b,c=p.terms.get(((v,2),),(0,1)),p.terms.get(((v,1),),(0,1)),p.terms.get((),(0,1));f,e,j=a[0]/a[1],b[0]/b[1],c[0]/c[1];D=e*e-4*f*j
   if D<-1e-9:return[]
   if abs(D)<1e-9:r=-e/(2*f);return[(r,_fnum(r))]
   g=math.sqrt(D);h,i=(-e-g)/(2*f),(-e+g)/(2*f);return[(h,_fnum(h)),(i,_fnum(i))]
  return[]
 n=[(rv,rs,False)for rv,rs in proots(Np)]+[(rv,rs,True)for rv,rs in proots(Dp)];n.sort(key=lambda t:t[0]);uq=[]
 for J,cs,ip in n:
  if not uq or abs(J-uq[-1][0])>1e-4:uq.append((J,cs,ip))
 f.append(_st('Critical points','Zeros and undefined points',None,', '.join('%s=%s%s'%(v,cs,'(undef)' if ip else '')for _,cs,ip in uq)or 'none'));q,g,k=[],[],len(uq)
 for j in range(k+1):
  if k==0:u,w,x,y,z=0.0,'-oo','oo',False,False
  elif j==0:u,w,x,y,z=uq[0][0]-1.0,'-oo',uq[0][1],False,(not e and not uq[0][2])
  elif j==k:u,w,x,y,z=uq[-1][0]+1.0,uq[-1][1],'oo',(not e and not uq[-1][2]),False
  else:u,w,x=0.5*(uq[j-1][0]+uq[j][0]),uq[j-1][1],uq[j][1];y,z=(not e and not uq[j-1][2]),(not e and not uq[j][2])
  H=_eval_num_str(E,{v:u},am)
  if H is None:continue
  g.append('(%s,%s)@%s:%s'%(w,x,_fnum(u,3),'+' if H>0 else '-'))
  if(H>0)==m:q.append('%s%s, %s%s'%('[' if y else '(',w,x,']' if z else ')'))
 f.append(_st('Test point table','; '.join(g),None,'keep '+('+' if m else '-')+' intervals'));h=' U '.join(q)if q else 'no solution';f.append(_st('Interval notation','Combine satisfying intervals',None,h));return _ok('Inequality',s,h,f,['Sign Chart'])

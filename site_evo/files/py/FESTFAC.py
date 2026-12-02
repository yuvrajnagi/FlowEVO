from festep import(_MPoly,_gcd,_icbrt,_isqrt,_lcm,_mgcd,_mmul,_mstr,_no,_ok,_ppoly,_qa,_qd,_qm,_qn,_qneg,_qs,_qstr,_st,)
def _n(p):
 if p.is_zero():return(1,1),(),p
 d=_mgcd(list(p.terms));a=b=None
 for q in p.terms.values():a=abs(q[0])if a is None else _gcd(a,abs(q[0]));b=q[1]if b is None else _lcm(b,q[1])
 c=_qn(a,b)
 if p.lc()[0]<0:c=_qneg(c)
 return c,d,p.dmon(c,d)
def _c(q,m):
 a=_mstr(m)
 if not a:return _qstr(q)
 if q==(1,1):return a
 if q==(-1,1):return '-'+a
 return('%d*%s'%(q[0],a))if q[1]==1 else('(%s)*%s'%(_qstr(q),a))
def _i(h,m,e):
 b=[]
 for f in e:
  for i,(g,c)in enumerate(b):
   if g.eq(f):b[i]=(g,c+1);break
  else:b.append((f,1))
 a=[];d=h[0]<0;k=(-h[0],h[1])if d else h
 if m:n=_c(k,m);a.append(('-'+n)if d else n)
 elif k!=(1,1):o=_qstr(k);a.append(('-'+o)if d else o)
 elif d:a.append('-')
 for g,c in b:
  l=g.to_str();j='(%s)'%l if(len(g.terms)>1 or l.startswith('-'))else l
  if c>1:j='%s^%d'%(j,c)
  if a and a[-1]=='-':a[-1]='-'+j
  else:a.append(j)
 return '*'.join(a)if a else '1'
def _m(a,d,e,b):
 c=_MPoly({e:d})
 for f in b:c=c.mul(f)
 return c.eq(a)
def _b(p,a):
 if len(p.terms)!=2:return None
 i,j=p.ckeys();f,b=p.terms[i],p.terms[j]
 if f[0]<0 and b[0]>0:i,j,f,b=j,i,b,f
 def rt(c,m,k):
  if k==2:
   if c[0]<0:return None
   a,b=_isqrt(c[0]),_isqrt(c[1])
   if a<0 or b<0:return None
  else:
   a,b=_icbrt(c[0]),_icbrt(c[1])
   if a is None or b is None:return None
  d=[]
  for v,e in m:
   if e%k!=0:return None
   d.append((v,e//k))
  return _MPoly({tuple(d):_qn(a,b)})
 if f[0]>0 and b[0]<0:
  A,B=rt(f,i,2),rt(_qneg(b),j,2)
  if A is not None and B is not None:g,h=A.sub(B),A.add(B);a.append(_st('Difference of squares','a^2 - b^2 = (a - b)*(a + b) with a=%s, b=%s'%(A.to_str(),B.to_str()),p.to_str(),'(%s)*(%s)'%(g.to_str(),h.to_str())));return[g,h]
 if f[0]>0:
  d=b[0]>0;A,B=rt(f,i,3),rt(b if d else _qneg(b),j,3)
  if A is not None and B is not None:
   l,n,o=A.mul(A),A.mul(B),B.mul(B)
   if d:g,h=A.add(B),l.sub(n).add(o);q,r='Sum of cubes','a^3 + b^3 = (a + b)*(a^2 - ab + b^2) (SOAP: +, -, +)'
   else:g,h=A.sub(B),l.add(n).add(o);q,r='Difference of cubes','a^3 - b^3 = (a - b)*(a^2 + ab + b^2) (SOAP: -, +, +)'
   a.append(_st(q,r,p.to_str(),'(%s)*(%s)'%(g.to_str(),h.to_str())));return[g,h]
 return None
def _d(p,d):
 if len(p.terms)!=3 or any(q[1]!=1 for q in p.terms.values()):return None
 n=list(p.terms);B=p.ckeys();t=None
 for i in range(3):
  for j in range(i+1,3):
   k=3-i-j
   if _mmul(n[k],n[k])==_mmul(n[i],n[j]):
    mA,mC,o=n[i],n[j],n[k]
    if B.index(mA)>B.index(mC):mA,mC=mC,mA
    t=(mA,o,mC);break
  if t:break
 if not t:return None
 mA,o,mC=t
 if any(e%2 for _,e in mA)or any(e%2 for _,e in mC):return None
 U=_MPoly({tuple((v,e//2)for v,e in mA):(1,1)});V=_MPoly({tuple((v,e//2)for v,e in mC):(1,1)});a,b,c=p.terms[mA][0],p.terms[o][0],p.terms[mC][0]
 if a<0:return None
 if a>0 and c>0:
  z,A=_isqrt(a),_isqrt(c)
  if z>0 and A>0 and abs(b)==2*z*A:C=1 if b>0 else-1;f=U.scale((z,1)).add(V.scale((C*A,1)));D='+' if C>0 else '-';d.append(_st('Perfect square trinomial','a^2 %s 2ab + b^2 = (a %s b)^2'%(D,D),p.to_str(),'(%s)^2'%f.to_str()));return[f,f]
 u=a*c;s=b*b-4*u;w=_isqrt(s)
 if w<0 or(b+w)%2!=0:return None
 r,g=(b+w)//2,(b-w)//2
 if r*g!=u or r+g!=b:return None
 if a==1:h,l=U.add(V.scale((r,1))),U.add(V.scale((g,1)));d.append(_st('Factor trinomial','Product %d, sum %d: %d and %d'%(c,b,r,g),p.to_str(),'(%s)*(%s)'%(h.to_str(),l.to_str())));return[h,l]
 x=_gcd(a,abs(r));y,F=a//x,r//x;E=g//y if(y and g%y==0)else _gcd(abs(g),abs(c));h=U.scale((x,1)).add(V.scale((E,1)));l=U.scale((y,1)).add(V.scale((F,1)))
 if not h.mul(l).eq(p):
  h=U.scale((x,1)).sub(V.scale((E,1)))
  if not h.mul(l).eq(p):return None
 m=('%s + %s + %s + %s'%(_MPoly({mA:(a,1)}).to_str(),_MPoly({o:(r,1)}).to_str(),_MPoly({o:(g,1)}).to_str(),_MPoly({mC:(c,1)}).to_str())).replace('+ -','- ');d.append(_st('Split the middle term (ac method)','a*c=%d: %d*%d=%d and %d+%d=%d'%(u,r,g,u,r,g,b),p.to_str(),m));d.append(_st('Factor by grouping','Pull common factor (%s)'%l.to_str(),m,'(%s)*(%s)'%(h.to_str(),l.to_str())));return[h,l]
def _f(p,c,a=True):
 if len(p.terms)!=4:return None
 ks=[m for m in p.order if m in p.terms]if a else p.ckeys()
 if len(ks)!=4:return None
 g=[_MPoly({m:p.terms[m]},[m])for m in ks]
 for(s,t),(u,v),d in(((0,1),(2,3),False),((0,2),(1,3),True),((0,3),(1,2),True)):
  k,l=g[s].add(g[t]),g[u].add(g[v]);o,q,h=_n(k);i,r,n=_n(l)
  if h.eq(n.neg()):i,n=_qneg(i),h
  elif not h.eq(n):continue
  j,e=_MPoly({q:o}).add(_MPoly({r:i})),h
  if j.is_const()or e.is_const()or not j.mul(e).eq(p):continue
  w=p.to_str(a)
  if d:x='%s + %s'%(k.to_str(True),l.to_str(True));c.append(_st('Rearrange the terms','Reorder terms so pairs share a common factor',w,x))
  b='(%s) + (%s)'%(k.to_str(True),l.to_str(True));f=('%s*(%s) + %s*(%s)'%(_c(o,q),e.to_str(),_c(i,r),e.to_str())).replace('+ -','- ');c.append(_st('Factor by grouping','Factor out common binomial (%s)'%e.to_str(),b,'(%s)*(%s)'%(j.to_str(),e.to_str()),[_st('Factor each pair','Pull GCF from each pair',b,f)]));return[j,e]
 return None
def _g(p,a):
 r=p.vars()
 if len(r)!=1 or any(q[1]!=1 for q in p.terms.values()):return None
 v=r[0];deg=p.deg(v)
 if deg<3 or deg>8:return None
 e=[0]*(deg+1)
 for m,q in p.terms.items():e[deg-(m[0][1]if m else 0)]=q[0]
 h,j=abs(e[0]),abs(e[-1])
 if j==0 or h==0 or j>2000 or h>200:return None
 def divs(n):
  a,d=[],1
  while d*d<=n:
   if n%d==0:
    a.append(d)
    if d*d!=n:a.append(n//d)
   d+=1
  return sorted(a)
 for k in divs(j):
  for f in divs(h):
   if _gcd(k,f)!=1:continue
   for s in(1,-1):
    l=(s*k,f);b=(0,1)
    for cf in e:b=_qa(_qm(b,l),(cf,1))
    if b[0]==0:
     t,c=[],(0,1)
     for cf in e[:-1]:c=_qa(_qm(c,l),(cf,1));t.append(c)
     qi=[]
     for x in t:
      u=_qd(x,(f,1))
      if u[1]!=1:qi=None;break
      qi.append(u[0])
     if qi is None:continue
     g=_MPoly({((v,1),):(f,1),():(-s*k,1)});w={(((v,deg-1-i),)if deg-1-i>0 else()):(cf,1)for i,cf in enumerate(qi)if cf!=0};o=_MPoly(w)
     if not g.mul(o).eq(p):continue
     a.append(_st('Rational Root Theorem','P(%s) = 0, so (%s) is a factor'%(_qstr(l),g.to_str()),p.to_str(),'(%s)*(%s)'%(g.to_str(),o.to_str())));return[g,o]
 return None
def factor_steps(expr_str):
 orig=_ppoly(expr_str);d='factor(%s)'%expr_str
 if orig is None or orig.is_zero()or orig.is_const():return _no('Factoring',d)
 a=[]
 if any(q[1]!=1 for q in orig.terms.values())and len(orig.terms)==2:
  k=[];m=_b(orig,k)
  if m is not None and _m(orig,(1,1),(),m):return _ok('Factoring',d,_i((1,1),(),m),k,['Special Pattern'])
 g,i,l=_n(orig);c=(g!=(1,1)or i!=())
 if c:a.append(_st('Factor out the greatest common factor','Pull out GCF = '+_c(g,i),orig.to_str(True),_i(g,i,[l])))
 q,e,h=[l],[],True
 while q:
  b=q.pop(0)
  if b.is_const():g=_qm(g,b.cval());continue
  if b.lc()[0]<0:g,b=_qneg(g),b.neg()
  f=None;n=len(b.terms)
  if n==2:f=_b(b,a)
  elif n==3:f=_d(b,a)
  elif n==4:f=_f(b,a,h and not c)
  if f is None and len(b.vars())==1 and b.tdeg()>=3:f=_g(b,a)
  h=False
  if f is not None:
   for r in f:
    s,t,p=_n(r);g,i=_qm(g,s),_mmul(i,t)
    if not p.is_const():q.append(p)
  else:e.append(b)
 if not _m(orig,g,i,e):return _no('Factoring',d)
 if not c and len(e)==1:o=orig.to_str();a.append(_st('Does not factor further','Irreducible over the rationals',o,o));return _ok('Factoring',d,o,a,['Irreducibility Check'])
 j=_i(g,i,e)
 if len(a)>1 or(c and len(e)>1):a.append(_st('Complete factorization','Combine all factors',None,j))
 a.append(_st('Check: multiply the factors','Expanding gives original polynomial',j,orig.to_str()));return _ok('Factoring',d,j,a,['Factoring'])
def _j(p,v):
 d=p.deg(v);c=[(0,1)]*(d+1)
 for m,q in p.terms.items():c[d-(m[0][1]if m else 0)]=q
 return c
def _a(cs,v):d=len(cs)-1;return _MPoly({(((v,d-i),)if d-i>0 else()):q for i,q in enumerate(cs)if q[0]!=0})
def poly_div_steps(ns,ds,var=None,mi=0):
 P,D=_ppoly(ns),_ppoly(ds);b='(%s)/(%s)'%(ns,ds)
 if P is None or D is None or D.is_zero():return _no('Polynomial Division',b)
 n=sorted(set(P.vars())|set(D.vars()))
 if len(n)!=1:return _no('Polynomial Division',b)
 v=var or n[0];pc,f=_j(P,v),_j(D,v);g,e=len(pc)-1,len(f)-1
 if e<1 or g<e:return _no('Polynomial Division',b)
 c=['Long Division','Synthetic Division']if e==1 else['Long Division'];mi%=len(c);b='(%s)/(%s)'%(P.to_str(),D.to_str());a=[]
 if mi==1 and e==1:
  ad,s=f[0],f[1];l=_qd(_qneg(s),ad);a.append(_st('Find divisor root','Set %s = 0'%D.to_str(),D.to_str()+' = 0','%s = %s'%(v,_qstr(l))));a.append(_st('Dividend coefficients','Descending powers with 0 placeholders',P.to_str(),'['+', '.join(_qstr(x)for x in pc)+']'));out=[pc[0]]
  for i in range(1,len(pc)):out.append(_qa(pc[i],_qm(out[-1],l)))
  a.append(_st('Synthetic division row','Bring down, multiply by %s, add down'%_qstr(l),None,'['+', '.join(_qstr(x)for x in out)+']'));o=out[-1];k=[_qd(x,ad)for x in out[:-1]]if ad!=(1,1)else out[:-1];Q,R=_a(k,v),(_MPoly({():o})if o[0]!=0 else _MPoly())
 else:
  d,k=list(pc),[(0,1)]*(g-e+1)
  for i in range(g-e+1):
   if d[i][0]==0:continue
   m=_qd(d[i],f[0]);k[i]=m;p=g-e-i;q=_MPoly({((v,p),)if p>0 else():m});t=q.mul(D);r=_a(d[i:],v)
   for j in range(e+1):d[i+j]=_qs(d[i+j],_qm(m,f[j]))
   u=_a(d[i+1:],v);a.append(_st('Divide leading terms','Quotient term %s; multiply and subtract'%q.to_str(),r.to_str(),'(%s) - (%s) = %s'%(r.to_str(),t.to_str(),u.to_str())))
  Q,R=_a(k,v),_a(d[g-e+1:],v)
 h=Q.to_str()if R.is_zero()else '%s + (%s)/(%s)'%(Q.to_str(),R.to_str(),D.to_str());a.append(_st('Quotient and remainder','Q(%s) + R(%s)/D(%s)'%(v,v,v),None,h));return _ok('Polynomial Division',b,h,a,c,mi)

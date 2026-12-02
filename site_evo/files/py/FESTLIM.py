import festep as _fs;from festep import(_ceval,_eval_num_str,_fnum,_no,_norm,_ok,_ppoly,_qd,_qstr,_split,_st,_unpar,)
def _a(s,v):
 import festcal;a=festcal._pcast(s)
 if a is None:return None
 return festcal._dnode(a,v)[0]
def limit_steps(ex,v='x',tgt='0',direc=None,am='rad'):
 s,g=_norm(ex).strip(),_norm(str(tgt)).strip();prob='limit(%s, %s, %s)'%(s,v,g)if not direc else 'limit(%s, %s, %s, %s)'%(s,v,g,direc);a=[];_cv_cache=[False,None]
 def get_cv():
  if not _cv_cache[0]:_cv_cache[0]=True;_cv_cache[1]=_ceval(prob,am)
  return _cv_cache[1]
 if g.lower()in('oo','+oo','inf','+inf','-oo','-inf'):
  F=-1.0 if g.startswith('-')else 1.0;h=_split(s,'/')
  if len(h)==2:
   o,p=_ppoly(h[0]),_ppoly(h[1])
   if o is not None and p is not None and len(set(o.vars())|set(p.vars()))<=1:
    u,w=o.tdeg(),p.tdeg();a.append(_st('Divide by highest power','Divide top & bottom by %s^%d'%(v,max(u,w)),prob,'deg %d vs %d'%(u,w)))
    if u<w:b='0'
    elif u==w:b=_qstr(_qd(o.lc(),p.lc()))
    else:G=_qd(o.lc(),p.lc());b='oo' if((1 if G[0]>0 else-1)*(1 if(F>0 or(u-w)%2==0)else-1))>0 else '-oo'
    a.append(_st('Evaluate limit at infinity','Lower-order terms -> 0',None,b));return _ok('Limit at Infinity',prob,b,a,['Leading Terms'])
  d=get_cv()
  if len(h)==2 and d:e=_a(h[0],v)or _ceval('diff(%s, %s)'%(h[0],v))or h[0];f=_a(h[1],v)or _ceval('diff(%s, %s)'%(h[1],v))or h[1];a.append(_st("L'Hopital's rule",'oo/oo: differentiate top & bottom',prob,'limit((%s)/(%s), %s, %s)'%(e,f,v,g)));a.append(_st('Evaluate limit','Simplify limit',None,d));return _ok('Limit at Infinity',prob,d,a,["L'Hopital's Rule"])
  return _ok('Limit at Infinity',prob,d,[_st('Evaluate limit','Asymptotic behavior',prob,d)],['Asymptotics'])if d else _no('Limit',prob)
 i=_eval_num_str(g,am=am)
 if i is None:return _no('Limit',prob)
 c=_eval_num_str(s,{v:i},am)
 if c is not None:
  D,E=_eval_num_str(s,{v:i-1e-6},am),_eval_num_str(s,{v:i+1e-6},am)
  if(D is None or abs(D-c)<1e-2*(1+abs(c)))and(E is None or abs(E-c)<1e-2*(1+abs(c))):d=get_cv()if(_ppoly(s)is None and any(k in s for k in('/','sqrt(','sin(','cos(','tan(','ln(')))else None;b=d if(d and 'limit(' not in d)else _fnum(c);return _ok('Limit',prob,b,[_st('Direct substitution','Continuous at %s = %s'%(v,g),prob,b)],['Direct Substitution'])
 h=_split(s,'/')
 if len(h)==2:
  j,r=_unpar(h[0]),_unpar(h[1]);z,A=_eval_num_str(j,{v:i},am),_eval_num_str(r,{v:i},am)
  if z is not None and A is not None and abs(z)<1e-7 and abs(A)<1e-7:
   o,p=_ppoly(j),_ppoly(r)
   if o is not None and p is not None:H,I=_fs.factor_steps(j),_fs.factor_steps(r);a.append(_st('Check form','Direct substitution gives 0/0',prob,'0/0'));a.append(_st('Factor and cancel','Cancel common factor (%s - %s)'%(v,g),s,'(%s)/(%s)'%(H['answer_str']or j,I['answer_str']or r)));d=get_cv();J=_eval_num_str(s,{v:i+1e-6},am);b=d if(d and 'limit(' not in d)else _fnum(J);a.append(_st('Direct substitution','Substitute %s = %s'%(v,g),None,b));return _ok('Limit (Factor & Cancel)',prob,b,a,['Factor and Cancel'])
   if 'sqrt(' in j and('-' in j or '+' in j):l=j.replace('-','+')if '-' in j else j.replace('+','-');a.append(_st('Check form','0/0 indeterminate form',prob,'0/0'));a.append(_st('Multiply by conjugate','Multiply top & bottom by (%s)'%l,s,'((%s)*(%s))/((%s)*(%s))'%(j,l,r,l)));d=get_cv();b=d if(d and 'limit(' not in d)else _fnum(_eval_num_str(s,{v:i+1e-6},am));a.append(_st('Cancel & substitute','Evaluate at %s = %s'%(v,g),None,b));return _ok('Limit (Conjugate)',prob,b,a,['Conjugate'])
   a.append(_st('Check form','0/0 indeterminate form',prob,'0/0'));B,C=j,r
   for _ in range(3):
    e,f=_a(B,v),_a(C,v)
    if e is None or f is None:break
    a.append(_st("L'Hopital's rule",'Differentiate top & bottom','limit((%s)/(%s), %s, %s)'%(B,C,v,g),'limit((%s)/(%s), %s, %s)'%(e,f,v,g)));x,q=_eval_num_str(e,{v:i},am),_eval_num_str(f,{v:i},am)
    if x is not None and q is not None and abs(q)>1e-8:d=get_cv();b=d if(d and 'limit(' not in d)else _fnum(x/q);a.append(_st('Direct substitution','Substitute %s = %s'%(v,g),None,b));return _ok("Limit (L'Hopital's Rule)",prob,b,a,["L'Hopital's Rule"])
    B,C=e,f
  if A is not None and abs(A)<1e-7 and(z is None or abs(z)>1e-6):
   m,n=_eval_num_str(s,{v:i-1e-5},am),_eval_num_str(s,{v:i+1e-5},am);t,y=('oo' if(m and m>0)else '-oo'),('oo' if(n and n>0)else '-oo')
   if direc in('-',-1,'-1'):return _ok('One-Sided Limit',prob,t,[_st('Left-hand limit','c/0 pole',prob,t)],['One-Sided Check'])
   if direc in('+',1,'+1','1'):return _ok('One-Sided Limit',prob,y,[_st('Right-hand limit','c/0 pole',prob,y)],['One-Sided Check'])
   a.append(_st('Check one-sided limits','Evaluate left & right at pole',prob,'left=%s, right=%s'%(t,y)));b=t if t==y else 'does not exist';a.append(_st('One-sided conclusion','Both sides agree' if t==y else 'Left != right limit',None,b));return _ok('Limit',prob,b,a,['One-Sided Check'])
 m,n=_eval_num_str(s,{v:i-1e-5},am),_eval_num_str(s,{v:i+1e-5},am)
 if m is not None and n is not None:
  if abs(m-n)>1e-3*(1+abs(m)+abs(n)):return _ok('Limit (DNE)',prob,'does not exist',[_st('One-sided limits differ','left=%s, right=%s'%(_fnum(m),_fnum(n)),prob,'does not exist')],['One-Sided Check'])
  d=get_cv();b=d if(d and 'limit(' not in d)else _fnum(0.5*(m+n));return _ok('Limit',prob,b,[_st('Evaluate limit','Approach %s = %s'%(v,g),prob,b)],['Limit'])
 return _no('Limit',prob)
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
 l=max(1,min(6,int(float(ord_s))));c='taylor(%s, %s, %s, %d)'%(ex,v,ctr,l);d,m,b,e=ex,[],[],1;f=v if abs(a)<1e-11 else '(%s - %s)'%(v,ctr)
 for k in range(l+1):
  if k>0:
   e*=k;d=_a(d,v)
   if d is None:return _no('Taylor Polynomial',c)
   m.append(_st('Derivative #%d'%k,'Differentiate wrt '+v,None,'f^(%d)(%s) = %s'%(k,v,d)))
  o=_eval_num_str(d,{v:a},am)
  if o is None:return _no('Taylor Polynomial',c)
  n=o/e
  if abs(n)>1e-10:g,h=n<0,_fnum(abs(n));j=h if k==0 else(f if(k==1 and h=='1')else('%s*%s'%(h,f)if k==1 else('%s^%d'%(f,k)if h=='1' else '%s*%s^%d'%(h,f,k))));b.append((('-'+j)if g else j)if not b else((' - '+j)if g else(' + '+j)))
 i=(''.join(b)if b else '0')+' + O(%s^%d)'%(f,l+1);m.append(_st('Taylor polynomial','Assemble f^(k)(a)/k!*(%s)^k'%f,None,i));return _ok('Taylor Polynomial',c,i,m,['Taylor Formula'])

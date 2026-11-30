import math;import sys;_PI=math.pi;_E=math.e;_CAS_MISS=False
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
 try:import fecore;return fecore.to_2d(fecore.parse_expr(text))
 except Exception:return('sym',str(text))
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
  if abs(v-p/q)<1e-8:g=_gcd(abs(int(p)),q);b,c=int(p)//g,q//g;return str(b)if c==1 else '%d/%d'%(b,c)
 s=('%.'+str(sig)+'g')%v
 if 'e' not in s and 'E' not in s and '.' in s:s=s.rstrip('0').rstrip('.')
 return '0' if s=='-0' else s
def _split_top(s,sep=','):
 a,b,c=[],0,0
 for i,d in enumerate(s):
  if d in '([{<':b+=1
  elif d in ')]}>':b-=1
  elif b==0 and d==sep:a.append(s[c:i].strip());c=i+1
 a.append(s[c:].strip());return a
def _j(v):
 if isinstance(v,(list,tuple)):return[str(x).strip()for x in v]
 s=str(v).strip()
 if(s.startswith('[')and s.endswith(']'))or(s.startswith('<')and s.endswith('>'))or(s.startswith('(')and s.endswith(')')):s=s[1:-1].strip()
 return[c.strip()for c in _split_top(s,',')if c.strip()]
def _i(s):
 if isinstance(s,(int,float)):return float(s)
 st=str(s).strip().replace('\u2212','-').replace('\u03c0','pi').replace('^','**');ns={'__builtins__':{},'pi':_PI,'e':_E,'sqrt':math.sqrt,'sin':math.sin,'cos':math.cos,'tan':math.tan,'ln':math.log,'exp':math.exp,'abs':abs}
 try:
  v=eval(st,ns,{})
  if isinstance(v,(int,float))and not(math.isnan(v)or math.isinf(v)):return float(v)
 except Exception:pass
 return None
def _J(v):return all(_i(c)is not None for c in v)
def _cas_eval(expr_str,angle_mode='rad'):
 _,a=_get_cas()
 if a is not None:
  try:
   r=a.eval_cas(expr_str,simplify=True,angle_mode=angle_mode)
   if r.get('ok')and r.get('exact'):return r['exact']
  except Exception:pass
 return None
def _simp(expr_str):
 v=_i(expr_str)
 if v is not None:return _fmt_num(v)
 r=_cas_eval('simplify(%s)'%expr_str)
 if r is not None:return r
 return _I(expr_str)
def _I(s):
 t=s.replace(' ','')
 if t.startswith('0+'):t=t[2:]
 if t.endswith('+0'):t=t[:-2]
 if t.startswith('1*'):t=t[2:]
 if t.endswith('*1'):t=t[:-2]
 if t.startswith('0*')or t.endswith('*0'):return '0'
 return t if t else '0'
def _q(a,b):
 c,d=_i(a),_i(b)
 if c is not None and d is not None:return _fmt_num(c*d)
 if c is not None:
  if abs(c)<1e-11:return '0'
  if abs(c-1.0)<1e-11:return b
  if abs(c+1.0)<1e-11:return '-('+b+')' if('+' in b or '-' in b[1:])else('-'+b)
 if d is not None:
  if abs(d)<1e-11:return '0'
  if abs(d-1.0)<1e-11:return a
  if abs(d+1.0)<1e-11:return '-('+a+')' if('+' in a or '-' in a[1:])else('-'+a)
 return _simp('(%s)*(%s)'%(a,b))
def _H(a,b):
 c,d=_i(a),_i(b)
 if c is not None and d is not None:return _fmt_num(c+d)
 if c is not None and abs(c)<1e-11:return b
 if d is not None and abs(d)<1e-11:return a
 return _simp('(%s)+(%s)'%(a,b))
def _B(a,b):
 c,d=_i(a),_i(b)
 if c is not None and d is not None:return _fmt_num(c-d)
 if d is not None and abs(d)<1e-11:return a
 if c is not None and abs(c)<1e-11:return _q('-1',b)
 return _simp('(%s)-(%s)'%(a,b))
def _G(a,b):
 d,c=_i(a),_i(b)
 if d is not None and c is not None and abs(c)>1e-12:return _fmt_num(d/c)
 if d is not None and abs(d)<1e-11:return '0'
 if c is not None and abs(c-1.0)<1e-11:return a
 return _simp('(%s)/(%s)'%(a,b))
def _K(a):
 b=_i(a)
 if b is not None:return _fmt_num(b*b)
 return _simp('(%s)^2'%a)
def _s(a):
 c=_i(a)
 if c is not None:
  if c<-1e-11:return 'sqrt(%s)'%a
  if abs(c)<1e-11:return '0'
  f=round(c)
  if abs(c-f)<1e-9 and f>=0:
   n=int(f);r=int(round(math.sqrt(n)))
   if r*r==n:return str(r)
   e=1;b=n;d=2
   while d*d<=b:
    while b%(d*d)==0:e*=d;b//=d*d
    d+=1
   if e>1:return '%d*sqrt(%d)'%(e,b)
   return 'sqrt(%d)'%n
  for q in range(2,25):
   p=round(c*q)
   if abs(c-p/q)<1e-8 and p>0:
    h=_s(str(int(p)));g=_s(str(q))
    if 'sqrt' not in g:return '%s/%s'%(h,g)
  return _fmt_num(math.sqrt(c))
 return _simp('sqrt(%s)'%a)
def _f(comps):return '['+', '.join(str(c)for c in comps)+']'
def _step(rule,text,before_str,after_str,substeps=None):return{'rule':rule,'text':text,'before_2d':_spec2d(before_str)if before_str is not None else None,'after_2d':_spec2d(after_str),'expr_str':after_str,'substeps':substeps if substeps else[]}
def _n(expr_str,var_map):
 _,fecas=_get_cas()
 if fecas is not None:
  try:
   v=fecas.eval_num(expr_str,var_map)
   if v is not None and not(math.isnan(v)or math.isinf(v)):return float(v)
  except Exception:pass
 s=str(expr_str).replace('^','**').replace('\u2212','-').replace('\u03c0','pi');out=[];n=len(s)
 for i,ch in enumerate(s):
  out.append(ch)
  if i+1<n:
   nxt=s[i+1]
   if(ch.isdigit()or ch==')')and(nxt.isalpha()or nxt=='('):
    if not(ch.isdigit()and nxt in('e','E')and i+2<n and(s[i+2].isdigit()or s[i+2]in '+-')):out.append('*')
 ns={'__builtins__':{},'pi':_PI,'e':_E,'sin':math.sin,'cos':math.cos,'tan':math.tan,'asin':math.asin,'acos':math.acos,'atan':math.atan,'arcsin':math.asin,'arccos':math.acos,'arctan':math.atan,'sqrt':math.sqrt,'abs':abs,'exp':math.exp,'ln':math.log,'log':lambda u,b=10.0:math.log(u)/math.log(b)}
 for k,v in var_map.items():ns[k]=float(v)
 try:
  val=eval(''.join(out),ns,{})
  if isinstance(val,(int,float))and not(math.isnan(val)or math.isinf(val)):return float(val)
 except Exception:pass
 return None
def _D(a,c='t'):
 b=_cas_eval('diff(%s, %s)'%(a,c))
 if b is not None and 'diff(' not in b:return b
 return _p(a,c)
def _p(j,e='t'):
 s=str(j).strip().replace(' ','').replace('\u2212','-')
 if not s:return '0'
 while s.startswith('(')and s.endswith(')'):
  d,x=0,True
  for i,c in enumerate(s):
   d+=(c=='(')-(c==')')
   if d==0 and i<len(s)-1:x=False;break
  if x:s=s[1:-1]
  else:break
 if e not in s:return '0'
 if s==e:return '1'
 if s=='-'+e:return '-1'
 g=[];a,m=0,0
 for i,c in enumerate(s):
  if c in '([':a+=1
  elif c in ')]':a-=1
  elif a==0 and i>0 and c in '+-' and s[i-1]not in '*/^(eE':g.append(s[m:i]);m=i
 g.append(s[m:])
 if len(g)>1:
  b=[]
  for r in g:
   t=-1 if r.startswith('-')else 1;q=r[1:]if r[0]in '+-' else r;h=_p(q,e)
   if h=='0':continue
   if t<0:h=h[1:]if h.startswith('-')else('-'+h)
   if not b:b.append(h)
   elif h.startswith('-'):b.append(' - '+h[1:])
   else:b.append(' + '+h)
  return ''.join(b)if b else '0'
 if s.startswith('-'):
  h=_p(s[1:],e)
  if h=='0':return '0'
  return h[1:]if h.startswith('-')else('-'+h)
 a=0
 for i in range(len(s)-1,-1,-1):
  c=s[i]
  if c in ')]':a+=1
  elif c in '([':a-=1
  elif a==0 and c=='*':
   u,v=s[:i],s[i+1:];n,o=_p(u,e),_p(v,e)
   if n=='0':return _q(u,o)
   if o=='0':return _q(n,v)
   return _H(_q(n,v),_q(u,o))
  elif a==0 and c=='/':
   u,v=s[:i],s[i+1:];n,o=_p(u,e),_p(v,e)
   if o=='0':return _G(n,v)
   if n=='0':return _G(_q(_q('-1',u),o),'(%s)^2'%v)
   return '((%s)*(%s) - (%s)*(%s))/(%s)^2'%(n,v,u,o,v)
 for i in range(1,len(s)):
  if s[i-1].isdigit()and(s[i].isalpha()or s[i]=='('):u,v=s[:i],s[i:];return _q(u,_p(v,e))
 a=0
 for i,c in enumerate(s):
  if c in '([':a+=1
  elif c in ')]':a-=1
  elif a==0 and c=='^':
   f,k=s[:i],s[i+1:]
   if e not in k:
    w=_i(k);y=_p(f,e)
    if w is not None:p=_fmt_num(w-1.0);A='1' if p=='0' else(f if p=='1' else '%s^%s'%(f,p));return _q(_q(_fmt_num(w),A),y)
    return '%s*%s^(%s-1)*(%s)'%(k,f,k,y)
   if f=='e':B=_p(k,e);return _q(B,s)
   return '%s*ln(%s)*(%s)'%(s,f,_p(k,e))
 for z,l in(('sin',lambda u:'cos(%s)'%u),('cos',lambda u:'-sin(%s)'%u),('tan',lambda u:'sec(%s)^2'%u),('exp',lambda u:'exp(%s)'%u),('ln',lambda u:'1/(%s)'%u),('sqrt',lambda u:'1/(2*sqrt(%s))'%u),('arctan',lambda u:'1/(1+(%s)^2)'%u),('atan',lambda u:'1/(1+(%s)^2)'%u),):
  if s.startswith(z+'(')and s.endswith(')'):u=s[len(z)+1:-1];n=_p(u,e);return _q(l(u),n)
 return '0'
def _x(comps,t='t'):
 a=[_K(c)for c in comps];b=' + '.join(a);vals=[]
 for h in(0.13,0.77,1.49,2.31,-0.63):
  d=0.0;f=True
  for c in comps:
   e=_n(c,{t:h})
   if e is None:f=False;break
   d+=e*e
  if not f:vals=[];break
  vals.append(d)
 if vals and all(abs(v-vals[0])<1e-6*(1.0+abs(vals[0]))for v in vals[1:]):return _fmt_num(vals[0]),True
 g=_cas_eval('simplify(%s)'%b);return(g if g is not None else b),False
def dot_product(u,v):
 a,b=_j(u),_j(v)
 if len(a)!=len(b)or not a:return{'has_steps':False,'ok':False,'error':'Vectors must have the same length'}
 h='%s * %s'%(_f(a),_f(b));d=' + '.join('(%s)*(%s)'%(x,y)for x,y in zip(a,b));f=[_q(x,y)for x,y in zip(a,b)];e=' + '.join(f).replace('+ -','- ');c='0'
 for p in f:c=_H(c,p)
 g=[_step('Dot product formula','Multiply corresponding components and add',h,d),_step('Evaluate products','Simplify each component product',d,e),_step('Sum terms','Combine into a single scalar',e,c)];i=_i(c)
 if i is not None and abs(i)<1e-10:g.append(_step('Orthogonality check','u . v = 0, so the vectors are orthogonal',None,'orthogonal'))
 return{'has_steps':True,'ok':True,'title':'Dot Product','problem_2d':_spec2d(h),'answer_2d':_spec2d(c),'answer_str':c,'value':i,'steps':g,'methods':['Component Formula'],'method_idx':0}
dot=dot_product
def cross_product(u,v):
 a,b=_j(u),_j(v)
 if len(a)==2:a=a+['0']
 if len(b)==2:b=b+['0']
 if len(a)!=3 or len(b)!=3:return{'has_steps':False,'ok':False,'error':'Cross product requires 2D or 3D vectors'}
 f='cross(%s, %s)'%(_f(a),_f(b));h='(%s)*(%s) - (%s)*(%s)'%(a[1],b[2],a[2],b[1]);i='(%s)*(%s) - (%s)*(%s)'%(a[0],b[2],a[2],b[0]);j='(%s)*(%s) - (%s)*(%s)'%(a[0],b[1],a[1],b[0]);k=_B(_q(a[1],b[2]),_q(a[2],b[1]));l=_B(_q(a[2],b[0]),_q(a[0],b[2]));m=_B(_q(a[0],b[1]),_q(a[1],b[0]));res_vec=[k,l,m];g=_f(res_vec);e=('mat',[[('sym','i'),('sym','j'),('sym','k')],[_spec2d(x)for x in a],[_spec2d(x)for x in b]]);d=[{'rule':'Cross product determinant','text':'Set up the 3x3 determinant with i, j, k','before_2d':_spec2d(f),'after_2d':e,'expr_str':'det([[i,j,k], %s, %s])'%(_f(a),_f(b)),'substeps':[]},_step('Expand along first row','Expand the three 2x2 minors (with -j)',None,'i*(%s) - j*(%s) + k*(%s)'%(h,i,j)),_step('Simplify components','Evaluate each determinant',None,g)]
 if all((_i(c)is not None and abs(_i(c))<1e-10)for c in res_vec):d.append(_step('Parallel check','u x v = [0, 0, 0], so the vectors are parallel',None,'parallel'))
 return{'has_steps':True,'ok':True,'title':'Cross Product','problem_2d':_spec2d(f),'answer_2d':_spec2d(g),'answer_str':g,'vector':res_vec,'steps':d,'methods':['3x3 Determinant'],'method_idx':0}
cross=cross_product
def vec_norm(u):
 a=_j(u)
 if not a:return{'has_steps':False,'ok':False,'error':'Empty vector'}
 g='norm(%s)'%_f(a);c=' + '.join('(%s)^2'%x for x in a);d=[_K(x)for x in a];b='0'
 for h in d:b=_H(b,h)
 e=_s(b);f=[_step('Magnitude formula','Take the square root of the sum of squared components',g,'sqrt(%s)'%c),_step('Sum of squares','Evaluate and add the squares',None,'sqrt(%s)'%b)]
 if e!='sqrt(%s)'%b:f.append(_step('Simplify radical','Reduce the square root','sqrt(%s)'%b,e))
 return{'has_steps':True,'ok':True,'title':'Vector Magnitude','problem_2d':_spec2d(g),'answer_2d':_spec2d(e),'answer_str':e,'value':_i(e),'steps':f,'methods':['Euclidean Norm'],'method_idx':0}
norm=vec_norm
def vec_proj(u,v):
 a,b=_j(u),_j(v)
 if len(a)!=len(b)or not a:return{'has_steps':False,'ok':False,'error':'Vectors must have the same length'}
 g='proj(%s, %s)'%(_f(a),_f(b));e=dot_product(a,b);f=dot_product(b,b);k=_i(f['answer_str'])
 if k is not None and abs(k)<1e-12:return{'has_steps':False,'ok':False,'error':'Cannot project onto zero vector'}
 scale=_G(e['answer_str'],f['answer_str']);c=[_q(scale,bi)for bi in b];h=_f(c);i=_s(f['answer_str']);d=_G(e['answer_str'],i);j=[_step('Projection formula','proj_v(u) = ((u . v) / (v . v)) * v',g,'((u . v)/(v . v))*v'),_step('Compute u . v','Dot product of u and v',None,'u . v = '+e['answer_str'],substeps=e['steps']),_step('Compute v . v','Squared magnitude of v',None,'v . v = '+f['answer_str']),_step('Scale v','Multiply v by (u . v)/(v . v) = '+scale,'(%s)*%s'%(scale,_f(b)),h),_step('Scalar projection','comp_v(u) = (u . v)/|v|',None,'comp_v(u) = '+d)];return{'has_steps':True,'ok':True,'title':'Vector Projection','problem_2d':_spec2d(g),'answer_2d':_spec2d(h),'answer_str':h,'vector':c,'scalar_proj':d,'steps':j,'methods':['Dot Product Projection'],'method_idx':0}
proj=vec_proj
def vec_angle(u,v,angle_mode='rad'):
 a,b=_j(u),_j(v)
 if len(a)!=len(b)or not a:return{'has_steps':False,'ok':False,'error':'Vectors must have the same length'}
 f='angle(%s, %s)'%(_f(a),_f(b));g=dot_product(a,b);l=vec_norm(a);m=vec_norm(b);n,o,p=l['value'],m['value'],g['value']
 if n is None or o is None or p is None or n<1e-12 or o<1e-12:return{'has_steps':False,'ok':False,'error':'Need nonzero numeric vectors for angle'}
 h=max(-1.0,min(1.0,p/(n*o)));d=math.acos(h);i=d*180.0/_PI;c=None
 for k,q,r in((0,1,'0'),(1,6,'pi/6'),(1,4,'pi/4'),(1,3,'pi/3'),(1,2,'pi/2'),(2,3,'2*pi/3'),(3,4,'3*pi/4'),(5,6,'5*pi/6'),(1,1,'pi'),):
  if abs(d-k*_PI/q)<1e-6:c=r;break
 if angle_mode=='deg':e=_fmt_num(i,5)+' deg'
 else:e=c if c is not None else _fmt_num(d,6)
 j=[_step('Angle formula','cos(theta) = (u . v) / (|u| * |v|)',f,'cos(theta) = (u . v)/(|u|*|v|)'),_step('Dot product & norms','u . v = %s, |u| = %s, |v| = %s'%(g['answer_str'],l['answer_str'],m['answer_str']),None,'cos(theta) = (%s)/((%s)*(%s))'%(g['answer_str'],l['answer_str'],m['answer_str'])),_step('Inverse cosine','Evaluate arccos(cos(theta)) (%.4g rad, %.4g deg)'%(d,i),None,'theta = '+e)];return{'has_steps':True,'ok':True,'title':'Angle Between Vectors','problem_2d':_spec2d(f),'answer_2d':_spec2d(e),'answer_str':e,'radians':d,'degrees':i,'steps':j,'methods':['Dot Product Formula'],'method_idx':0}
angle=vec_angle
def line_3d(P,Q,t='t'):
 p,q=_j(P),_j(Q)
 if len(p)!=len(q)or len(p)not in(2,3):return{'has_steps':False,'ok':False,'error':'Points must be 2D or 3D'}
 v=[_B(q[i],p[i])for i in range(len(p))];a=[_H(p[i],_q(v[i],t))for i in range(len(p))];b=_f(a);c=[_step('Direction vector','Compute v = Q - P','%s - %s'%(_f(q),_f(p)),'v = '+_f(v)),_step('Vector equation of line','Use r(%s) = P + %s*v'%(t,t),None,'r(%s) = %s + %s*%s'%(t,_f(p),t,_f(v))),_step('Parametric form','Combine components',None,'r(%s) = %s'%(t,b))];return{'has_steps':True,'ok':True,'title':'Line Through Two Points','problem_2d':_spec2d('line2p(%s, %s)'%(_f(p),_f(q))),'answer_2d':_spec2d(b),'answer_str':b,'direction':v,'line':a,'steps':c,'methods':['Point-Direction Form'],'method_idx':0}
line2p=line_3d
def _y(d,a='t'):
 for b in('t','T','s','u','v','k'):
  for c in d:
   for i,g in enumerate(c):
    if g==b:
     e=(i==0)or(not c[i-1].isalpha());f=(i+1==len(c))or(not c[i+1].isalpha())
     if e and f:return b
 return a
def lines_intersect(l1,l2,t='t'):
 c1,c2=_j(l1),_j(l2);n=len(c1)
 if n!=len(c2)or n not in(2,3):return{'has_steps':False,'ok':False,'error':'Lines must be 2D or 3D'}
 t1=_y(c1,t);t2=_y(c2,t);p1=[_n(c,{t1:0.0})for c in c1];q1=[_n(c,{t1:1.0})for c in c1];p2=[_n(c,{t2:0.0})for c in c2];q2=[_n(c,{t2:1.0})for c in c2]
 if any(x is None for x in p1+q1+p2+q2):return{'has_steps':False,'ok':False,'error':'Could not evaluate line parameters'}
 v1=[q1[i]-p1[i]for i in range(n)];v2=[q2[i]-p2[i]for i in range(n)];p=[_fmt_num(x)for x in v1];q=[_fmt_num(x)for x in v2];b=[_step('Direction vectors','Extract direction vectors from coefficients of parameter',None,'v1 = %s, v2 = %s'%(_f(p),_f(q)))];d=True
 for i in range(n):
  for j in range(i+1,n):
   if abs(v1[i]*v2[j]-v1[j]*v2[i])>1e-7:d=False
 if d:
  l=[p1[i]-p2[i]for i in range(n)];f=True
  for i in range(n):
   for j in range(i+1,n):
    if abs(l[i]*v2[j]-l[j]*v2[i])>1e-7:f=False
  a='same line' if f else 'parallel (no intersection)';b.append(_step('Parallel check','Direction vectors are proportional',None,a));return{'has_steps':True,'ok':True,'title':'Intersection of Lines','problem_2d':_spec2d('lines(%s, %s)'%(_f(c1),_f(c2))),'answer_2d':('sym',a),'answer_str':a,'relation':'same' if f else 'parallel','point':None,'steps':b,'methods':['Parametric System'],'method_idx':0}
 t0=o=None;e=None
 for i in range(n):
  for j in range(i+1,n):
   m=v1[i]*(-v2[j])-(-v2[i])*v1[j]
   if abs(m)>1e-8:u,v=p2[i]-p1[i],p2[j]-p1[j];t0=(u*(-v2[j])-(-v2[i])*v)/m;o=(v1[i]*v-u*v1[j])/m;e=(i,j);break
  if e is not None:break
 b.append(_step('Solve parameter system','Set components equal and solve for t and T',None,'t = %s, T = %s'%(_fmt_num(t0),_fmt_num(o))));g=True
 if n==3:k=3-e[0]-e[1];r=p1[k]+t0*v1[k];s=p2[k]+o*v2[k];g=abs(r-s)<1e-6;b.append(_step('Check 3rd coordinate','Verify remaining equation',None,'%s = %s'%(_fmt_num(r),_fmt_num(s))if g else '%s != %s (skew)'%(_fmt_num(r),_fmt_num(s))))
 if not g:a='skew (no intersection)';return{'has_steps':True,'ok':True,'title':'Intersection of Lines','problem_2d':_spec2d('lines(%s, %s)'%(_f(c1),_f(c2))),'answer_2d':('sym',a),'answer_str':a,'relation':'skew','point':None,'steps':b,'methods':['Parametric System'],'method_idx':0}
 w=[_fmt_num(p1[i]+t0*v1[i])for i in range(n)];h='('+', '.join(w)+')';b.append(_step('Intersection point','Substitute t = %s into l1(t)'%_fmt_num(t0),None,h));return{'has_steps':True,'ok':True,'title':'Intersection of Lines','problem_2d':_spec2d('lines(%s, %s)'%(_f(c1),_f(c2))),'answer_2d':_spec2d(h),'answer_str':h,'relation':'intersect','point':w,'t':t0,'T':o,'steps':b,'methods':['Parametric System'],'method_idx':0}
def plane_eq(P,n_vec):
 p,n=_j(P),_j(n_vec)
 if len(p)!=3 or len(n)!=3:return{'has_steps':False,'ok':False,'error':'Plane requires 3D point and normal vector'}
 c='(%s)*(x - (%s)) + (%s)*(y - (%s)) + (%s)*(z - (%s)) = 0'%(n[0],p[0],n[1],p[1],n[2],p[2]);e=dot_product(n,p)['answer_str'];d=('x','y','z');a=[]
 for i in range(3):
  g=_i(n[i])
  if g is not None and abs(g)<1e-11:continue
  if g is not None:
   h=g<0;k=_fmt_num(abs(g));j=d[i]if k=='1' else k+'*'+d[i]
   if not a:a.append(('-'+j)if h else j)
   else:a.append((' - '+j)if h else(' + '+j))
  else:a.append((' + ' if a else '')+'(%s)*%s'%(n[i],d[i]))
 b=(''.join(a)if a else '0')+' = '+e;f=[_step('Point-normal form','n1*(x-x0) + n2*(y-y0) + n3*(z-z0) = 0',None,c),_step('Expand and simplify','Move constants to right side (n . P = %s)'%e,c,b)];return{'has_steps':True,'ok':True,'title':'Equation of a Plane','problem_2d':_spec2d('plane(%s, %s)'%(_f(p),_f(n))),'answer_2d':_spec2d(b),'answer_str':b,'normal':n,'steps':f,'methods':['Point-Normal Form'],'method_idx':0}
def plane_3pts(P,Q,R):
 p,q,r=_j(P),_j(Q),_j(R)
 if len(p)!=3 or len(q)!=3 or len(r)!=3:return{'has_steps':False,'ok':False,'error':'Plane requires three 3D points'}
 d=[_B(q[i],p[i])for i in range(3)];e=[_B(r[i],p[i])for i in range(3)];f=cross_product(d,e);a=f['vector'];b=plane_eq(p,a);c=[_step('Two vectors in plane','Compute PQ = Q - P and PR = R - P',None,'PQ = %s, PR = %s'%(_f(d),_f(e))),_step('Normal vector','Take cross product n = PQ x PR',None,'n = '+_f(a),substeps=f['steps'])];b['steps']=c+b['steps'];b['title']='Plane Through Three Points';return b
def curve_velocity(r,t='t'):comps=_j(r);f=[_D(c,t)for c in comps];d,a=_x(f,t);e=_s(d)if a else('sqrt(%s)'%d);b=_f(f);g=[_step('Differentiate components','Take d/d%s of each component of r(%s)'%(t,t),'r(%s) = %s'%(t,_f(comps)),"r'(%s) = %s"%(t,b)),_step('Speed |r\'(t)|','Compute magnitude of velocity vector',None,"|r'(%s)| = %s"%(t,e))];return{'has_steps':True,'ok':True,'title':'Space Curve Velocity & Speed','problem_2d':_spec2d('r(%s) = %s'%(t,_f(comps))),'answer_2d':_spec2d(b),'answer_str':b,'velocity':f,'speed_str':e,'speed_is_const':a,'steps':g,'methods':['Componentwise Derivative'],'method_idx':0}
def unit_tangent(r,t='t',t0=None):
 d=curve_velocity(r,t);vel,speed=d['velocity'],d['speed_str'];a=list(d['steps'])
 if t0 is not None:
  t0f=_i(t0)
  if t0f is None:return{'has_steps':False,'ok':False,'error':'Invalid t0'}
  v0=[_fmt_num(_n(c,{t:t0f}))for c in vel];n0=vec_norm(v0);e=[_G(c,n0['answer_str'])for c in v0];b=_f(e);a.append(_step('Evaluate at t = '+str(t0),"Compute r'(%s) and |r'(%s)|"%(t0,t0),None,"r'(%s) = %s, |r'(%s)| = %s"%(t0,_f(v0),t0,n0['answer_str'])));a.append(_step('Unit tangent vector','Divide r\'(t0) by |r\'(t0)|',None,'T(%s) = %s'%(t0,b)))
 else:T=[_G(c,speed)for c in vel];b=_f(T);a.append(_step('Unit tangent vector',"T(%s) = r'(%s) / |r'(%s)|"%(t,t,t),None,'T(%s) = %s'%(t,b)))
 return{'has_steps':True,'ok':True,'title':'Unit Tangent Vector','problem_2d':d['problem_2d'],'answer_2d':_spec2d(b),'answer_str':b,'steps':a,'methods':['Unit Tangent Formula'],'method_idx':0}
def tangent_line(r,at,t='t'):
 comps=_j(r);cv=curve_velocity(comps,t);t0f=_i(at)
 if t0f is None:return{'has_steps':False,'ok':False,'error':'Parameter t0 must be numeric'}
 p0=[_fmt_num(_n(c,{t:t0f}))for c in comps];v0=[_fmt_num(_n(c,{t:t0f}))for c in cv['velocity']];a=[_H(p0[i],_q(v0[i],t))for i in range(len(comps))];b=_f(a);d=[_step('Point on curve','Evaluate P0 = r(%s)'%at,None,'P0 = '+_f(p0)),_step('Tangent vector',"Differentiate r(%s) and evaluate at %s"%(t,at),"r'(%s) = %s"%(t,_f(cv['velocity'])),"v = r'(%s) = %s"%(at,_f(v0))),_step('Tangent line equation','L(%s) = P0 + %s*v'%(t,t),None,'L(%s) = %s'%(t,b))];return{'has_steps':True,'ok':True,'title':'Tangent Line to Space Curve','problem_2d':_spec2d('tanline(%s, %s)'%(_f(comps),at)),'answer_2d':_spec2d(b),'answer_str':b,'steps':d,'methods':['Derivative Tangent'],'method_idx':0}
def arc_length(r,a,b,t='t'):
 k=_j(r);s=curve_velocity(k,t);vel,l,j=s['velocity'],s['speed_str'],s['speed_is_const'];o,q=_i(a),_i(b)
 if o is None or q is None:return{'has_steps':False,'ok':False,'error':'Bounds must be numeric'}
 if o>q:o,q,a,b=q,o,b,a
 g=list(s['steps']);e='integrate(%s, %s, %s, %s)'%(l,t,a,b);g.append(_step('Arc length integral','Set up L = integrate(|r\'(t)|, t, a, b)',None,'L = '+e));d=None
 if j:m=_B(str(b),str(a));d=_q(l,m)
 else:
  d=_cas_eval(e)
  if d is not None and('integrate(' in d or 'int(' in d):d=None
 N=64;h=(q-o)/N
 def sp_fn(tv):
  a=0.0
  for c in vel:
   v=_n(c,{t:tv})
   if v is None:return 0.0
   a+=v*v
  return math.sqrt(a)
 n=sp_fn(o)+sp_fn(q)
 for i in range(1,N):n+=(4.0 if(i&1)else 2.0)*sp_fn(o+i*h)
 f=n*h/3.0;p=d if d is not None else _fmt_num(f,6)
 if d is not None:g.append(_step('Evaluate integral','Exact arc length (approx %s)'%_fmt_num(f,6),e,'L = '+d))
 else:g.append(_step('Numerical evaluation','Evaluate definite integral via Simpson rule',e,'L = '+p))
 return{'has_steps':True,'ok':True,'title':'Arc Length of Space Curve','problem_2d':_spec2d('arclen(%s, %s, %s)'%(_f(k),a,b)),'answer_2d':_spec2d(p),'answer_str':p,'value':f,'steps':g,'methods':['Speed Integral'],'method_idx':0}
def curvature(r,t='t',t0=None):
 comps=_j(r)
 if len(comps)==2:comps=comps+['0']
 vel=[_D(c,t)for c in comps];acc=[_D(c,t)for c in vel];a=[_step('Velocity & acceleration',"Compute r'(%s) and r''(%s)"%(t,t),None,"r' = %s, r'' = %s"%(_f(vel),_f(acc)))]
 if t0 is not None:
  t0f=_i(t0)
  if t0f is None:return{'has_steps':False,'ok':False,'error':'Invalid t0'}
  j=[_fmt_num(_n(c,{t:t0f}))for c in vel];p=[_fmt_num(_n(c,{t:t0f}))for c in acc];g=cross_product(j,p);h=vec_norm(g['vector']);i=vec_norm(j)
  if i['value']is None or i['value']<1e-12:return{'has_steps':False,'ok':False,'error':'Zero speed at t0'}
  d=h['value']/(i['value']**3);b=_fmt_num(d,6);a.append(_step('Cross product at t0',"Compute r'(%s) x r''(%s)"%(t0,t0),None,g['answer_str']));a.append(_step('Curvature formula','kappa = |r\' x r\'\'| / |r\'|^3',None,'kappa = (%s)/(%s)^3 = %s'%(h['answer_str'],i['answer_str'],b)));return{'has_steps':True,'ok':True,'title':'Curvature','problem_2d':_spec2d('curvature(%s, %s)'%(_f(comps),t0)),'answer_2d':_spec2d(b),'answer_str':b,'value':d,'steps':a,'methods':['Cross-Product Formula'],'method_idx':0}
 kvals=[]
 for tv in(0.17,0.89,1.73,2.51):
  v_n=[_n(c,{t:tv})for c in vel];a_n=[_n(c,{t:tv})for c in acc]
  if any(x is None for x in v_n+a_n):kvals=[];break
  l=v_n[1]*a_n[2]-v_n[2]*a_n[1];m=v_n[2]*a_n[0]-v_n[0]*a_n[2];n=v_n[0]*a_n[1]-v_n[1]*a_n[0];o=math.sqrt(v_n[0]**2+v_n[1]**2+v_n[2]**2)
  if o<1e-10:kvals=[];break
  kvals.append(math.sqrt(l*l+m*m+n*n)/(o**3))
 if kvals and all(abs(k-kvals[0])<1e-6*(1.0+abs(kvals[0]))for k in kvals[1:]):b=_fmt_num(kvals[0],6);a.append(_step('Curvature formula','kappa = |r\' x r\'\'| / |r\'|^3 simplifies to a constant',None,'kappa = '+b));return{'has_steps':True,'ok':True,'title':'Curvature','problem_2d':_spec2d('curvature(%s)'%_f(comps)),'answer_2d':_spec2d(b),'answer_str':b,'value':kvals[0],'steps':a,'methods':['Cross-Product Formula'],'method_idx':0}
 g=cross_product(vel,acc);e,_=_x(vel,t);f,_=_x(g['vector'],t);b='sqrt(%s)/(%s)^(3/2)'%(f,e);a.append(_step('Cross product',"Compute r'(t) x r''(t)",None,g['answer_str']));a.append(_step('Curvature formula','kappa = |r\' x r\'\'| / |r\'|^3',None,'kappa = '+b));return{'has_steps':True,'ok':True,'title':'Curvature','problem_2d':_spec2d('curvature(%s)'%_f(comps)),'answer_2d':_spec2d(b),'answer_str':b,'steps':a,'methods':['Cross-Product Formula'],'method_idx':0}
def partial_deriv(expr_str,var):d=_D(expr_str,var);a=[_step('Partial differentiation','Treat all variables other than %s as constants'%var,'d/d%s(%s)'%(var,expr_str),d)];return{'has_steps':True,'ok':True,'title':'Partial Derivative','problem_2d':_spec2d('diff(%s, %s)'%(expr_str,var)),'answer_2d':_spec2d(d),'answer_str':d,'steps':a,'methods':['Partial Differentiation'],'method_idx':0}
def gradient(expr_str,vars_list=None):
 if vars_list is None:
  e=[]
  for v in('x','y','z'):
   s=str(expr_str);c=False
   for i,j in enumerate(s):
    if j==v:
     f=(i==0)or(not s[i-1].isalpha());g=(i+1==len(s))or(not s[i+1].isalpha())
     if f and g:c=True;break
   if c:e.append(v)
  if not e:e=['x','y']
 else:e=list(vars_list)
 a=[];b=[]
 for v in e:h=_D(expr_str,v);a.append(h);b.append(_step('Partial wrt '+v,'Differentiate treating other variables as constants','d/d%s(%s)'%(v,expr_str),'df/d%s = %s'%(v,h)))
 d=_f(a);b.append(_step('Assemble gradient','Combine partial derivatives into gradient vector',None,'grad(f) = '+d));return{'has_steps':True,'ok':True,'title':'Gradient Vector','problem_2d':_spec2d('grad(%s)'%expr_str),'answer_2d':_spec2d(d),'answer_str':d,'vector':a,'vars':e,'steps':b,'methods':['Partial Derivatives'],'method_idx':0}
grad=gradient
def multi_integral(expr_str,bounds):
 g=str(expr_str).strip();a=[];b=True
 for(v,z,A)in bounds:
  q='integrate(%s, %s, %s, %s)'%(g,v,z,A);h=_cas_eval(q)
  if h is None or 'integrate(' in h or 'int(' in h:b=False;break
  a.append(_step('Integrate wrt '+v,'Evaluate inner integral from %s to %s'%(z,A),q,h));g=h
 if b and a:return{'has_steps':True,'ok':True,'title':'Multiple Integral','problem_2d':_spec2d('integrate(%s)'%expr_str),'answer_2d':_spec2d(g),'answer_str':g,'value':_i(g),'steps':a,'methods':['Iterated Integration'],'method_idx':0}
 if len(bounds)==2:
  (u,c,d),(n,e,f)=bounds;k,o=_i(e),_i(f)
  if k is not None and o is not None:
   w,x=24,24;B=(o-k)/w;i=0.0
   for s in range(w+1):
    E=1.0 if(s==0 or s==w)else(4.0 if(s&1)else 2.0);y=k+s*B;l=_n(str(c),{n:y});p=_n(str(d),{n:y})
    if l is None or p is None:return{'has_steps':False,'ok':False,'error':'Invalid integral bounds'}
    C=(p-l)/x;j=0.0
    for t in range(x+1):F=1.0 if(t==0 or t==x)else(4.0 if(t&1)else 2.0);G=l+t*C;D=_n(expr_str,{n:y,u:G});j+=F*(D if D is not None else 0.0)
    i+=E*(j*C/3.0)
   r=i*B/3.0;m=_fmt_num(r,6);a=[_step('Set up iterated integral','Integrate wrt %s in [%s, %s], then %s in [%s, %s]'%(u,c,d,n,e,f),None,'int_%s^%s int_%s^%s (%s) d%s d%s'%(e,f,c,d,expr_str,u,n)),_step('Evaluate double integral','Exact/numerical iterated value',None,m)];return{'has_steps':True,'ok':True,'title':'Double Integral','problem_2d':_spec2d(expr_str),'answer_2d':_spec2d(m),'answer_str':m,'value':r,'steps':a,'methods':['Iterated Integration'],'method_idx':0}
 return{'has_steps':False,'ok':False,'error':'Could not evaluate multiple integral'}
def vector_steps(text,env=None,angle_mode='rad'):
 s=str(text).strip()
 if '(' not in s or not s.endswith(')'):return{'has_steps':False,'ok':False,'steps':[]}
 c=s.find('(');b=s[:c].strip().lower();a=_split_top(s[c+1:-1],',')
 if b in('dot','dotp')and len(a)==2:return dot_product(a[0],a[1])
 if b in('cross','crossp')and len(a)==2:return cross_product(a[0],a[1])
 if b in('norm','mag','length')and len(a)==1:return vec_norm(a[0])
 if b in('proj','project')and len(a)==2:return vec_proj(a[0],a[1])
 if b=='angle' and len(a)==2:return vec_angle(a[0],a[1],angle_mode=angle_mode)
 if b in('line2p','line3d')and len(a)==2:return line_3d(a[0],a[1])
 if b=='lines' and len(a)==2:return lines_intersect(a[0],a[1])
 if b=='plane':
  if len(a)==2:return plane_eq(a[0],a[1])
  if len(a)==3:return plane_3pts(a[0],a[1],a[2])
 if b in('vel','velocity')and len(a)>=1:return curve_velocity(a[0],a[1]if len(a)>1 else 't')
 if b in('utangent','unittan','unit_tangent'):
  if len(a)==1:return unit_tangent(a[0])
  if len(a)==2:return unit_tangent(a[0],t0=a[1])
  if len(a)==3:return unit_tangent(a[0],t=a[1],t0=a[2])
 if b=='tanline' and len(a)>=2:return tangent_line(a[0],a[1],a[2]if len(a)>2 else 't')
 if b in('arclen','arclength')and len(a)>=3:return arc_length(a[0],a[1],a[2],a[3]if len(a)>3 else 't')
 if b in('curvature','kappa'):
  if len(a)==1:return curvature(a[0])
  if len(a)==2:return curvature(a[0],t0=a[1])
  return curvature(a[0],t=a[1],t0=a[2])
 if b in('grad','gradient'):
  if len(a)==1:return gradient(a[0])
  return gradient(a[0],_j(a[1]))
 if b=='partial' and len(a)==2:return partial_deriv(a[0],a[1])
 if b in('dblint','int2')and len(a)==7:return multi_integral(a[0],[(a[1],a[2],a[3]),(a[4],a[5],a[6])])
 return{'has_steps':False,'ok':False,'steps':[]}
def _register_cmds():
 _,b=_get_cas()
 if b is None or not hasattr(b,'register_pack_cmd'):return
 def _wrap(name):
  def _fn(args,env=None,angle_mode='rad'):
   c=', '.join(str(a)for a in args)if isinstance(args,(list,tuple))else str(args);b=vector_steps('%s(%s)'%(name,c),env=env,angle_mode=angle_mode)
   if not b.get('ok'):return{'ok':False,'error':b.get('error',name+' failed')}
   return{'ok':True,'exact':b['answer_str'],'approx':_fmt_num(b['value'],6)if b.get('value')is not None else None,'spec2d':b['answer_2d'],'steps_res':b}
  return _fn
 for c in('dot','cross','norm','proj','angle','grad','line2p','lines','plane','tanline','arclen','curvature','dblint'):
  try:b.register_pack_cmd(c,_wrap(c))
  except Exception:pass
_register_cmds()

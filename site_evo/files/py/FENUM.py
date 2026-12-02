import math;_b=math.pi;_E=math.e;_d=("sin","cos","tan","csc","sec","cot","asin","acos","atan","arcsin","arccos","arctan","sinh","cosh","tanh","ln","log","log10","sqrt","cbrt","abs","exp","floor","ceil","sign",);_a=(("\u2212","-"),("\u00d7","*"),("\u00b7","*"),("\u00f7","/"),("\u03c0"," pi "),("\u03b8"," theta "),("\u221a"," sqrt"),("\u221e"," oo "),("\u00b2","^2"),("\u00b3","^3"),("\u2074","^4"),("\u2075","^5"),("\u2076","^6"),("\u2077","^7"),("\u2078","^8"),("\u2079","^9"),)
def _c(s):
 for a,b in _a:
  if a in s:s=s.replace(a,b)
 s=s.replace("**","^");e,i,n=[],0,len(s)
 while i<n:
  c=s[i]
  if c<=" ":i+=1
  elif c.isdigit()or(c=="." and i+1<n and s[i+1].isdigit()):
   j=i+1
   while j<n and(s[j].isdigit()or s[j]=="."):j+=1
   if j<n and s[j]in "eE":
    k=j+1
    if k<n and s[k]in "+-":k+=1
    if k<n and s[k].isdigit():
     j=k+1
     while j<n and s[j].isdigit():j+=1
   e.append((0,float(s[i:j])));i=j
  elif c.isalpha()or c=="_":
   j=i+1
   while j<n and(s[j].isalnum()or s[j]=="_"):j+=1
   e.append((1,s[i:j]));i=j
  elif c in "+-*/^(),":e.append((2,c));i+=1
  else:return None
 d=[];m=len(e)
 for k in range(m):
  l=e[k];d.append(l)
  if k+1<m:
   f,o=l;g,h=e[k+1]
   if((f==0 and(g==1 or h=="("))or(f==2 and o==")" and(g in(0,1)or h=="("))or(f==1 and o.lower()not in _d and(g in(0,1)or h=="("))):d.append((2,"*"))
 return d
def compile_float(expr_str):
 if not expr_str:return None
 ts=_c(str(expr_str))
 if not ts:return None
 L=len(ts);pos=[0];code=[]
 def pk():return ts[pos[0]]if pos[0]<L else(-1,None)
 def eat(v=None):
  a=pk()
  if v is not None and a!=(2,v):raise ValueError()
  pos[0]+=1;return a
 def pa():
  pm()
  while pk()[0]==2 and pk()[1]in "+-":a=eat()[1];pm();code.append((2,a))
 def pm():
  pu()
  while pk()[0]==2 and pk()[1]in "*/":a=eat()[1];pu();code.append((2,a))
 def pu():
  a=pk()
  if a==(2,"-"):eat();pu();code.append((2,"neg"))
  elif a==(2,"+"):eat();pu()
  else:pp()
 def pp():
  pat()
  if pk()==(2,"^"):eat();pu();code.append((2,"^"))
 def pat():
  t,v=pk()
  if t==0:eat();code.append((0,v));return
  if t==1:
   eat();a=v.lower()
   if pk()==(2,"("):
    if a not in _d:raise ValueError()
    eat("(");pa();b=1
    while pk()==(2,","):eat(",");pa();b+=1
    eat(")")
    if b==2 and a=="log":code.append((2,"log2a"))
    elif b==1:code.append((2,a))
    else:raise ValueError()
    return
   if a=="pi":code.append((0,_b))
   elif a=="e":code.append((0,_E))
   else:code.append((1,v))
   return
  if(t,v)==(2,"("):eat("(");pa();eat(")");return
  raise ValueError()
 try:
  pa()
  if pos[0]!=L:return None
  return tuple(code)
 except Exception:return None
def eval_float(compiled_or_str,var_map=None,env=None,angle_mode="rad",_seen=None):
 if compiled_or_str is None:return None
 if isinstance(compiled_or_str,str):e=compile_float(compiled_or_str)
 elif isinstance(compiled_or_str,tuple):e=compiled_or_str
 else:return None
 if not e:return None
 h=angle_mode=="deg";f=(_b/180.0)if h else 1.0;g=(180.0/_b)if h else 1.0;d=[]
 try:
  for i,c in e:
   if i==0:d.append(c)
   elif i==1:
    if var_map and c in var_map:
     v=var_map[c]
     if v is None:return None
     d.append(float(v))
    elif env and c in env:
     j=env[c]
     if isinstance(j,(int,float)):d.append(float(j))
     elif isinstance(j,str):
      k=_seen or set()
      if c in k or len(k)>=4:return None
      l=eval_float(j,var_map,env,angle_mode,k|{c})
      if l is None:return None
      d.append(l)
     else:return None
    else:return None
   else:
    if c=="+":b=d.pop();d[-1]+=b
    elif c=="-":b=d.pop();d[-1]-=b
    elif c=="*":b=d.pop();d[-1]*=b
    elif c=="/":b=d.pop();d[-1]/=b
    elif c=="^":
     b=d.pop();a=d[-1]
     if a<0.0:
      m=round(b)
      if abs(b-m)<1e-12:d[-1]=a**int(m)
      else:return None
     else:d[-1]=a**b
    elif c=="neg":d[-1]=-d[-1]
    elif c=="log2a":b=d.pop();d[-1]=math.log(d[-1])/math.log(b)
    else:
     u=d[-1]
     if c=="sin":r=math.sin(u*f)
     elif c=="cos":r=math.cos(u*f)
     elif c=="tan":r=math.tan(u*f)
     elif c=="csc":r=1.0/math.sin(u*f)
     elif c=="sec":r=1.0/math.cos(u*f)
     elif c=="cot":r=math.cos(u*f)/math.sin(u*f)
     elif c in("asin","arcsin"):r=math.asin(u)*g
     elif c in("acos","arccos"):r=math.acos(u)*g
     elif c in("atan","arctan"):r=math.atan(u)*g
     elif c=="sinh":r=math.sinh(u)
     elif c=="cosh":r=math.cosh(u)
     elif c=="tanh":r=math.tanh(u)
     elif c=="ln":r=math.log(u)
     elif c in("log","log10"):r=math.log10(u)
     elif c=="sqrt":r=math.sqrt(u)
     elif c=="cbrt":r=-((-u)**(1.0/3.0))if u<0.0 else(u**(1.0/3.0))
     elif c=="abs":r=abs(u)
     elif c=="exp":r=math.exp(u)
     elif c=="floor":r=float(math.floor(u))
     elif c=="ceil":r=float(math.ceil(u))
     elif c=="sign":r=1.0 if u>0.0 else(-1.0 if u<0.0 else 0.0)
     else:return None
     d[-1]=r
  if len(d)!=1:return None
  r=d[0]
  if isinstance(r,complex):return None
  r=float(r);return None if(math.isnan(r)or math.isinf(r))else r
 except Exception:return None

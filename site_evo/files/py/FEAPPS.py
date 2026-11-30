import gc;import math;import sys;import feui;W=320;H=240;HDR_H=16;SK_Y=222;_PACK_MODS={"series":"fepksr","vectors":"fepkvc","diffeq":"fepkde","stats":"fepkst"};_j={}
def _f(k):
 a=_PACK_MODS.get(k)
 if not a:return False
 if a in sys.modules:return sys.modules[a]is not None
 if k in _j:return _j[k]
 try:
  __import__(a);b=True
  if a in sys.modules:del sys.modules[a];gc.collect()
 except Exception:b=False
 _j[k]=b;return b
def _get_fepkst():
 if "fepkst" in sys.modules:return sys.modules["fepkst"]
 try:import fepkst;return fepkst
 except Exception:return None
def _p(b):
 if isinstance(b,dict):return b.get("w",0),b.get("h",14),b.get("ascent",10),b.get("descent",4)
 return getattr(b,"w",0),getattr(b,"h",14),getattr(b,"ascent",10),getattr(b,"descent",4)
def _safe_spec2d(x):
 if isinstance(x,tuple)and x:return x
 s=str(x or "")
 if not s:return("sym","")
 try:
  import feparse;a=feparse.to_2d(feparse.parse_expr(s))
  if a:return a
 except Exception:pass
 return("sym",s)
def _fit_layout_2d(spec,max_w,pref="md",max_h=80):return feui.fit_layout_2d(spec,max_w,pref,max_h)
def _draw_spec2d_top(spec,x,y,max_w,fg,th,pref_size="md",align="left",max_h=80):return feui.draw_spec2d_top(spec,x,y,max_w,fg,th,pref_size,align,max_h)
def _wrap_text(txt,max_w,sz="sm"):return feui.wrap_text(txt,max_w,sz)
def _fmt_short(v,sig=5):
 if v is None:return "none"
 try:
  if math.isnan(v)or math.isinf(v):return "undef"
 except Exception:return str(v)
 if abs(v)<1e-11:return "0"
 a=abs(v)
 if a>=1e6 or a<1e-4:return("{0:."+str(max(1,sig-1))+"e}").format(v).replace("e+0","e").replace("e+","e").replace("e-0","e-")
 b=max(0,min(5,sig-1-int(math.floor(math.log10(a)))));s=("{0:."+str(b)+"f}").format(v)
 if "." in s:s=s.rstrip("0").rstrip(".")
 return "0" if s=="-0" else s
def _k2ch(k):
 if len(k)==1 and 32<=ord(k)<127:return k
 return{"neg":"-","var_x":"x","lparen":"(","rparen":")","comma":","}.get(k,"")
def _draw_pack_missing(hdr,feature,th):
 feui.draw_chrome_header(hdr,"Pack Missing",th);feui.fill_rrect(16,58,W-32,98,7,th["card_bg"]);feui.draw_rrect(16,58,W-32,98,7,th["border"]);feui.draw_text(28,70,"Pack not installed",th["error"],"md",bold=True);y=92
 for a in _wrap_text(feature+" requires the Stats, Probability & Analyze pack (FEPKST).",W-56,"sm"):feui.draw_text(28,y,a,th["fg"],"sm");y+=13
 feui.draw_text(28,136,"Install FEPKST via FlowEvo Installer",th["muted"],"sm");feui.draw_softkeys(["","","","","back"],-1,th)
_i="integrate|integrate(f,x,[a,b])|calculus|Antiderivative or definite integral|integrate(x*sin(x),x)\ndiff|diff(f,x,[n])|calculus|Derivative of f with respect to x|diff(sin(x^2),x)\nlimit|limit(f,x,a,[dir])|calculus|Limit of f as x approaches a|limit(sin(x)/x,x,0)\nsum|sum(f,n,a,b)|calculus|Finite or infinite summation|sum(1/n^2,n,1,oo)\ntaylor|taylor(f,x,a,n)|calculus|Taylor polynomial around x=a|taylor(sin(x),x,0,5)\nseries|series(f,x,a,n)|calculus|Power series with O(x^n)|series(e^x,x,0,4)\nriemann|riemann(f,x,a,b,n)|calculus|Riemann sum approximation|riemann(x^2,x,0,1,4)\nimplicitdiff|implicitdiff(eq,x,y)|calculus|Implicit derivative dy/dx|implicitdiff(x^2+y^2=1,x,y)\nanalyze|analyze(f)|calculus|Domain, intercepts, asymptotes, extrema|analyze((x^2-1)/(x-2))\narea|area(f,g,a,b)|calculus|Area between y=f and y=g|area(x+2,x^2)\nvolume|volume(f,g,a,b)|calculus|Volume of revolution|volume(x,x^2,0,1)\narclength|arclength(f,a,b)|calculus|Arc length of y=f on [a,b]|arclength(x^(3/2),0,4)\nsurfacearea|surfacearea(f,a,b)|calculus|Surface area of revolution|surfacearea(sqrt(x),0,1)\naverage|average(f,a,b)|calculus|Average value of f on [a,b]|average(x^2,0,3)\ndesolve|desolve(y'=f,x,y)|calculus|Solve differential equation|desolve(y''+4*y=0,x,y)\nconverges|converges(a_n,n)|calculus|Series convergence test|converges(1/n^2,n)\nioc|ioc(a_n,n,x)|calculus|Interval & radius of convergence|ioc(x^n/n,n,x)\nfactor|factor(expr)|algebra|Factor polynomial completely|factor(x^3-x)\nexpand|expand(expr)|algebra|Expand products and powers|expand((x+1)^3)\nsimplify|simplify(expr)|algebra|Simplify expression|simplify((x^2-1)/(x-1))\nsolve|solve(eq,x)|algebra|Solve equation, system, or ineq|solve(x^2-5*x+6=0,x)\ncsolve|csolve(eq,x)|algebra|Solve over complex numbers C|csolve(x^2+9=0,x)\npartfrac|partfrac(expr,x)|algebra|Partial fraction decomposition|partfrac(1/(x^2-1),x)\nquo|quo(p,q,x)|algebra|Polynomial division quotient|quo(x^3-1,x-1,x)\nrem|rem(p,q,x)|algebra|Polynomial division remainder|rem(x^3+2,x-1,x)\nsubst|subst(expr,x=a)|algebra|Substitute value for variable|subst(x^2+1,x=3)\nabs|abs(x)|algebra|Absolute value or vector norm|abs(-5)\nsqrt|sqrt(x)|algebra|Square root|sqrt(12)\nsurd|surd(x,n)|algebra|Real nth root of x|surd(27,3)\nln|ln(x)|algebra|Natural logarithm base e|ln(e^3)\nlog|log(x,[b])|algebra|Logarithm base 10 or base b|log(8,4)\nlogb|logb(x,b)|algebra|Logarithm with custom base b|logb(8,2)\nexp|exp(x)|algebra|Exponential e^x|exp(0)\nsin|sin(x)|trig|Sine of x|sin(pi/6)\ncos|cos(x)|trig|Cosine of x|cos(pi/3)\ntan|tan(x)|trig|Tangent of x|tan(pi/4)\narcsin|arcsin(x)|trig|Inverse sine|arcsin(1/2)\narccos|arccos(x)|trig|Inverse cosine|arccos(0.5)\narctan|arctan(x)|trig|Inverse tangent|arctan(1)\ncsc|csc(x)|trig|Cosecant 1/sin(x)|csc(pi/6)\nsec|sec(x)|trig|Secant 1/cos(x)|sec(pi/3)\ncot|cot(x)|trig|Cotangent 1/tan(x)|cot(pi/4)\nsinh|sinh(x)|trig|Hyperbolic sine|sinh(0)\ncosh|cosh(x)|trig|Hyperbolic cosine|cosh(0)\ntanh|tanh(x)|trig|Hyperbolic tangent|tanh(0)\ndot|dot(u,v)|numbers|Vector dot product|dot([1,2,3],[4,5,6])\ncross|cross(u,v)|numbers|3D vector cross product|cross([1,0,0],[0,1,0])\nproj|proj(u,v)|numbers|Projection of u onto v|proj([3,4],[1,0])\ngrad|grad(f,[x,y])|calculus|Gradient vector of f|grad(x^2*y,[x,y])\ngcd|gcd(a,b)|numbers|Greatest common divisor|gcd(24,36)\nlcm|lcm(a,b)|numbers|Least common multiple|lcm(12,18)\ndet|det(A)|numbers|Matrix determinant|det([[1,2],[3,4]])\nre|re(z)|numbers|Real part of complex number|re(3+4*i)\nim|im(z)|numbers|Imaginary part of complex number|im(3+4*i)\nconj|conj(z)|numbers|Complex conjugate|conj(2+3*i)\nmean|mean(L)|numbers|Arithmetic mean of list|mean([2,4,6,8])\nmedian|median(L)|numbers|Median of list|median([1,3,7,9])\nstddev|stddev(L)|numbers|Sample standard deviation|stddev([2,4,5,7])\ngraph|graph(f)|calculus|Interactive 320x240 graph|graph(x^3-3*x)\nplotpolar|plotpolar(r,theta)|calculus|Polar curve r(theta)|plotpolar(2*cos(2*theta),theta)\nplotparam|plotparam([x,y],t)|calculus|Parametric curve|plotparam([3*cos(t),2*sin(t)],t)\nplotfield|plotfield(f,x,y)|calculus|ODE slope field y'=f(x,y)|plotfield(x-y,x,y)\n"
def _n():
 p=0;n=len(_i)
 while p<n:
  e=_i.find("\n",p)
  if e<0:e=n
  if e>p:yield tuple(_i[p:e].split("|"))
  p=e+1
def lookup_hint(text):
 s=str(text or "").strip()
 if not s:return None
 d,a=0,None
 for j in range(len(s)-1,-1,-1):
  c=s[j]
  if c==")":d+=1
  elif c=="(":
   if d>0:d-=1
   else:
    k=j-1
    while k>=0 and(s[k].isalnum()or s[k]=="_"):k-=1
    a=s[k+1:j].lower();break
 if not a:
  k=len(s)-1
  while k>=0 and(s[k].isalnum()or s[k]=="_"):k-=1
  a=s[k+1:].lower()
 if not a or len(a)<2:return None
 for b,f,_,e,g in _n():
  if b==a or b.startswith(a):return f+" - "+e+" ("+g+")"
 return None
class PopoverMenu:
 def __init__(a,app,menu_id):a.app=app;a.menu_id=menu_id;a.sel=0;a.scroll=0;a.kind="list";a.cols=1;a.wide_last=False;a.items=[];a._build()
 def _build(a):
  m=a.menu_id;b=("box","",None,False)
  if m=="f1":a.items=[("Factor","factor(x)",("wrap","factor")),("Expand","expand(x)",("wrap","expand")),("Solve","solve(eq,x)",("wrap_x","solve")),("Complex Solve","csolve(eq,x)",("wrap_x","csolve")),("System 2x2","2 eqs [x,y]",("insert","solve([,],[x,y])")),("Inequality","solve(ineq,x)",("wrap_x","solve")),("Partial Frac","partfrac(f,x)",("wrap_x","partfrac")),("Poly Div","quo(p,q,x)",("insert","quo(,,x)")),("Simplify","simplify(x)",("wrap","simplify"))]
  elif m=="f2":
   a.kind,a.cols,a.wide_last="cards",3,True;c=[("Analyze f(x)",("sym","f(x)"),("analyze_or_wrap","analyze"))]
   if _f("diffeq"):c.append(("Diff. eq.",("sym","y'=f"),("insert","desolve(y'=,x,y)")))
   else:c.append(("Implicit dy/dx",("frac",("sym","dy"),("sym","dx")),("insert","implicitdiff(,x,y)")))
   if _f("series"):c.append(("Series test",("sum",("sym","a_n"),("sym","n"),("num","1"),("sym","\u221e")),("insert","converges(,n)")))
   elif _f("vectors"):c.append(("Vectors",("sym","u\u00d7v"),("insert","cross([,,],[,,])")))
   else:c.append(("Limit n\u2192\u221e",("lim",b,("sym","n"),("sym","\u221e"),None),("insert","limit(,n,oo)")))
   a.items=[("Derivative",("deriv",b,("sym","x"),1),("tpl","deriv")),("Antideriv.",("int",b,("sym","x"),None,None),("tpl","int")),("Def. int.",("int",b,("sym","x"),("sym","a"),("sym","b")),("tpl","defint")),("Limit",("lim",b,("sym","x"),("sym","a"),None),("tpl","limit")),("Sum",("sum",b,("sym","n"),("num","1"),("sym","\u221e")),("tpl","sum")),("Taylor",("sym","taylor"),("insert","taylor(,x,0,5)"))]+c+[("0: Applications...","area, volume, arc length, avg",("screen","apps_chooser"))]
  elif m=="f3":a.kind,a.cols,a.wide_last="grid",3,True;fns=("sin","cos","tan","arcsin","arccos","arctan","csc","sec","cot","sinh","cosh","tanh");a.items=[(f,None,("wrap_or_fn",f))for f in fns]+[("0: Trig identities","simplify trig expression",("wrap","simplify"))]
  elif m=="f4":a.kind,a.cols="grid",4;syms=(("\u03c0","pi"),("e","e"),("i","i"),("\u221e","oo"),("\u221a","tpl:sqrt"),("\u03b8","theta"),("\u2264","<="),("\u2265",">="),("\u2260","!="),("\u2192","->"),("y\u2032","y'"),("y\u2033","y''"),("log_b","tpl:logb"),("|x|","tpl:abs"),("=","="),("^","^"),);a.items=[(d,None,("tpl",v[4:])if v.startswith("tpl:")else("sym",v))for d,v in syms]
  elif m=="f5":a.items=[("Graph","line or ans",("screen","graph")),("Themes","9 palettes",("screen","themes")),("Statistics","data, fits",("screen","stats")),("Probability","dist, tests",("screen","prob")),("Analyze","f(x) study",("screen","analyze")),("All commands","search",("screen","catalog")),("Packs","pack status",("screen","packs")),("Clear History","",("cmd","clear_history")),("Quit","2nd mode",("cmd","quit"))]
  elif m=="math":a.kind,a.cols,a.wide_last="cards",3,True;a.items=[("Fraction",("frac",b,b),("tpl","frac")),("Square root",("sqrt",b,None),("tpl","sqrt")),("nth root",("sqrt",b,("sym","n")),("tpl","nthroot")),("Integral",("int",b,("sym","x"),None,None),("tpl","int")),("Def. int.",("int",b,("sym","x"),("sym","a"),("sym","b")),("tpl","defint")),("Derivative",("deriv",b,("sym","x"),1),("tpl","deriv")),("Limit",("lim",b,("sym","x"),("sym","a"),None),("tpl","limit")),("Sum",("sum",b,("sym","n"),("num","1"),("sym","\u221e")),("tpl","sum")),("Abs |x|",("abs",b),("tpl","abs")),("0: log_b(x)","logarithm with any base",("tpl","logb"))]
 def step_key(a,key):
  if key in("clear","esc","quit"):return("close",None)
  if key in("f1","f2","f3","f4","f5","math"):return("close",None)if key==a.menu_id else("switch_menu",key)
  n=len(a.items)
  if not n:return("close",None)
  if key=="0" and a.wide_last:return("pick",a.items[-1][2])
  if key in("1","2","3","4","5","6","7","8","9"):
   i=int(key)-1
   if i<n:return("pick",a.items[i][2])
  if key=="enter":return("pick",a.items[a.sel][2])
  if a.kind=="list":
   if key=="up":a.sel=(a.sel-1)%n
   elif key=="down":a.sel=(a.sel+1)%n
  else:
   b=n-1 if a.wide_last else n
   if key=="left" and not(a.wide_last and a.sel==n-1):a.sel=(a.sel-1)%b
   elif key=="right" and not(a.wide_last and a.sel==n-1):a.sel=(a.sel+1)%b
   elif key=="down":
    if a.wide_last and a.sel==n-1:a.sel=0
    elif a.sel+a.cols<b:a.sel+=a.cols
    else:a.sel=(n-1)if a.wide_last else(a.sel%a.cols)
   elif key=="up":
    if a.wide_last and a.sel==n-1:a.sel=max(0,b-a.cols)
    elif a.sel>=a.cols:a.sel-=a.cols
    else:a.sel=(n-1)if a.wide_last else min(b-1,((b-1)//a.cols)*a.cols+(a.sel%a.cols))
  return None
 def render_over(a):
  b=a.app.theme;v={"f1":0,"f2":1,"f3":2,"f4":3,"f5":4,"math":2}.get(a.menu_id,0)
  if a.kind=="list":
   o=min(9,len(a.items))
   if a.sel<a.scroll:a.scroll=a.sel
   elif a.sel>=a.scroll+o:a.scroll=a.sel-o+1
   F,e=19,214;m=24+o*F+6;d=4 if a.menu_id=="f1" else(W-e-4);l=SK_Y-m-2;feui.fill_rrect(d+2,l+2,e,m,6,b.get("shadow",b["border"]));feui.fill_rrect(d,l,e,m,6,b["card_bg"]);feui.draw_rrect(d,l,e,m,6,b["border"]);feui.draw_text(d+8,l+5,"Algebra" if a.menu_id=="f1" else "More",b["muted"],"sm",bold=True);feui.fill_rect(d+6,l+18,e-12,1,b["border"])
   for i in range(o):
    G=a.scroll+i;h,y,_=a.items[G];B=l+22+i*F;j=(G==a.sel)
    if j:feui.fill_rrect(d+5,B,e-10,F-1,4,b["sel_bg"])
    w,K=(b["sel_fg"],b["sel_fg"])if j else(b["fg"],b["muted"]);feui.draw_text(d+10,B+5,str(G+1),w if j else b["accent"],"sm",bold=True);feui.draw_text(d+22,B+4,h,w,"md",bold=j)
    if y:feui.draw_text(d+e-9,B+5,y,K,"sm",align="right")
   return
  n=len(a.items);I=n-1 if a.wide_last else n;f=(I+a.cols-1)//a.cols;p=100 if a.cols==3 else 74;C=28 if a.wide_last else 0;q=50 if a.kind=="cards" else 34
  if f*q+C+12>SK_Y-HDR_H-4:q=(SK_Y-HDR_H-16-C)//max(1,f)
  e,m=a.cols*p+12,f*q+C+12;d=(W-e)//2 if a.menu_id=="math" else max(3,min(W-e-3,v*64+32-e//2));l=HDR_H+(SK_Y-HDR_H-m)//2 if a.menu_id=="math" else SK_Y-m-2;feui.fill_rrect(d+2,l+2,e,m,6,b.get("shadow",b["border"]));feui.fill_rrect(d,l,e,m,6,b["card_bg"]);feui.draw_rrect(d,l,e,m,6,b["border"])
  for k in range(I):
   h,x,_=a.items[k];z,A=d+6+(k%a.cols)*p,l+6+(k//a.cols)*q;j=(k==a.sel);H=b["sel_bg"]if j else b.get("tile_bg",b["bg"]);w=b["sel_fg"]if j else b["fg"];r=b["sel_fg"]if j else b["muted"];feui.fill_rrect(z+2,A+2,p-4,q-4,5,H)
   if a.kind=="cards":
    if x:g=q-15;feui.set_clip(z+3,A+2,p-6,g);c="xs" if(isinstance(x,tuple)and x and x[0]=="sum")else "sm";_,_,_,s=_fit_layout_2d(x,p-8,c,g);t=A+2+max(0,(g-s)//2);_draw_spec2d_top(x,z+4,t,p-8,w,b,c,"center",g);feui.clear_clip()
    feui.draw_text(z+p//2,A+q-12,h,r,"sm",align="center")
   else:feui.draw_text(z+p//2,A+(q-feui.line_height("md"))//2,h,w,"md",bold=j,align="center")
  if a.wide_last:
   h,u,_=a.items[-1];D,E,J=d+8,l+6+f*q+2,a.cols*p-4;j=(a.sel==n-1);H=b["sel_bg"]if j else b["accent_bg"];w=b["sel_fg"]if j else b["fg"];r=b["sel_fg"]if j else b["muted"];feui.fill_rrect(D,E,J,C-4,5,H);feui.draw_text(D+8,E+3,h,w,"md",bold=True)
   if u:feui.draw_text(D+8,E+15,str(u)[:44],r,"sm")
   feui.draw_text(D+J-12,E+6,">",r,"md",bold=True)
class HistoryScreen:
 def __init__(a,app):a.app=app;a.sel=max(0,len(app.history)-1);a.paste_ans=False;a.scroll=max(0,a.sel-2)
 def step_key(a,key):
  if key in("clear","esc","quit","f5"):return("back",None)
  n=len(a.app.history)
  if not n:return("back",None)if key in("enter","down")else None
  if key=="up" and a.sel>0:a.sel-=1
  elif key=="down":
   if a.sel<n-1:a.sel+=1
   else:return("back",None)
  elif key=="left":a.paste_ans=False
  elif key=="right":a.paste_ans=True
  elif key=="enter":e=a.app.history[a.sel];return("paste",e["exact"]if(a.paste_ans and e.get("exact"))else e["in_str"])
  return None
 def render(a):
  b=a.app.theme;feui.clear(b["bg"]);n=len(a.app.history);feui.draw_chrome_header("HISTORY  "+(str(a.sel+1)+" / "+str(n)if n else "empty"),"FlowEvo",b)
  if not n:feui.draw_text(W//2,104,"No calculations yet",b["muted"],"md",align="center");feui.draw_softkeys(["","","","","back"],-1,b);feui.flush();return
  if a.sel<a.scroll:a.scroll=a.sel
  elif a.sel>=a.scroll+3:a.scroll=a.sel-2
  y=HDR_H+6
  for i in range(a.scroll,min(n,a.scroll+3)):
   e=a.app.history[i];c=(i==a.sel)
   if c:feui.fill_rrect(6,y,W-12,56,6,b["accent_bg"]);feui.draw_rrect(6,y,W-12,56,6,b["accent"])
   else:feui.draw_line(10,y+56,W-10,y+56,b["border"])
   f=b["accent"]if(c and not a.paste_ans)else b["muted"];g=b["accent"]if(c and a.paste_ans)else b["fg"];_draw_spec2d_top(e.get("in_spec")or _safe_spec2d(e["in_str"]),12,y+4,W-26,f,b,"sm","left",20);_draw_spec2d_top(e.get("spec2d")or _safe_spec2d(e.get("exact","")),12,y+26,W-26,g,b,"md","right",26);y+=60
  d=SK_Y-17;feui.draw_line(8,d-3,W-8,d-3,b["border"]);feui.draw_text(10,d,"enter: paste "+("[answer]" if a.paste_ans else "[input]")+"   \u25c0 in  \u25b6 ans",b["muted"],"sm");feui.draw_softkeys(["","","","","back"],-1,b);feui.flush()
class CatalogScreen:
 TABS=("all","algebra","calculus","trig","numbers")
 def __init__(a,app):a.app=app;a.query="";a.tab_idx=0;a.sel=0;a.scroll=0;a.matches=[];a._refilter()
 def _refilter(a):
  q,b=a.query.lower().strip(),a.TABS[a.tab_idx];c,d,f=[],[],[]
  for e in _n():
   if b!="all" and e[2]!=b:continue
   if not q or e[0].startswith(q):c.append(e)
   elif q in e[0]:d.append(e)
   elif q in e[3].lower()or q in e[1].lower():f.append(e)
  a.matches=c+d+f;a.sel=min(a.sel,max(0,len(a.matches)-1));a.scroll=0
 def step_key(a,key):
  if key in("esc","quit"):return("back",None)
  if key=="clear":
   if a.query:a.query="";a._refilter();return None
   return("back",None)
  if key in("f1","f2","f3","f4","f5"):a.tab_idx,a.sel=int(key[1])-1,0;a._refilter();return None
  if key=="up" and a.matches:a.sel=(a.sel-1)%len(a.matches)
  elif key=="down" and a.matches:a.sel=(a.sel+1)%len(a.matches)
  elif key in("del","backspace")and a.query:a.query=a.query[:-1];a._refilter()
  elif key=="enter":return("insert",a.matches[a.sel][0]+"(")if a.matches else("back",None)
  else:
   b=_k2ch(key)
   if b and b.isalnum()and len(a.query)<16:a.query+=b.lower();a.sel=0;a._refilter()
  return None
 def render(a):
  b=a.app.theme;feui.clear(b["bg"]);feui.draw_chrome_header("COMMANDS","FlowEvo",b);d=HDR_H+3;feui.fill_rrect(6,d,W-12,20,6,b["card_bg"]);feui.draw_rrect(6,d,W-12,20,6,b["accent"]);feui.draw_icon("search",11,d+5,b["muted"]);feui.draw_text(25,d+4,a.query or "type to search...",b["fg"]if a.query else b["muted"],"md")
  if a.query:feui.fill_rect(26+feui.text_width(a.query,"md"),d+3,2,13,b["accent"])
  feui.draw_text(W-12,d+5,str(len(a.matches))+" matches",b["muted"],"sm",align="right");k,j,c=d+24,18,7
  if a.sel<a.scroll:a.scroll=a.sel
  elif a.sel>=a.scroll+c:a.scroll=a.sel-c+1
  for i in range(c):
   e=a.scroll+i
   if e>=len(a.matches):break
   n,f,_,g,_=a.matches[e];l=k+i*j;m=(e==a.sel)
   if m:feui.fill_rrect(6,l,W-14,j-1,4,b["sel_bg"])
   o,p=(b["sel_fg"],b["sel_fg"])if m else(b["fg"],b["muted"]);feui.draw_text(10,l+3,n,o,"md",bold=True,max_w=84);feui.draw_text(98,l+4,g,p,"sm",max_w=W-110)
  feui.draw_scrollbar(W-5,k,c*j,a.scroll,c,len(a.matches),b);h=k+c*j+3;feui.draw_line(6,h,W-6,h,b["border"])
  if a.matches:_,f,_,_,q=a.matches[a.sel];feui.draw_text(8,h+3,f,b["fg"],"sm",bold=True,max_w=230);feui.draw_text(W-8,h+3,"enter insert",b["accent"],"sm",align="right");_draw_spec2d_top(_safe_spec2d(q),8,h+16,W-16,b["muted"],b,"sm","left",24)
  feui.draw_softkeys(a.TABS,a.tab_idx,b);feui.flush()
class ThemesScreen:
 def __init__(a,app):a.app=app;a.orig=app.theme_name;a.names=list(feui.THEME_NAMES);a.sel=a.names.index(a.orig)if a.orig in a.names else 0
 def step_key(a,key):
  n=len(a.names)
  if key in("clear","esc","quit","f5"):a.app.set_theme(a.orig);return("back",None)
  if key=="enter":a.app.set_theme(a.names[a.sel]);return("back",None)
  if key in("1","2","3","4","5","6","7","8","9"):
   i=int(key)-1
   if i<n:a.sel=i;a.app.set_theme(a.names[i]);return("back",None)
  b=a.sel
  if key=="left":a.sel=a.sel-1 if(a.sel%3)else a.sel+2
  elif key=="right":a.sel=a.sel+1 if(a.sel%3<2)else a.sel-2
  elif key=="up":a.sel=a.sel-3 if a.sel>=3 else a.sel+6
  elif key=="down":a.sel=a.sel+3 if a.sel<6 else a.sel-6
  a.sel=min(a.sel,n-1)
  if a.sel!=b:a.app.set_theme(a.names[a.sel])
  return None
 def render(c):
  d=c.app.theme;feui.clear(d["bg"]);feui.draw_chrome_header("THEMES  "+c.app.theme_name.upper(),"FlowEvo",d);e,b=98,54;f,g=3*e+12,3*b+12;h,i=(W-f)//2,HDR_H+(SK_Y-HDR_H-g)//2;feui.fill_rrect(h,i,f,g,7,d["card_bg"]);feui.draw_rrect(h,i,f,g,7,d["border"])
  for k,l in enumerate(c.names[:9]):
   a=feui.THEMES[l];x,y=h+6+(k%3)*e,i+6+(k//3)*b;m=(k==c.sel);feui.fill_rrect(x+3,y+3,e-6,b-6,6,a["bg"]);feui.draw_rrect(x+3,y+3,e-6,b-6,6,d["accent"]if m else a["border"])
   if m:feui.draw_rrect(x+2,y+2,e-4,b-4,7,d["accent"])
   feui.draw_text(x+11,y+11,l,a["fg"],"md",bold=True)
   for j,n in enumerate((a["accent"],a["error"],a.get("curve4",a.get("curve3",a["ok"])),a["ok"])):feui.draw_circle(x+15+j*13,y+35,4,n,fill=True)
  feui.draw_softkeys(["","","","","back"],4,d);feui.flush()
class ModeScreen:
 def __init__(a,app,start_sub=None):a.app=app;a.sel=0;a.sub=start_sub
 def step_key(a,key):
  if a.sub is not None:
   if key in("clear","esc","enter","f5","mode"):
    if a.sub=="packs_direct":return("back",None)
    a.sub=None
   return None
  if key in("clear","esc","mode","f5"):return("back",None)
  if key=="quit":return("quit",None)
  if key=="up":a.sel=(a.sel-1)%6
  elif key=="down":a.sel=(a.sel+1)%6
  elif key in("1","2","3","4","5","6"):a.sel,key=int(key)-1,"enter"
  if key in("enter","left","right"):
   if a.sel==0:a.app.simplify_on=not a.app.simplify_on;a.app.save_session()
   elif a.sel==1:a.app.angle_mode="deg" if a.app.angle_mode=="rad" else "rad";a.app.save_session()
   elif key=="enter":
    if a.sel==2:a.sub="packs"
    elif a.sel==3:a.sub="shortcuts"
    elif a.sel==4:a.sub="about"
    elif a.sel==5:return("quit",None)
  return None
 def render(b):
  a=b.app.theme;feui.clear(a["bg"])
  if b.sub in("packs","packs_direct"):
   feui.draw_chrome_header("INSTALLED PACKS","FlowEvo",a);c=(("Core CAS, Steps & Graph","Core",True),("Series & sequences","FEPKSR",_f("series")),("Vectors, lines & curves","FEPKVC",_f("vectors")),("Differential equations","FEPKDE",_f("diffeq")),("Stats, prob & analyze","FEPKST",_f("stats")),);y=HDR_H+10
   for m,e,j in c:feui.fill_rrect(10,y,W-20,32,6,a["card_bg"]);feui.draw_rrect(10,y,W-20,32,6,a["border"]);feui.draw_text(18,y+5,m,a["fg"],"md",bold=True);feui.draw_text(18,y+19,"8 core .8xv modules" if e=="Core" else(e+".8xv"),a["muted"],"sm");feui.draw_text(W-18,y+10,"Installed" if j else "Not installed",a["ok"]if j else a["muted"],"sm",bold=j,align="right");y+=37
  elif b.sub=="shortcuts":
   feui.draw_chrome_header("SHORTCUTS","FlowEvo",a);c=(("F1-F5","Alg, Calc, Trig, Sym/Forms, More"),("math","2D templates (frac, root, int, log_b)"),("enter","Evaluate / Steps on answer"),("F4 ans","Cycle exact / factored / decimal"),("\u25b6 ans","What next? action row"),("\u25b2 / \u25bc","History / Live command search"),("2nd (-)","Ans (previous answer)"),("2nd ent","ENTRY (recall last input)"),("sto\u2192","Store variable (5 -> b)"),("clear","Clear line / clear answer"),)
   for i,(k,d)in enumerate(c):y=HDR_H+8+i*18;feui.draw_text(10,y,k,a["accent"],"sm",bold=True);feui.draw_text(74,y,d,a["fg"],"sm")
  elif b.sub=="about":
   feui.draw_chrome_header("ABOUT FLOWEVO","FlowEvo",a);feui.fill_rrect(14,HDR_H+14,W-28,152,7,a["card_bg"]);feui.draw_rrect(14,HDR_H+14,W-28,152,7,a["border"]);feui.draw_text(24,HDR_H+26,"FlowEvo v1.0",a["accent"],"lg",bold=True);feui.draw_text(24,HDR_H+50,"Calculus on your TI-84 Evo",a["fg"],"md");feui.draw_text(24,HDR_H+70,"Pure TI-Python rebuild of FlowCE",a["muted"],"sm");feui.draw_text(24,HDR_H+86,"No jailbreak, no wipe required.",a["muted"],"sm");feui.draw_text(24,HDR_H+106,"Theme: "+b.app.theme_name,a["fg"],"sm")
   if hasattr(gc,"mem_free"):
    try:feui.draw_text(24,HDR_H+124,"Free RAM: "+str(gc.mem_free()//1024)+" KB",a["ok"],"sm")
    except Exception:pass
   feui.draw_text(24,HDR_H+142,"320x240 ti_draw | .8xv PYCD",a["muted"],"sm")
  else:
   feui.draw_chrome_header("MODE & SETTINGS","FlowEvo",a);f=sum(1 for k in("series","vectors","diffeq","stats")if _f(k));c=(("Simplify answers","On" if b.app.simplify_on else "Off"),("Angle","Radians" if b.app.angle_mode=="rad" else "Degrees"),("Installed packs",str(f)+"/4 packs >"),("Shortcuts","key guide >"),("About FlowEvo","v1.0 Evo >"),("Quit FlowEvo",""),)
   for i,(l,g)in enumerate(c):
    y=HDR_H+10+i*28;h=(i==b.sel);feui.fill_rrect(10,y,W-20,24,6,a["sel_bg"]if h else a["card_bg"]);feui.draw_rrect(10,y,W-20,24,6,a["accent"]if h else a["border"]);feui.draw_text(18,y+6,l,a["sel_fg"]if h else a["fg"],"md",bold=h)
    if g:feui.draw_text(W-18,y+7,g,a["sel_fg"]if h else a["accent"],"sm",align="right")
  feui.draw_softkeys(["","","","","back"],-1,a);feui.flush()
def StepsScreen(*a,**k):import feappc;return feappc.StepsScreen(*a,**k)
def AppsChooserScreen(*a,**k):import feappc;return feappc.AppsChooserScreen(*a,**k)
def AppsFormScreen(*a,**k):import feappc;return feappc.AppsFormScreen(*a,**k)
def AnalyzeScreen(*a,**k):import feappc;return feappc.AnalyzeScreen(*a,**k)
def evaluate_application(*a,**k):import feappc;return feappc.evaluate_application(*a,**k)
def StatsScreen(*a,**k):import feappp;return feappp.StatsScreen(*a,**k)
def ProbScreen(*a,**k):import feappp;return feappp.ProbScreen(*a,**k)

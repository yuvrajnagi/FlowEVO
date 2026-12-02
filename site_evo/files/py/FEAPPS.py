import gc;import math;import sys;import feui;W=320;H=240;HDR_H=16;SK_Y=222;_i={"series":"fepksr","vectors":"fepkvc","diffeq":"fepkde","stats":"fepkst"};_f={}
def _c(k):
 a=_i.get(k)
 if not a:return False
 if a in sys.modules:return sys.modules[a]is not None
 if k in _f:return _f[k]
 try:
  __import__(a);b=True
  if a in sys.modules:del sys.modules[a];gc.collect()
 except Exception:b=False
 _f[k]=b;return b
def _d(x):
 if isinstance(x,tuple)and x:return x
 s=str(x or "")
 if not s:return("sym","")
 try:
  import feparse;import fefmt;a=fefmt.to_2d(feparse.parse_expr(s))
  if a:return a
 except Exception:pass
 return("sym",s)
_j=feui.fit_layout_2d;_a=feui.draw_spec2d_top;_m=feui.wrap_text;_fmt_short=feui._fmt_short;_draw_pack_missing=feui._draw_pack_missing
def _n(k):
 if len(k)==1 and 32<=ord(k)<127:return k
 return{"neg":"-","var_x":"x","lparen":"(","rparen":")","comma":","}.get(k,"")
def _draw_popup_menu(x,y,items,sel_idx,theme,title=None):import fepop;return fepop._draw_popup_menu(x,y,items,sel_idx,theme,title)
_b="integrate|integrate(f,x,[a,b])|calculus|Integral|integrate(x*sin(x),x)\ndiff|diff(f,x,[n])|calculus|Derivative|diff(sin(x^2),x)\nlimit|limit(f,x,a,[dir])|calculus|Limit|limit(sin(x)/x,x,0)\nsum|sum(f,n,a,b)|calculus|Summation|sum(1/n^2,n,1,oo)\ntaylor|taylor(f,x,a,n)|calculus|Taylor poly|taylor(sin(x),x,0,5)\nseries|series(f,x,a,n)|calculus|Power series|series(e^x,x,0,4)\nriemann|riemann(f,x,a,b,n)|calculus|Riemann sum|riemann(x^2,x,0,1,4)\nimplicitdiff|implicitdiff(eq,x,y)|calculus|Implicit dy/dx|implicitdiff(x^2+y^2=1,x,y)\nanalyze|analyze(f)|calculus|Curve study|analyze((x^2-1)/(x-2))\narea|area(f,g,a,b)|calculus|Area betw curves|area(x+2,x^2)\nvolume|volume(f,g,a,b)|calculus|Volume of rev|volume(x,x^2,0,1)\narclength|arclength(f,a,b)|calculus|Arc length|arclength(x^(3/2),0,4)\nsurfacearea|surfacearea(f,a,b)|calculus|Surface area|surfacearea(sqrt(x),0,1)\naverage|average(f,a,b)|calculus|Avg value|average(x^2,0,3)\ndesolve|desolve(y'=f,x,y)|calculus|Solve ODE|desolve(y''+4*y=0,x,y)\nconverges|converges(a_n,n)|calculus|Series test|converges(1/n^2,n)\nioc|ioc(a_n,n,x)|calculus|Interval conv|ioc(x^n/n,n,x)\nfactor|factor(expr)|algebra|Factor poly|factor(x^3-x)\nexpand|expand(expr)|algebra|Expand|expand((x+1)^3)\nsimplify|simplify(expr)|algebra|Simplify|simplify((x^2-1)/(x-1))\nsolve|solve(eq,x)|algebra|Solve eq/sys|solve(x^2-5*x+6=0,x)\ncsolve|csolve(eq,x)|algebra|Complex solve|csolve(x^2+9=0,x)\npartfrac|partfrac(expr,x)|algebra|Partial frac|partfrac(1/(x^2-1),x)\nquo|quo(p,q,x)|algebra|Poly quotient|quo(x^3-1,x-1,x)\nrem|rem(p,q,x)|algebra|Poly remainder|rem(x^3+2,x-1,x)\nsubst|subst(expr,x=a)|algebra|Substitute|subst(x^2+1,x=3)\nabs|abs(x)|algebra|Abs value|abs(-5)\nsqrt|sqrt(x)|algebra|Square root|sqrt(12)\nsurd|surd(x,n)|algebra|Real nth root|surd(27,3)\nln|ln(x)|algebra|Natural log|ln(e^3)\nlog|log(x,[b])|algebra|Log base 10/b|log(8,4)\nlogb|logb(x,b)|algebra|Log base b|logb(8,2)\nexp|exp(x)|algebra|Exp e^x|exp(0)\nsin|sin(x)|trig|Sine|sin(pi/6)\ncos|cos(x)|trig|Cosine|cos(pi/3)\ntan|tan(x)|trig|Tangent|tan(pi/4)\narcsin|arcsin(x)|trig|Inverse sin|arcsin(1/2)\narccos|arccos(x)|trig|Inverse cos|arccos(0.5)\narctan|arctan(x)|trig|Inverse tan|arctan(1)\ncsc|csc(x)|trig|Cosecant|csc(pi/6)\nsec|sec(x)|trig|Secant|sec(pi/3)\ncot|cot(x)|trig|Cotangent|cot(pi/4)\nsinh|sinh(x)|trig|Hyp sine|sinh(0)\ncosh|cosh(x)|trig|Hyp cosine|cosh(0)\ntanh|tanh(x)|trig|Hyp tan|tanh(0)\ndot|dot(u,v)|numbers|Dot product|dot([1,2,3],[4,5,6])\ncross|cross(u,v)|numbers|Cross product|cross([1,0,0],[0,1,0])\nproj|proj(u,v)|numbers|Vector proj|proj([3,4],[1,0])\ngrad|grad(f,[x,y])|calculus|Gradient|grad(x^2*y,[x,y])\ngcd|gcd(a,b)|numbers|GCD|gcd(24,36)\nlcm|lcm(a,b)|numbers|LCM|lcm(12,18)\ndet|det(A)|numbers|Matrix det|det([[1,2],[3,4]])\nre|re(z)|numbers|Real part|re(3+4*i)\nim|im(z)|numbers|Imag part|im(3+4*i)\nconj|conj(z)|numbers|Conjugate|conj(2+3*i)\nmean|mean(L)|numbers|Mean|mean([2,4,6,8])\nmedian|median(L)|numbers|Median|median([1,3,7,9])\nstddev|stddev(L)|numbers|Sample SD|stddev([2,4,5,7])\ngraph|graph(f)|calculus|Graph curve|graph(x^3-3*x)\nplotpolar|plotpolar(r,theta)|calculus|Polar curve|plotpolar(2*cos(2*theta),theta)\nplotparam|plotparam([x,y],t)|calculus|Param curve|plotparam([3*cos(t),2*sin(t)],t)\nplotfield|plotfield(f,x,y)|calculus|Slope field|plotfield(x-y,x,y)\n"
def _g():
 p=0;n=len(_b)
 while p<n:
  e=_b.find("\n",p)
  if e<0:e=n
  if e>p:yield tuple(_b[p:e].split("|"))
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
 for b,f,_,e,g in _g():
  if b==a or b.startswith(a):return f+" - "+e+" ("+g+")"
 return None
def PopoverMenu(app,menu_id):import fepop;return fepop.PopoverMenu(app,menu_id)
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
   f=b["accent"]if(c and not a.paste_ans)else b["muted"];g=b["accent"]if(c and a.paste_ans)else b["fg"];_a(e.get("in_spec")or _d(e["in_str"]),12,y+4,W-26,f,b,"sm","left",20);_a(e.get("spec2d")or _d(e.get("exact","")),12,y+26,W-26,g,b,"md","right",26);y+=60
  d=SK_Y-17;feui.draw_line(8,d-3,W-8,d-3,b["border"]);feui.draw_text(10,d,"enter: paste "+("[answer]" if a.paste_ans else "[input]")+"   \u25c0 in  \u25b6 ans",b["muted"],"sm");feui.draw_softkeys(["","","","","back"],-1,b);feui.flush()
class CatalogScreen:
 TABS=("all","algebra","calculus","trig","numbers")
 def __init__(a,app):a.app=app;a.query="";a.tab_idx=0;a.sel=0;a.scroll=0;a.matches=[];a._refilter()
 def _refilter(a):
  q,b=a.query.lower().strip(),a.TABS[a.tab_idx];c,d,f=[],[],[]
  for e in _g():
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
   b=_n(key)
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
  if a.matches:_,f,_,_,q=a.matches[a.sel];feui.draw_text(8,h+3,f,b["fg"],"sm",bold=True,max_w=230);feui.draw_text(W-8,h+3,"enter insert",b["accent"],"sm",align="right");_a(_d(q),8,h+16,W-16,b["muted"],b,"sm","left",24)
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
   feui.draw_chrome_header("INSTALLED PACKS","FlowEvo",a);c=(("Core CAS, Steps & Graph","Core",True),("Series & sequences","FEPKSR",_c("series")),("Vectors, lines & curves","FEPKVC",_c("vectors")),("Differential equations","FEPKDE",_c("diffeq")),("Stats, prob & analyze","FEPKST",_c("stats")),);y=HDR_H+10
   for m,e,j in c:feui.fill_rrect(10,y,W-20,32,6,a["card_bg"]);feui.draw_rrect(10,y,W-20,32,6,a["border"]);feui.draw_text(18,y+5,m,a["fg"],"md",bold=True);feui.draw_text(18,y+19,"32 core modules" if e=="Core" else(e+".8xpy2"),a["muted"],"sm");feui.draw_text(W-18,y+10,"Installed" if j else "Not installed",a["ok"]if j else a["muted"],"sm",bold=j,align="right");y+=37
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
   feui.draw_chrome_header("MODE & SETTINGS","FlowEvo",a);f=sum(1 for k in("series","vectors","diffeq","stats")if _c(k));c=(("Simplify answers","On" if b.app.simplify_on else "Off"),("Angle","Radians" if b.app.angle_mode=="rad" else "Degrees"),("Installed packs",str(f)+"/4 packs >"),("Shortcuts","key guide >"),("About FlowEvo","v1.0 Evo >"),("Quit FlowEvo",""),)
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

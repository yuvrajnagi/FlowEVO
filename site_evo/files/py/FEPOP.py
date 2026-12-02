import gc;import sys;import feui;W=320;HDR_H=16;SK_Y=222;_c={"series":"fepksr","vectors":"fepkvc","diffeq":"fepkde","stats":"fepkst"};_a={}
def _b(k):
 a=_c.get(k)
 if not a:return False
 if a in sys.modules:return sys.modules[a]is not None
 if k in _a:return _a[k]
 try:
  __import__(a);b=True
  if a in sys.modules:del sys.modules[a];gc.collect()
 except Exception:b=False
 _a[k]=b;return b
def _draw_pack_missing(hdr,feature,th):
 feui.draw_chrome_header(hdr,"Pack Missing",th);feui.fill_rrect(16,58,W-32,98,7,th["card_bg"]);feui.draw_rrect(16,58,W-32,98,7,th["border"]);feui.draw_text(28,70,"Pack not installed",th["error"],"md",bold=True);y=92
 for a in feui.wrap_text(feature+" requires the Stats, Prob & Analyze pack (FEPKST).",W-56,"sm"):feui.draw_text(28,y,a,th["fg"],"sm");y+=13
 feui.draw_text(28,136,"Install FEPKST via FlowEvo Installer",th["muted"],"sm");feui.draw_softkeys(["","","","","back"],-1,th)
def _draw_popup_menu(x,y,items,sel_idx,theme,title=None):
 f=feui.get_theme(theme)
 if not items:return(x,y,0,0)
 a=[]
 for n in items:
  if isinstance(n,dict):a.append((str(n.get("label","")),str(n.get("hint",""))))
  elif isinstance(n,(tuple,list)):a.append((str(n[0])if n else "",str(n[1])if(len(n)>1 and n[1]is not None)else ""))
  else:a.append((str(n),""))
 b,e,d,h=19,(18 if title else 0),8,5;q=(feui.text_width(str(title),"sm",bold=True)+20)if title else 100
 for r,g in a:
  D=feui.text_width(r,"md")+(feui.text_width(g,"sm")+14 if g else 0)+24
  if D>q:q=D
 j=min(W-16,max(124,q));c=min(len(a),max(1,(SK_Y-HDR_H-8-e-2*h)//b));v=e+c*b+2*h;k=max(4,min(W-4-j,int(x)));w=max(HDR_H+2,min(SK_Y-2-v,int(y)));s=max(0,min(sel_idx,len(a)-1));l=max(0,min(len(a)-c,s-c+1 if s>=c else 0));feui.fill_rrect(k+2,w+2,j,v,6,f.get("shadow",f["border"]));feui.fill_rrect(k,w,j,v,6,f["card_bg"]);feui.draw_rrect(k,w,j,v,6,f["border"]);u=w+h
 if title:feui.draw_text(k+d,u+2,str(title),f["muted"],"sm",bold=True,max_w=j-2*d);u+=e-3;feui.fill_rect(k+6,u,j-12,1,f["border"]);u+=3
 m=6 if len(a)>c else 0
 for i in range(c):
  o=l+i;r,g=a[o];z=u+i*b;A=(o==s)
  if A:feui.fill_rrect(k+4,z,j-8-m,b-1,4,f["sel_bg"])
  p,t=(f["sel_fg"],f["accent_bg"])if A else(f["fg"],f["muted"]);B=k+d+2
  if o<10:feui.draw_text(B,z+5,str((o+1)%10),p if A else f["accent"],"sm",bold=True);B+=11
  C=j-(B-k)-d-m
  if g:E=feui.text_width(g,"sm");feui.draw_text(k+j-d-m,z+5,g,t,"sm",align="right",max_w=C//2);C-=min(E+8,C//2+4)
  feui.draw_text(B,z+3,r,p,"md",bold=A,max_w=max(20,C))
 if len(a)>c:feui.draw_scrollbar(k+j-5,u,c*b-2,l,c,len(a),f)
 return(k,w,j,v)
class PopoverMenu:
 def __init__(a,app,menu_id):a.app=app;a.menu_id=menu_id;a.sel=0;a.scroll=0;a.kind="list";a.cols=1;a.wide_last=False;a.items=[];a._build()
 def _build(a):
  m=a.menu_id;b=("box","",None,False)
  if m=="f1":a.items=[("Factor","factor(x)",("wrap","factor")),("Expand","expand(x)",("wrap","expand")),("Solve","solve(eq,x)",("wrap_x","solve")),("Complex Solve","csolve(eq,x)",("wrap_x","csolve")),("System 2x2","2 eqs [x,y]",("insert","solve([,],[x,y])")),("Inequality","solve(ineq,x)",("wrap_x","solve")),("Partial Frac","partfrac(f,x)",("wrap_x","partfrac")),("Poly Div","quo(p,q,x)",("insert","quo(,,x)")),("Simplify","simplify(x)",("wrap","simplify"))]
  elif m=="f2":
   a.kind,a.cols,a.wide_last="cards",3,True;c=[("Analyze f(x)",("sym","f(x)"),("analyze_or_wrap","analyze"))]
   if _b("diffeq"):c.append(("Diff. eq.",("sym","y'=f"),("insert","desolve(y'=,x,y)")))
   else:c.append(("Implicit dy/dx",("frac",("sym","dy"),("sym","dx")),("insert","implicitdiff(,x,y)")))
   if _b("series"):c.append(("Series test",("sum",("sym","a_n"),("sym","n"),("num","1"),("sym","\u221e")),("insert","converges(,n)")))
   elif _b("vectors"):c.append(("Vectors",("sym","u\u00d7v"),("insert","cross([,,],[,,])")))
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
    if x:g=q-15;feui.set_clip(z+3,A+2,p-6,g);c="xs" if(isinstance(x,tuple)and x and x[0]=="sum")else "sm";_,_,_,s=feui.fit_layout_2d(x,p-8,c,g);t=A+2+max(0,(g-s)//2);feui.draw_spec2d_top(x,z+4,t,p-8,w,b,c,"center",g);feui.clear_clip()
    feui.draw_text(z+p//2,A+q-12,h,r,"sm",align="center")
   else:feui.draw_text(z+p//2,A+(q-feui.line_height("md"))//2,h,w,"md",bold=j,align="center")
  if a.wide_last:
   h,u,_=a.items[-1];D,E,J=d+8,l+6+f*q+2,a.cols*p-4;j=(a.sel==n-1);H=b["sel_bg"]if j else b["accent_bg"];w=b["sel_fg"]if j else b["fg"];r=b["sel_fg"]if j else b["muted"];feui.fill_rrect(D,E,J,C-4,5,H);feui.draw_text(D+8,E+3,h,w,"md",bold=True)
   if u:feui.draw_text(D+8,E+15,str(u)[:44],r,"sm")
   feui.draw_text(D+J-12,E+6,">",r,"md",bold=True)

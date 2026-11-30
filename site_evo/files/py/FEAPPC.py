import gc;import math;import sys;import feui;W=320;H=240;HDR_H=16;SK_Y=222
def _get_fepkst():
 if "fepkst" in sys.modules:return sys.modules["fepkst"]
 try:import fepkst;return fepkst
 except Exception:return None
def _safe_spec2d(x):
 if isinstance(x,tuple)and x:return x
 s=str(x or "")
 if not s:return("sym","")
 try:
  import feparse;a=feparse.to_2d(feparse.parse_expr(s))
  if a:return a
 except Exception:pass
 return("sym",s)
_fit_layout_2d=feui.fit_layout_2d;_draw_spec2d_top=feui.draw_spec2d_top;_wrap_text=feui.wrap_text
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
def _draw_pack_missing(hdr,feature,th):
 feui.draw_chrome_header(hdr,"Pack Missing",th);feui.fill_rrect(16,58,W-32,98,7,th["card_bg"]);feui.draw_rrect(16,58,W-32,98,7,th["border"]);feui.draw_text(28,70,"Pack not installed",th["error"],"md",bold=True);y=92
 for a in _wrap_text(feature+" requires the Stats, Probability & Analyze pack (FEPKST).",W-56,"sm"):feui.draw_text(28,y,a,th["fg"],"sm");y+=13
 feui.draw_text(28,136,"Install FEPKST via FlowEvo Installer",th["muted"],"sm");feui.draw_softkeys(["","","","","back"],-1,th)
class StepsScreen:
 def __init__(a,app,expr_str,custom_result=None):
  a.app=app;a.expr_str=expr_str;a.method_idx=0;a.cur_idx=0;a.expanded={};a.data=custom_result
  if a.data is None:a._load()
 def _load(a):
  try:
   if hasattr(a.app,"_compute_steps"):a.data=a.app._compute_steps(a.expr_str,a.method_idx)
   else:import festep;a.data=festep.explain_steps(a.expr_str,env=a.app.env,method_idx=a.method_idx,angle_mode=a.app.angle_mode)
  except MemoryError:gc.collect();a.data={"has_steps":False,"error":"Out of memory","steps":[],"methods":[]}
  except Exception as e:a.data={"has_steps":False,"error":str(e),"steps":[],"methods":[]}
  a.cur_idx=0;a.expanded={}
 def _total(a):
  if not a.data or not a.data.get("has_steps"):return 0
  return len(a.data.get("steps")or[])+(1 if(a.data.get("answer_2d")or a.data.get("answer_str"))else 0)
 def step_key(a,key):
  if key in("clear","esc","quit","f5"):return("back",None)
  if not a.data or not a.data.get("has_steps"):return("back",None)if key=="enter" else None
  d=a._total();c=a.data.get("steps")or[];b=a.data.get("methods")or[]
  if key in("down","right")and a.cur_idx<d-1:a.cur_idx+=1
  elif key in("up","left")and a.cur_idx>0:a.cur_idx-=1
  elif key=="f4" and len(b)>1:a.method_idx=(a.method_idx+1)%len(b);a._load()
  elif key in("enter","f1"):
   if a.cur_idx<len(c)and(c[a.cur_idx].get("substeps")or[]):a.expanded[a.cur_idx]=not a.expanded.get(a.cur_idx,False)
   elif key=="enter":
    if a.cur_idx<d-1:a.cur_idx+=1
    else:return("back",None)
  return None
 def render(a):
  b=a.app.theme;feui.clear(b["bg"])
  if not a.data or not a.data.get("has_steps"):feui.draw_chrome_header("STEPS","FlowEvo",b);l=(a.data.get("error")if a.data else None)or "No steps for this one";g=(a.data.get("problem_2d")if a.data else None)or _safe_spec2d(a.expr_str);_draw_spec2d_top(g,12,HDR_H+14,W-24,b["fg"],b,"md","center",44);feui.fill_rrect(24,96,W-48,52,7,b["card_bg"]);feui.draw_rrect(24,96,W-48,52,7,b["border"]);feui.draw_text(W//2,108,l,b["fg"],"md",bold=True,align="center");feui.draw_text(W//2,128,"Press clear or enter to return",b["muted"],"sm",align="center");feui.draw_softkeys(["","","","","back"],-1,b);feui.flush();return
  c=a.data.get("steps")or[];d=a.data.get("methods")or[];h=a._total();i="F4: method" if len(d)>1 else "FlowEvo";feui.draw_chrome_header("STEPS  "+str(a.cur_idx+1)+" / "+str(h),i,b);y=HDR_H+4
  if a.cur_idx==0:g=a.data.get("problem_2d")or _safe_spec2d(a.expr_str);_,o=_draw_spec2d_top(g,10,y,W-24,b["fg"],b,"md","center",42);y+=min(o,42)+6
  e=SK_Y-4;f=a.cur_idx
  while f<h and y<e-24:
   m=(f==a.cur_idx)
   if f<len(c):y+=a._draw_step(f,c[f],y,e-y,m,b)+6
   else:j=a.data.get("answer_2d")or _safe_spec2d(a.data.get("answer_str",""));_,_,_,p=_fit_layout_2d(j,W-36,"lg",54);k=min(e-y,max(44,p+28));feui.fill_rrect(8,y,W-18,k,7,b["accent_bg"]);feui.draw_rrect(8,y,W-18,k,7,b["accent"]if m else b["border"]);feui.draw_text(16,y+5,"ANSWER",b["accent"],"sm",bold=True);_draw_spec2d_top(j,16,y+18,W-34,b["fg"],b,"lg","center",max(20,k-22));y+=k+6
   f+=1
  feui.draw_scrollbar(W-4,HDR_H+6,SK_Y-HDR_H-12,a.cur_idx,1,h,b);n=""
  if a.cur_idx<len(c)and(c[a.cur_idx].get("substeps")or[]):n="hide sub" if a.expanded.get(a.cur_idx)else "substeps"
  feui.draw_softkeys([n,"\u25b2 prev","\u25bc next","method" if len(d)>1 else "","back"],-1,b);feui.flush()
 def _draw_step(j,idx,st,yt,mh,active,th):
  x,w=8,W-18;k,l=st.get("rule")or "Step",st.get("text")or "";d,e=st.get("before_2d"),st.get("after_2d");b=st.get("substeps")or[];m=j.expanded.get(idx,False);c=_wrap_text(l,w-16,"sm")[:3]if l else[];h=30+len(c)*11
  if d:h+=min(_fit_layout_2d(d,w-16,"sm",30)[3],30)+4
  if e:h+=min(_fit_layout_2d(e,w-16,"md",44)[3],44)+6
  if b:h+=(14+min(3,len(b))*15)if m else 16
  g=min(mh,max(46,h+4));feui.fill_rrect(x,yt,w,g,7,th["accent_bg"]if active else th["card_bg"]);feui.draw_rrect(x,yt,w,g,7,th["accent"]if active else th["border"]);feui.set_clip(x+2,yt+2,w-4,g-4);a=yt+5;feui.draw_text(x+8,a,"STEP "+str(idx+1),th["accent"],"sm",bold=True);a+=11;feui.draw_text(x+8,a,k,th["fg"],"md",bold=True,max_w=w-16);a+=14
  for o in c:feui.draw_text(x+8,a,o,th["muted"],"sm");a+=11
  if d and a+14<yt+g:_,p=_draw_spec2d_top(d,x+10,a+2,w-20,th["muted"],th,"sm","center",30);a+=min(p,30)+4
  if e and a+14<yt+g:_,q=_draw_spec2d_top(e,x+10,a+2,w-20,th["fg"],th,"md","center",44);a+=min(q,44)+4
  if b and a+11<yt+g:
   if not m:feui.draw_text(x+8,a+1,"[enter] Side work ("+str(len(b))+")",th["accent"],"sm",bold=True)
   else:
    feui.draw_text(x+8,a+1,"Side work:",th["accent"],"sm",bold=True);a+=12
    for n in b[:3]:i=n.get("rule")or n.get("text")or "";f=n.get("expr_str")or "";feui.draw_text(x+12,a,("- "+i+(": "+f if f else "")),th["fg"],"sm",max_w=w-20);a+=13
  feui.clear_clip();return g
APPS_DEFS=(("area","Area between curves",("int",("sym","f-g"),("sym","x"),("sym","a"),("sym","b")),(("f","between y=","","curve in x"),("g","and y=","0: x-axis","other curve"),("a","from x=","where they meet","blank=auto"),("b","to x=","where they meet","blank=auto"))),("washers","Volume (Washers)",("row",[("sym","\u03c0"),("int",("sym","R\u00b2-r\u00b2"),("sym","x"),("sym","a"),("sym","b"))]),(("f","between y=","","outer curve"),("g","and y=","0: x-axis","inner curve"),("a","from x=","where they meet","blank=auto"),("b","to x=","where they meet","blank=auto"),("axis","around y=","0: x-axis","axis y=c"))),("shells","Volume (Shells)",("row",[("sym","2\u03c0"),("int",("sym","r\u00b7h"),("sym","x"),("sym","a"),("sym","b"))]),(("f","between y=","","top curve"),("g","and y=","0: x-axis","bottom curve"),("a","from x=","where they meet","blank=auto"),("b","to x=","where they meet","blank=auto"),("axis","around x=","0: y-axis","axis x=c"))),("arclength","Arc length",("int",("sqrt",("row",[("num","1"),("op","+"),("pow",("paren",("sym","y'")),("num","2"))]),None),("sym","x"),("sym","a"),("sym","b")),(("f","curve y=","","y=f(x)"),("a","from x=","","lower bound"),("b","to x=","","upper bound"))),("surface","Surface area",("row",[("sym","2\u03c0"),("int",("sym","y"),("sym","s"),("sym","a"),("sym","b"))]),(("f","curve y=","","y=f(x)"),("a","from x=","","lower bound"),("b","to x=","","upper bound"),("axis","around y=","0: x-axis","axis y=c"))),("average","Average value",("row",[("frac",("num","1"),("sym","b-a")),("int",("sym","f"),("sym","x"),("sym","a"),("sym","b"))]),(("f","f(x) =","","function in x"),("a","from x=","","start a"),("b","to x=","","end b"))),)
class AppsChooserScreen:
 def __init__(a,app):a.app=app;a.sel=0
 def step_key(a,key):
  if key in("clear","esc","quit","f5"):return("back",None)
  if key in("1","2","3","4","5","6"):return("open_form",int(key)-1)
  if key=="left":a.sel=(a.sel-1)%6
  elif key=="right":a.sel=(a.sel+1)%6
  elif key=="up":a.sel=(a.sel-2)%6
  elif key=="down":a.sel=(a.sel+2)%6
  elif key=="enter":return("open_form",a.sel)
  return None
 def render(b):
  a=b.app.theme;feui.clear(a["bg"]);feui.draw_chrome_header("CALCULUS APPLICATIONS","FlowEvo",a)
  for i,(_,c,h,_)in enumerate(APPS_DEFS):d,e=8+(i%2)*152,HDR_H+8+(i//2)*62;f=(i==b.sel);j=a["sel_bg"]if f else a["card_bg"];k,g=(a["sel_fg"],a["sel_fg"])if f else(a["fg"],a["muted"]);feui.fill_rrect(d+3,e+3,146,56,6,j);feui.draw_rrect(d+3,e+3,146,56,6,a["accent"]if f else a["border"]);_draw_spec2d_top(h,d+6,e+7,140,k,a,"sm","center",32);feui.draw_text(d+76,e+44,str(i+1)+". "+c,g,"sm",align="center")
  feui.draw_softkeys(["","","","","back"],-1,a);feui.flush()
def _f(k,l,b,c):
 import feparse;e="("+k+")-("+l+")";a=[]
 try:
  import fecas;r=fecas.eval_cas("solve("+e+"=0,x)",env=b,simplify=True,angle_mode=c)
  if r.get("ok")and r.get("exact"):
   w=r["exact"].replace("[","").replace("]","").replace("{","").replace("}","")
   for p in w.split(","):
    p=p.split("=")[-1].strip()
    if not p or("i" in p and "pi" not in p):continue
    v=feparse.eval_num_ast(p,{},env=b,angle_mode=c)
    if v is not None and not math.isnan(v)and not math.isinf(v):a.append((v,p))
 except Exception:pass
 if len(a)<2:
  try:
   f=feparse.parse_expr(e);u,j=-12.0,feparse.eval_num_ast(f,{"x":-12.0},env=b,angle_mode=c)
   for i in range(1,121):
    x=-12.0+0.2*i;y=feparse.eval_num_ast(f,{"x":x},env=b,angle_mode=c)
    if j is not None and y is not None:
     if abs(y)<1e-7:a.append((x,_fmt_short(x,5)))
     elif j*y<0:
      n,o,h=u,x,j
      for _ in range(22):
       m=0.5*(n+o);q=feparse.eval_num_ast(f,{"x":m},env=b,angle_mode=c)
       if q is None:break
       if h*q<=0:o=m
       else:n,h=m,q
      g=0.5*(n+o)
      if abs(g-round(g))<1e-4:g=float(round(g))
      a.append((g,_fmt_short(g,5)))
    u,j=x,y
  except Exception:pass
 a.sort(key=lambda t:t[0]);d=[]
 for v,s in a:
  if not d or abs(v-d[-1][0])>1e-3:d.append((v,s))
 return d
def _i(c,a,b,f,g):
 import feparse
 try:d=feparse.parse_expr(c)
 except Exception:d=c
 n,h,e=64,(b-a)/64.0,0.0
 for i in range(n+1):
  v=feparse.eval_num_ast(d,{"x":a+i*h},env=f,angle_mode=g)
  if v is None or math.isnan(v)or math.isinf(v):return None
  e+=(1.0 if i in(0,n)else(4.0 if(i&1)else 2.0))*v
 return e*h/3.0
def evaluate_application(aid,vals,env,ang):
 import fecas;import feparse;f=(vals.get("f")or "").strip();g=(vals.get("g")or "").strip()or "0";c,d=(vals.get("a")or "").strip(),(vals.get("b")or "").strip();a=(vals.get("axis")or "").strip()or "0"
 if not f:return{"ok":False,"error":"Enter a curve f(x) first"}
 k=[]
 if aid in("area","washers","shells")and not c and not d:
  t=_f(f,g,env,ang)
  if len(t)<2:return{"ok":False,"error":"Curves need 2 intersections or bounds"}
  n,c=t[0];o,d=t[-1];k.append({"rule":"Find intersections","text":"Solve f(x) = g(x) for bounds.","before_2d":_safe_spec2d(f+"="+g),"after_2d":_safe_spec2d("x="+c+", x="+d),"expr_str":"x="+c+","+d,"substeps":[]})
 else:
  if not c or not d:return{"ok":False,"error":"Enter both bounds a and b"}
  n=feparse.eval_num_ast(c,{},env=env,angle_mode=ang);o=feparse.eval_num_ast(d,{},env=env,angle_mode=ang)
  if n is None or o is None:return{"ok":False,"error":"Invalid bounds"}
  if n>o:n,o,c,d=o,n,d,c
 s=0.5*(n+o);y=feparse.eval_num_ast(f,{"x":s},env=env,angle_mode=ang)or 0.0;z=feparse.eval_num_ast(g,{"x":s},env=env,angle_mode=ang)or 0.0;u,v=(g,f)if z>y else(f,g)
 if aid=="area":q="("+u+")" if v=="0" else "("+u+")-("+v+")";l="integrate("+q+",x,"+c+","+d+")";b,m="Area between curves","Area = \u222b (top - bottom) dx"
 elif aid=="washers":
  A=feparse.eval_num_ast(a,{},env=env,angle_mode=ang)or 0.0;R,r=(("("+g+")-("+a+")","("+f+")-("+a+")")if abs(z-A)>abs(y-A)else("("+f+")-("+a+")","("+g+")-("+a+")"))
  if a=="0":R,r="("+(g if abs(z)>abs(y)else f)+")","("+(f if abs(z)>abs(y)else g)+")"
  q="pi*("+R+"^2-"+r+"^2)" if(g!="0" or a!="0")else "pi*"+R+"^2";l="integrate("+q+",x,"+c+","+d+")";b,m="Volume (Washers)","V = \u03c0 \u222b (R\u00b2 - r\u00b2) dx"
 elif aid=="shells":A=feparse.eval_num_ast(a,{},env=env,angle_mode=ang)or 0.0;w="x" if(a=="0" and s>=0)else("(-x)" if a=="0" else("(x-("+a+"))" if s>=A else "(("+a+")-x)"));q="2*pi*"+w+"*(("+u+")-("+v+"))";l="integrate("+q+",x,"+c+","+d+")";b,m="Volume (Shells)","V = 2\u03c0 \u222b r(x) h(x) dx"
 elif aid=="arclength":x=fecas.eval_cas("diff("+f+",x)",env=env,simplify=True,angle_mode=ang).get("exact")or "diff("+f+",x)";k.append({"rule":"Derivative","text":"Compute dy/dx.","before_2d":_safe_spec2d("diff("+f+",x)"),"after_2d":_safe_spec2d(x),"expr_str":x,"substeps":[]});q="sqrt(1+("+x+")^2)";l="integrate("+q+",x,"+c+","+d+")";b,m="Arc length","L = \u222b \u221a(1 + (dy/dx)\u00b2) dx"
 elif aid=="surface":x=fecas.eval_cas("diff("+f+",x)",env=env,simplify=True,angle_mode=ang).get("exact")or "diff("+f+",x)";w="("+f+")" if a=="0" else "abs(("+f+")-("+a+"))";q="2*pi*"+w+"*sqrt(1+("+x+")^2)";l="integrate("+q+",x,"+c+","+d+")";b,m="Surface area","S = 2\u03c0 \u222b r \u221a(1 + (dy/dx)\u00b2) dx"
 else:q=f;l="(1/(("+d+")-("+c+")))*integrate("+f+",x,"+c+","+d+")";b,m="Average value","f_avg = 1/(b-a) \u222b f(x) dx"
 i=_safe_spec2d(l);k.append({"rule":"Set up integral","text":m,"before_2d":None,"after_2d":i,"expr_str":l,"substeps":[]});p=fecas.eval_cas(l,env=env,simplify=True,angle_mode=ang);e=p.get("exact")if p.get("ok")else None;j=p.get("approx")if p.get("ok")else None;h=p.get("spec2d")if p.get("ok")else None
 if not e or "integrate(" in str(e):
  B=_i(q,n,o,env,ang)
  if B is not None:
   if aid=="average" and o!=n:B/=(o-n)
   j=_fmt_short(B,6);e,h=j,("num",j)
 try:
  import festep;C=festep.explain_steps(l,env=env,method_idx=0,angle_mode=ang)
  if C and C.get("has_steps"):k.extend(C.get("steps")or[])
 except Exception:pass
 if not e:return{"ok":False,"error":p.get("error")or "Evaluation failed"}
 h=h or _safe_spec2d(e);return{"ok":True,"title":b,"in_str":l,"in_spec":i,"exact":e,"approx":j,"spec2d":h,"forms":p.get("forms")if p.get("ok")else[],"steps_data":{"has_steps":True,"title":b,"problem_2d":i,"answer_2d":h,"answer_str":e,"steps":k,"methods":[b],"method_idx":0}}
class AppsFormScreen:
 def __init__(a,app,idx,prefill_f=""):
  a.app=app;a.aid,a.title,_,a.fields=APPS_DEFS[idx%len(APPS_DEFS)];a.sel=0;a.err="";a.eds=[]
  for i in range(len(a.fields)):
   import feedit;b=feedit.MathEditor()
   if i==0 and prefill_f:b.set_from_str(prefill_f)
   a.eds.append(b)
 def step_key(self,key):
  self.err="";b=self.eds[self.sel]
  if key in("esc","quit","f5"):return("back",None)
  if key=="clear":
   if not b.is_empty():b.reset();return None
   return("back",None)
  if key=="up":
   if b.handle_key("up")in(None,"open_history")and self.sel>0:self.sel-=1
   return None
  if key=="down":
   if b.handle_key("down")in(None,"open_search")and self.sel<len(self.eds)-1:self.sel+=1
   return None
  if key=="enter":
   if self.sel<len(self.eds)-1:self.sel+=1;return None
   c={self.fields[i][0]:self.eds[i].to_expr_str()for i in range(len(self.fields))};a=evaluate_application(self.aid,c,self.app.env,self.app.angle_mode)
   if not a.get("ok"):self.err=a.get("error","Check inputs");return None
   return("app_result",a)
  b.handle_key(key);return None
 def render(a):
  b=a.app.theme;feui.clear(b["bg"]);feui.draw_chrome_header("APPLICATIONS","FlowEvo",b);n,c=len(a.fields),28;l,m=308,26+n*c+24;f,g=6,max(HDR_H+4,SK_Y-m-4);feui.fill_rrect(f,g,l,m,7,b["card_bg"]);feui.draw_rrect(f,g,l,m,7,b["border"]);feui.draw_text(f+10,g+6,a.title,b["fg"],"md",bold=True);d,h=f+92,l-102
  for i,(_,o,j,_)in enumerate(a.fields):
   e=g+26+i*c;k=(i==a.sel);feui.draw_text(d-6,e+7,o,b["fg"]if k else b["muted"],"sm",align="right");feui.fill_rrect(d,e+1,h,c-5,5,b["accent_bg"]if k else b.get("tile_bg",b["bg"]))
   if k:feui.draw_rrect(d,e+1,h,c-5,5,b["accent"])
   p=a.eds[i]
   if p.is_empty():
    if k:feui.fill_rect(d+5,e+5,2,c-13,b["accent"])
    if j:feui.draw_text(d+10,e+7,j,b["muted"],"sm",max_w=h-14)
   else:feui.set_clip(d+3,e+2,h-6,c-7);_draw_spec2d_top(p.to_2d_spec(show_caret=k),d+5,e+4,h-10,b["fg"],b,"sm","left",c-8);feui.clear_clip()
  q=g+m-18;feui.draw_text(f+10,q,a.err or a.fields[a.sel][3],b["error"]if a.err else b["muted"],"sm",max_w=195);feui.draw_text(f+l-10,q,"next enter" if a.sel<n-1 else "compute enter",b["accent"],"sm",bold=True,align="right");feui.draw_softkeys(["","","","","back"],-1,b);feui.flush()
class AnalyzeScreen:
 def __init__(a,app,expr_str):
  a.app=app;a.expr_str=(expr_str or "x^3-3*x").strip();a.sel=0;a.sections=[];a.err=None;c=_get_fepkst();a._has_pk=c is not None
  if c is not None:
   try:
    r=c.analyze_func(a.expr_str,var="x",angle_mode=app.angle_mode)
    if not r or not r.get("ok"):a.err=(r.get("error")if r else None)or "Cannot analyze"
    else:
     for b,f,d in(r.get("rows")or[]):
      if str(b).strip().lower()=="function":continue
      a.sections.append((str(b).upper(),str(f),d))
   except Exception as e:a.err=str(e)
 def step_key(a,key):
  if key in("clear","esc","quit","f5"):return("back",None)
  if key=="f1" and a._has_pk:return("graph",a.expr_str)
  n=len(a.sections)
  if n:
   if key in("down","right")and a.sel<n-1:a.sel+=1
   elif key in("up","left")and a.sel>0:a.sel-=1
  return None
 def render(a):
  b=a.app.theme;feui.clear(b["bg"])
  if not a._has_pk:_draw_pack_missing("ANALYZE","analyze(f)",b);feui.flush();return
  n=len(a.sections);feui.draw_chrome_header("ANALYSIS  "+(str(a.sel+1)+" / "+str(n)if n else ""),"FlowEvo",b)
  if a.err:feui.draw_text(14,80,a.err,b["error"],"md",max_w=W-28);feui.draw_softkeys(["graph","","","","back"],-1,b);feui.flush();return
  y=HDR_H+4
  if a.sel==0:_,k=_draw_spec2d_top(("row",[("sym","f(x)="),_safe_spec2d(a.expr_str)]),10,y,W-24,b["fg"],b,"md","center",38);y+=min(k,38)+6
  e=a.sel
  while e<n and y<SK_Y-26:
   h,j,g=a.sections[e];l=(e==a.sel);c=(g is not None and len(j)<28)
   if c:_,_,_,m=_fit_layout_2d(g,W-36,"sm",40);f=min(SK_Y-4-y,max(36,20+m+6))
   else:d=_wrap_text(j,W-36,"sm");f=min(SK_Y-4-y,max(36,22+min(3,len(d))*12))
   if l:feui.fill_rrect(8,y,W-18,f,6,b["accent_bg"]);feui.draw_rrect(8,y,W-18,f,6,b["accent"])
   else:feui.draw_line(10,y+f,W-12,y+f,b["border"])
   feui.set_clip(10,y+2,W-22,f-4);feui.draw_text(16,y+4,h,b["accent"],"sm",bold=True)
   if c:_draw_spec2d_top(g,16,y+17,W-36,b["fg"],b,"sm","left",max(14,f-20))
   else:
    i=y+17
    for o in d[:3]:
     if i+10<y+f:feui.draw_text(16,i,o,b["fg"],"sm");i+=12
   feui.clear_clip();y+=f+5;e+=1
  feui.draw_scrollbar(W-4,HDR_H+6,SK_Y-HDR_H-12,a.sel,1,n,b);feui.draw_softkeys(["graph","\u25b2","\u25bc","","back"],-1,b);feui.flush()

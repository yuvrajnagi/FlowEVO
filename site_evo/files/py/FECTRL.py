import gc;import math;import sys
try:import ti_system as _ts
except ImportError:_ts=None
MAX_HISTORY=16
def _n(x):
 if isinstance(x,tuple)and x:return x
 s=str(x or "")
 if not s:return("sym","")
 a=sys.modules.get("feparse");b=sys.modules.get("fefmt")
 if a is not None and b is not None:
  try:
   c=b.to_2d(a.parse_expr(s))
   if c:return c
  except Exception:pass
 return("sym",s)
def _a(a):
 if not isinstance(a,tuple):return False
 if len(a)>=2 and isinstance(a[1],str)and("+ C" in a[1]or "+C" in a[1]):return True
 for part in a[1:]:
  if isinstance(part,tuple)and _a(part):return True
  if isinstance(part,list)and any(_a(el)for el in part):return True
 return False
def _i(c,b):
 s=c.strip();d=s.lower()
 for e in b:
  a=e+"("
  if d.startswith(a)and s.endswith(")"):return s[len(a):-1].strip()
 return None
def _g(a):s=a.strip().lower();return s.endswith(")")and any(s.startswith(p)for p in("graph(","plot(","plotpolar(","plotparam(","plotfield("))
def _f(a):
 low=a.strip().lower()
 if "=" in low or "<" in low or ">" in low:return True
 return any(p in low for p in("integrate(","int(","diff(","d/dx","limit(","lim(","sum(","taylor(","series(","factor(","solve(","csolve(","partfrac(","quo(","rem(","desolve(","converges(","ioc(","dot(","cross(","proj(","grad(",))
def set_theme(app,name):
 import feui
 if name in feui.THEMES:app.theme_name=name;app.theme=dict(feui.THEMES[name]);save_session(app)
def load_session(app):
 if _ts is None:return
 import feui
 try:
  if hasattr(_ts,"recall_value"):
   a=_ts.recall_value("FE_THM")
   if a is not None and int(a)>=1:
    i=int(a)-1
    if 0<=i<len(feui.THEME_NAMES):app.theme_name=feui.THEME_NAMES[i];app.theme=dict(feui.THEMES[app.theme_name])
   b=_ts.recall_value("FE_ANG")
   if b is not None and int(b)in(1,2):app.angle_mode="deg" if int(b)==2 else "rad"
   c=_ts.recall_value("FE_SMP")
   if c is not None and int(c)in(1,2):app.simplify_on=(int(c)==1)
  if hasattr(_ts,"recall_list"):
   l1,l2=_ts.recall_list("L1"),_ts.recall_list("L2")
   if l1:app.stats_x=[float(v)for v in l1]
   if l2:app.stats_y=[float(v)for v in l2]
 except Exception:pass
def save_session(app):
 if _ts is None:return
 try:
  if hasattr(_ts,"store_value"):
   try:import feui;a=feui.THEME_NAMES.index(app.theme_name)+1
   except Exception:a=1
   _ts.store_value("FE_THM",a);_ts.store_value("FE_ANG",2 if app.angle_mode=="deg" else 1);_ts.store_value("FE_SMP",1 if app.simplify_on else 2)
  if hasattr(_ts,"store_list"):
   if app.stats_x:_ts.store_list("L1",app.stats_x)
   if app.stats_y:_ts.store_list("L2",app.stats_y)
 except Exception:pass
def preprocess_eval(app,s):
 app.status_msg="";app.action_row_active=False;app.action_sel=0;a=_i(s,("analyze",))
 if a is not None:
  if app.editor is not None:app.editor.reset()
  else:app._saved_ed=""
  app._open_appc_screen("AnalyzeScreen",app,a or app._current_expr_for_tool());return True
 if _g(s):
  if app.editor is not None:app.editor.reset()
  else:app._saved_ed=""
  app._open_graph(s);return True
 app.input_history.append(s)
 if len(app.input_history)>MAX_HISTORY:app.input_history.pop(0)
 return False
def record_eval_result(app,s,res,in_spec):
 if in_spec is None:in_spec=("sym",s)
 if res and res.get("ok"):
  a,b=res.get("exact")or "",res.get("approx")
  if b is not None and str(b).strip()==str(a).strip():b=None
  c=res.get("spec2d")or("sym",a);d=bool(res.get("is_antideriv",False))
  if d and not _a(c)and "+ C" not in a:c=("row",[c,("op","+"),("sym","C")])
  forms=list(res.get("forms")or[])
  if not forms:forms=[("exact",a,c)]
  elif forms[0][1]!=a:forms.insert(0,("exact",a,c))
  if b and not any(f[0]=="decimal" for f in forms):forms.append(("decimal",str(b),("num",str(b))))
  if a:app.env["Ans"]=a
  e={"ok":True,"in_str":s,"in_spec":in_spec,"exact":a,"approx":b,"spec2d":c,"forms":forms,"form_idx":0,"is_antideriv":d,"steps_data":None,"error":None,"steps_hint":_f(s)}
 else:g=(res.get("error")if res else None)or "Error";e={"ok":False,"in_str":s,"in_spec":in_spec,"exact":g,"approx":None,"spec2d":("sym",g),"forms":[],"form_idx":0,"is_antideriv":False,"steps_data":None,"steps_hint":False,"error":g}
 app.history.append(e);app._prune_history(keep_full=3,max_len=MAX_HISTORY)
 if app.editor is not None:app.editor.reset()
 else:app._saved_ed=""
 app.answer_focused=True;app.action_row_active=False;app.action_sel=0;gc.collect()
def add_app_result(app,payload):
 a,b=payload.get("exact")or "",payload.get("approx");c=payload.get("spec2d")or _n(a);forms=list(payload.get("forms")or[])
 if not forms:forms=[("exact",a,c)]
 elif forms[0][1]!=a:forms.insert(0,("exact",a,c))
 if b and not any(f[0]=="decimal" for f in forms):forms.append(("decimal",str(b),("num",str(b))))
 if a:app.env["Ans"]=a
 app.history.append({"ok":True,"in_str":payload.get("in_str",""),"in_spec":payload.get("in_spec"),"exact":a,"approx":b,"spec2d":c,"forms":forms,"form_idx":0,"is_antideriv":False,"steps_data":payload.get("steps_data"),"steps_hint":True,"error":None});app._prune_history(keep_full=3,max_len=MAX_HISTORY)
 if app.editor is not None:app.editor.reset()
 else:app._saved_ed=""
 app.answer_focused=True;app.action_row_active=False
def handle_screen_key(app,key):
 try:d=app.screen.step_key(key)
 except MemoryError:app._close_screen();app._prune_history(keep_full=1,max_len=4);app._evict_heavy();app.status_msg="Out of memory";return True
 except Exception as e:app._close_screen();app.status_msg=str(e)[:28];return True
 if d=="back":app._close_screen()
 elif isinstance(d,str)and d.startswith("analyze:"):app._open_appc_screen("AnalyzeScreen",app,d[8:])
 elif isinstance(d,tuple):
  c,a=d
  if c=="back":app._close_screen()
  elif c=="quit":app.quit_flag=True;return False
  elif c=="paste":
   app._close_screen()
   if a:app._ensure_editor().set_from_str(a);app.answer_focused=False
  elif c=="insert":
   app._close_screen();f=app._ensure_editor()
   if a:
    if a.endswith("(")and len(a)>1:f.wrap_with_func(a[:-1],fallback_ans=False)
    elif hasattr(f,"insert_text"):f.insert_text(a)
    else:f.set_from_str(a if f.is_empty()else(f.to_expr_str()+a))
    app.answer_focused=False
  elif c=="open_form":f=app._ensure_editor();g="" if f.is_empty()else f.to_expr_str();app._open_appc_screen("AppsFormScreen",app,a,prefill_f=g)
  elif c=="run_app":app._close_screen();app._run_application(a[0],a[1])
  elif c=="app_result":app._close_screen();add_app_result(app,a)
  elif c=="graph":app._open_graph(a)
  elif c=="graph_fit":
   xs,ys,b=a;h=[(xs[i],ys[i])for i in range(min(len(xs),len(ys)))];app._open_graph(b or "0",mode="func",points=h)
   if not b and app.screen is not None:app.screen.set_points(xs,ys,fit_expr=None)
 return not app.quit_flag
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
def _c(x):
 if isinstance(x,tuple)and x:return x
 s=str(x or "")
 if not s:return("sym","")
 b=getattr(gc,"mem_free",None)is not None
 try:
  import feparse;a=feparse.parse_expr(s)
  if b:sys.modules.pop("feparse",None);sys.modules.pop("febase",None);gc.collect()
  import fefmt;c=fefmt.to_2d(a)
  if b:
   for m in("fefmt","febase","fecore"):sys.modules.pop(m,None)
   gc.collect()
  if c:return c
 except Exception:pass
 return("sym",s)
_j=("fecas","fesimp","fefac","fealg","fediff","fecalc","felim","fefmt","feparse","febase","fecore")
def _b(b):
 if getattr(gc,"mem_free",None)is not None:
  a=False
  for m in b:
   if m in sys.modules:del sys.modules[m];a=True
  if a:gc.collect()
def _d(f_s,g_s,env,ang,solve_exact=None):
 e="("+f_s+")-("+g_s+")";a=[];b=[];c=solve_exact
 if c is None:
  _b(("fenum",))
  try:
   import fecas;r=fecas.eval_cas("solve("+e+"=0,x)",env=env,simplify=True,angle_mode=ang,want_forms=False)
   if r.get("ok")and r.get("exact"):c=r["exact"]
  except Exception:pass
  _b(_j)
 if c:
  q=c.replace("[","").replace("]","").replace("{","").replace("}","")
  for p in q.split(","):
   p=p.split("=")[-1].strip()
   if p and not("i" in p and "pi" not in p):b.append(p)
 import fenum
 for p in b:
  v=fenum.eval_float(p,None,env=env,angle_mode=ang)
  if v is not None:a.append((v,p))
 if len(a)<2:
  try:
   j=fenum.compile_float(e);o,h=-12.0,fenum.eval_float(j,{"x":-12.0},env=env,angle_mode=ang)
   for i in range(1,121):
    x=-12.0+0.2*i;y=fenum.eval_float(j,{"x":x},env=env,angle_mode=ang)
    if h is not None and y is not None:
     if abs(y)<1e-7:a.append((x,_fmt_short(x,5)))
     elif h*y<0:
      k,l,g=o,x,h
      for _ in range(22):
       m=0.5*(k+l);n=fenum.eval_float(j,{"x":m},env=env,angle_mode=ang)
       if n is None:break
       if g*n<=0:l=m
       else:k,g=m,n
      f=0.5*(k+l)
      if abs(f-round(f))<1e-4:f=float(round(f))
      a.append((f,_fmt_short(f,5)))
    o,h=x,y
  except Exception:pass
 a.sort(key=lambda t:t[0]);d=[]
 for v,s in a:
  if not d or abs(v-d[-1][0])>1e-3:d.append((v,s))
 return d
def _m(c,a,b,e,f):
 import fenum;g=fenum.compile_float(c)
 if g is None:return None
 n,h,d=64,(b-a)/64.0,0.0
 for i in range(n+1):
  v=fenum.eval_float(g,{"x":a+i*h},env=e,angle_mode=f)
  if v is None:return None
  d+=(1.0 if i in(0,n)else(4.0 if(i&1)else 2.0))*v
 return d*h/3.0
def prepare_application(aid,vals,env,ang,solve_exact=None,allow_defer=False):
 f=(vals.get("f")or "").strip();g=(vals.get("g")or "").strip()or "0";b,c=(vals.get("a")or "").strip(),(vals.get("b")or "").strip();a=(vals.get("axis")or "").strip()or "0"
 if not f:return{"ok":False,"error":"Enter a curve f(x) first"}
 d=[]
 if aid in("area","washers","shells")and not b and not c:
  if allow_defer and solve_exact is None:return{"ok":False,"need_solve":"solve(("+f+")-("+g+")=0,x)"}
  n=_d(f,g,env,ang,solve_exact=solve_exact)
  if len(n)<2:return{"ok":False,"error":"Curves need 2 intersections or bounds"}
  i,b=n[0];j,c=n[-1];d.append(("Find intersections","Solve f(x) = g(x) for bounds.",f+"="+g,"x="+b+", x="+c,"x="+b+","+c))
 else:
  if not b or not c:return{"ok":False,"error":"Enter both bounds a and b"}
  import fenum;i=fenum.eval_float(b,None,env=env,angle_mode=ang);j=fenum.eval_float(c,None,env=env,angle_mode=ang)
  if i is None or j is None:return{"ok":False,"error":"Invalid bounds"}
  if i>j:i,j,b,c=j,i,c,b
 import fenum;m=0.5*(i+j);t=fenum.eval_float(f,{"x":m},env=env,angle_mode=ang)or 0.0;u=fenum.eval_float(g,{"x":m},env=env,angle_mode=ang)or 0.0;o,p=(g,f)if u>t else(f,g);v=fenum.eval_float(a,None,env=env,angle_mode=ang)or 0.0 if aid in("washers","shells")else 0.0;_b(("fenum",))
 if aid=="area":l="("+o+")" if p=="0" else "("+o+")-("+p+")";k="integrate("+l+",x,"+b+","+c+")";e,h="Area between curves","Area = \u222b (top - bottom) dx"
 elif aid=="washers":
  R,r=(("("+g+")-("+a+")","("+f+")-("+a+")")if abs(u-v)>abs(t-v)else("("+f+")-("+a+")","("+g+")-("+a+")"))
  if a=="0":R,r="("+(g if abs(u)>abs(t)else f)+")","("+(f if abs(u)>abs(t)else g)+")"
  l="pi*("+R+"^2-"+r+"^2)" if(g!="0" or a!="0")else "pi*"+R+"^2";k="integrate("+l+",x,"+b+","+c+")";e,h="Volume (Washers)","V = \u03c0 \u222b (R\u00b2 - r\u00b2) dx"
 elif aid=="shells":q="x" if(a=="0" and m>=0)else("(-x)" if a=="0" else("(x-("+a+"))" if m>=v else "(("+a+")-x)"));l="2*pi*"+q+"*(("+o+")-("+p+"))";k="integrate("+l+",x,"+b+","+c+")";e,h="Volume (Shells)","V = 2\u03c0 \u222b r(x) h(x) dx"
 elif aid=="arclength":import fecas;s=fecas.eval_cas("diff("+f+",x)",env=env,simplify=True,angle_mode=ang,want_forms=False).get("exact")or "diff("+f+",x)";_b(_j);d.append(("Derivative","Compute dy/dx.","diff("+f+",x)",s,s));l="sqrt(1+("+s+")^2)";k="integrate("+l+",x,"+b+","+c+")";e,h="Arc length","L = \u222b \u221a(1 + (dy/dx)\u00b2) dx"
 elif aid=="surface":import fecas;s=fecas.eval_cas("diff("+f+",x)",env=env,simplify=True,angle_mode=ang,want_forms=False).get("exact")or "diff("+f+",x)";_b(_j);q="("+f+")" if a=="0" else "abs(("+f+")-("+a+"))";l="2*pi*"+q+"*sqrt(1+("+s+")^2)";k="integrate("+l+",x,"+b+","+c+")";e,h="Surface area","S = 2\u03c0 \u222b r \u221a(1 + (dy/dx)\u00b2) dx"
 else:l=f;k="(1/(("+c+")-("+b+")))*integrate("+f+",x,"+b+","+c+")";e,h="Average value","f_avg = 1/(b-a) \u222b f(x) dx"
 return{"ok":True,"aid":aid,"title":e,"note":h,"cmd":k,"ig":l,"a_v":i,"b_v":j,"pre_steps":d}
def finish_application(prep,res,sr,env,ang):
 l,f,j,g,o,h,i=prep["aid"],prep["title"],prep["note"],prep["cmd"],prep["ig"],prep["a_v"],prep["b_v"];e=[]
 for p,q,k,m,r in prep.get("pre_steps")or():e.append({"rule":p,"text":q,"before_2d":_c(k)if k is not None else None,"after_2d":_c(m),"expr_str":r,"substeps":[]})
 c=(res.get("in_spec")if res else None)or _c(g);e.append({"rule":"Set up integral","text":j,"before_2d":None,"after_2d":c,"expr_str":g,"substeps":[]});a=res.get("exact")if(res and res.get("ok"))else None;d=res.get("approx")if(res and res.get("ok"))else None;b=res.get("spec2d")if(res and res.get("ok"))else None
 if not a or "integrate(" in str(a):
  n=_m(o,h,i,env,ang);_b(("fenum",))
  if n is not None:
   if l=="average" and i!=h:n/=(i-h)
   d=_fmt_short(n,6);a,b=d,("num",d)
 if sr and sr.get("has_steps"):e.extend(sr.get("steps")or[])
 if not a:return{"ok":False,"error":(res.get("error")if res else None)or "Evaluation failed"}
 b=b or _c(a);return{"ok":True,"title":f,"in_str":g,"in_spec":c,"exact":a,"approx":d,"spec2d":b,"forms":res.get("forms")if(res and res.get("ok"))else[],"steps_data":{"has_steps":True,"title":f,"problem_2d":c,"answer_2d":b,"answer_str":a,"steps":e,"methods":[f],"method_idx":0}}
def evaluate_application(aid,vals,env,ang,run_steps=True):
 a=prepare_application(aid,vals,env,ang)
 if not a.get("ok"):return a
 import fecas;b=fecas.eval_cas(a["cmd"],env=env,simplify=True,angle_mode=ang);_b(_j);c=None
 if run_steps:
  try:import festep;c=festep.explain_steps(a["cmd"],env=env,method_idx=0,angle_mode=ang,known_ans=b.get("exact")if b.get("ok")else None)
  except Exception:c=None
 return finish_application(a,b,c,env,ang)

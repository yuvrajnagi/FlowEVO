import gc;import math;import sys
try:import ti_system as _ts
except ImportError:_ts=None
SCREEN_W=320;SCREEN_H=240;HEADER_H=16;SOFTKEY_Y=222;MAX_HISTORY=16;_j=("fecas","fealg","fecalc");_D=("feparse","fecore");_i=("festep","festalg","festcal");_q=("fegrph","fegrx");_J=("feapps","feappc","feappp");_PACK_MODS=("fepksr","fepkvc","fepkde","fepkst");_G=("fe2d","feedit","feui");_B=_j+_D+_i+_q+_J+_PACK_MODS;_y=58000
def _L():import feui;return feui
def _K():import feedit;return feedit
def _p():
 a=getattr(gc,"mem_free",None)
 if a is None:return-1
 try:return int(a())
 except Exception:return-1
def _f(names,keep=()):
 a=False
 for m in names:
  if m in keep:continue
  if sys.modules.get(m)is not None:del sys.modules[m];a=True
 if a:gc.collect()
 return a
def _safe_spec2d(x):
 if isinstance(x,tuple)and x:return x
 s=str(x or "")
 if not s:return("sym","")
 a=sys.modules.get("feparse")
 if a is not None:
  try:
   b=a.to_2d(a.parse_expr(s))
   if b:return b
  except Exception:pass
 return("sym",s)
def _s(b):
 if b is None:return ""
 c=_L()
 if hasattr(c,"normalize_key"):
  try:
   k=c.normalize_key(b)
   if k:return k
  except Exception:pass
 s=str(b);a={"esc":"clear","escape":"clear","backspace":"del","bksp":"del","return":"enter","(":"lparen",")":"rparen",",":"comma","\n":"enter","\r":"enter"};return a.get(s.lower(),s)
def _I(c,b):
 s=c.strip();d=s.lower()
 for e in b:
  a=e+"("
  if d.startswith(a)and s.endswith(")"):return s[len(a):-1].strip()
 return None
def _H(a):
 s=a.strip().lower()
 for p in("graph(","plot(","plotpolar(","plotparam(","plotfield("):
  if s.startswith(p)and s.endswith(")"):return True
 return False
def _x(f):
 b=(f.get("exact")or "").strip();d=(f.get("in_str")or "").strip().lower();c="x" in b;e="x" in d;a=[]
 if c and "=" not in b and "does not exist" not in b.lower()and "diverges" not in b.lower():
  if not d.startswith("factor("):a.append(("Factor","factor"))
  a.append(("Solve = 0","solve0"));a.append(("Graph","graph"));a.append(("Derivative","diff"));a.append(("Integrate","integrate"));a.append(("Steps","steps"));a.append(("Analyze","analyze"))
 else:
  a.append(("Steps","steps"))
  if e:a.append(("Graph","graph"));a.append(("Analyze","analyze"))
  a.append(("Factor","factor"));a.append(("Derivative","diff"));a.append(("Integrate","integrate"))
 return a
def _n(a):
 if not isinstance(a,tuple):return False
 if len(a)>=2 and isinstance(a[1],str)and("+ C" in a[1]or "+C" in a[1]):return True
 for b in a[1:]:
  if isinstance(b,tuple)and _n(b):return True
  if isinstance(b,list):
   for c in b:
    if _n(c):return True
 return False
class FlowEvoApp:
 def __init__(a):b=_L();a.theme_name=b.THEME_NAMES[0];a.theme=dict(b.THEMES[a.theme_name]);a.angle_mode="rad";a.simplify_on=True;a.env={};a.history=[];a.input_history=[];a.stats_x=[];a.stats_y=[];a.editor=_K().MathEditor();a._saved_ed="";a.quit_flag=False;a.status_msg="";a.second_mod=False;a.alpha_mod=False;a.answer_focused=False;a.action_row_active=False;a.action_sel=0;a.hist_scroll=0;a.screen=None;a.popover=None;a.load_session()
 def _ensure_editor(a):
  if a.editor is None:
   a.editor=_K().MathEditor()
   if a._saved_ed:a.editor.set_from_str(a._saved_ed);a._saved_ed=""
  return a.editor
 def _stash_editor_if_low_mem(a):
  if _p()>=0:
   if a.editor is not None:a._saved_ed="" if a.editor.is_empty()else a.editor.to_expr_str();a.editor=None
   _f(("feedit",))
 def _prune_history(a,keep_full=3,max_len=None):
  if max_len is not None and len(a.history)>max_len:a.history=a.history[-max_len:]
  n=len(a.history);d=max(0,n-keep_full)
  for i in range(n):
   c=a.history[i]
   if i<n-1 and c.get("steps_data")is not None:c["steps_data"]=None
   if i<d:
    b=c.get("forms")
    if b and len(b)>1:c["forms"]=b[:1];c["form_idx"]=0
    if keep_full<=2:c["in_spec"]=None
 def _normalize_env(a):
  if not a.env:return
  b=sys.modules.get("feparse")
  for k in list(a.env.keys()):
   v=a.env[k]
   if v is None or isinstance(v,(str,int,float)):continue
   try:a.env[k]=b.to_str(v)if b is not None else str(v)
   except Exception:a.env[k]=str(v)
 def _close_screen(a):
  a.screen=None;_f(_q+("feappc","feappp")+_i+_PACK_MODS)
  if _p()>=0:_f(_j+_D+("feapps",))
 def _open_popover(a,menu_id):_f(_q+_i+_j+("feappc","feappp")+_PACK_MODS);import feapps;a.popover=feapps.PopoverMenu(a,menu_id)
 def _open_graph(a,expr_str,mode=None,points=None):
  a.screen=None;a.popover=None;a._prune_history(keep_full=2);a._stash_editor_if_low_mem();_f(_i+_j+_J+_PACK_MODS+("fe2d",));import fegrph
  if mode is None and points is None:a.screen=fegrph.GraphScreen(a,expr_str)
  else:a.screen=fegrph.GraphScreen(a,expr_str,mode=mode,points=points)
 def _open_appc_screen(a,cls_name,*args,**kwargs):
  a.screen=None;a.popover=None
  if cls_name!="AppsFormScreen":a._stash_editor_if_low_mem()
  _f(_q+("feapps","feappp")+_PACK_MODS);import feappc;a.screen=getattr(feappc,cls_name)(*args,**kwargs)
 def _open_appp_screen(a,cls_name):a.screen=None;a.popover=None;a._stash_editor_if_low_mem();_f(_q+_i+_j+("feapps","feappc","fe2d"));import feappp;a.screen=getattr(feappp,cls_name)(a)
 def _open_apps_screen(a,cls_name,*args,**kwargs):a.screen=None;a.popover=None;a._stash_editor_if_low_mem();_f(_q+_i+_j+("feappc","feappp")+_PACK_MODS);import feapps;a.screen=getattr(feapps,cls_name)(*args,**kwargs)
 def _prepare_math_mem(a,keep=(),swap_ui=False):
  a._prune_history(keep_full=2 if swap_ui else 3);_f(_B,keep=keep);c=_p()
  if swap_ui or(0<=c<_y):
   _f(("fe2d",));c=_p()
   if swap_ui or(0<=c<_y):
    b=a.editor.to_expr_str()if(a.editor is not None and not a.editor.is_empty())else "";a.editor=None;_f(("feedit",));c=_p()
    if swap_ui or(0<=c<_y):_f(("feui",))
    return True,b
  return False,""
 def _finish_math_mem(a,swapped_ui,restore_ed_str=""):
  a._normalize_env()
  if swapped_ui or _p()>=0:_f(_j+_D+_i+_PACK_MODS)
  if swapped_ui:
   b=a._ensure_editor()
   if restore_ed_str:b.set_from_str(restore_ed_str)
 def _compute_steps(b,expr_str,method_idx=0):
  c=False;a=""
  for d in range(2):
   g,h=b._prepare_math_mem(keep=(),swap_ui=(d==1))
   if g:
    c=True
    if not a:a=h
   try:import festep;f=festep.explain_steps(expr_str,env=b.env,method_idx=method_idx,angle_mode=b.angle_mode);b._finish_math_mem(c,restore_ed_str=a);_f(_i+_j+_D+_PACK_MODS);return f
   except MemoryError:
    _f(_B+_G);b._prune_history(keep_full=1,max_len=4);gc.collect()
    if d==1:b._finish_math_mem(True,restore_ed_str=a);return{"has_steps":False,"error":"Out of memory","steps":[],"methods":[]}
   except Exception as e:b._finish_math_mem(c,restore_ed_str=a);return{"has_steps":False,"error":str(e),"steps":[],"methods":[]}
  return{"has_steps":False,"error":"Out of memory","steps":[],"methods":[]}
 def set_theme(a,name):
  b=_L()
  if name in b.THEMES:a.theme_name=name;a.theme=dict(b.THEMES[name]);a.save_session()
 def load_session(a):
  if _ts is None:return
  e=_L()
  try:
   if hasattr(_ts,"recall_value"):
    b=_ts.recall_value("FE_THM")
    if b is not None and int(b)>=1:
     i=int(b)-1
     if 0<=i<len(e.THEME_NAMES):a.theme_name=e.THEME_NAMES[i];a.theme=dict(e.THEMES[a.theme_name])
    c=_ts.recall_value("FE_ANG")
    if c is not None and int(c)in(1,2):a.angle_mode="deg" if int(c)==2 else "rad"
    d=_ts.recall_value("FE_SMP")
    if d is not None and int(d)in(1,2):a.simplify_on=(int(d)==1)
   if hasattr(_ts,"recall_list"):
    l1=_ts.recall_list("L1");l2=_ts.recall_list("L2")
    if l1:a.stats_x=[float(v)for v in l1]
    if l2:a.stats_y=[float(v)for v in l2]
  except Exception:pass
 def save_session(a):
  if _ts is None:return
  try:
   if hasattr(_ts,"store_value"):
    try:b=_L().THEME_NAMES.index(a.theme_name)+1
    except Exception:b=1
    _ts.store_value("FE_THM",b);_ts.store_value("FE_ANG",2 if a.angle_mode=="deg" else 1);_ts.store_value("FE_SMP",1 if a.simplify_on else 2)
   if hasattr(_ts,"store_list"):
    if a.stats_x:_ts.store_list("L1",a.stats_x)
    if a.stats_y:_ts.store_list("L2",a.stats_y)
  except Exception:pass
 def last_ans_str(a):
  if a.history:
   e=a.history[-1]
   if e.get("ok")and e.get("exact"):return e["exact"]
  return None
 def _current_expr_for_tool(a):
  b=a._ensure_editor()
  if not b.is_empty():return b.to_expr_str()
  if a.history:
   e=a.history[-1]
   if e.get("ok")and e.get("exact")and "x" in e["exact"]:return e["exact"]
   if e.get("in_str"):return e["in_str"]
  return "x^3 - 3*x"
 def evaluate_input(a,expr_str,pre_spec=None):
  s=(expr_str or "").strip()
  if not s:return
  a.status_msg="";a.action_row_active=False;a.action_sel=0;m=_I(s,("analyze",))
  if m is not None:a._ensure_editor().reset();a._open_appc_screen("AnalyzeScreen",a,m or a._current_expr_for_tool());return
  if _H(s):a._ensure_editor().reset();a._open_graph(s);return
  a.input_history.append(s)
  if len(a.input_history)>MAX_HISTORY:a.input_history.pop(0)
  h=None;b=pre_spec;i=False
  for j in range(2):
   o,_=a._prepare_math_mem(keep=_j+_D if j==0 else(),swap_ui=(j==1))
   if o:i=True
   try:
    import fecas;h=fecas.eval_cas(s,env=a.env,simplify=a.simplify_on,angle_mode=a.angle_mode,)
    if b is None:b=_safe_spec2d(s)
    if h.get("ok")and h.get("spec2d")is None:h["spec2d"]=_safe_spec2d(h.get("exact")or "")
    h["expr"]=None;break
   except MemoryError:
    _f(_B+_G);a._prune_history(keep_full=1,max_len=4);gc.collect()
    if j==1:i=True;h={"ok":False,"error":"Out of memory — cleared old history"}
   except KeyboardInterrupt:h={"ok":False,"error":"Calculation stopped"};break
   except Exception as e:h={"ok":False,"error":str(e)or "Evaluation error"};break
  if b is None:b=("sym",s)
  a._finish_math_mem(i)
  if h.get("ok"):
   c=h.get("exact")or "";d=h.get("approx")
   if d is not None and str(d).strip()==str(c).strip():d=None
   g=h.get("spec2d")or("sym",c);k=bool(h.get("is_antideriv",False))
   if k and not _n(g)and "+ C" not in c:g=("row",[g,("op","+"),("sym","C")])
   forms=list(h.get("forms")or[])
   if not forms:forms=[("exact",c,g)]
   elif forms[0][1]!=c:forms.insert(0,("exact",c,g))
   if d and not any(f[0]=="decimal" for f in forms):forms.append(("decimal",str(d),("num",str(d))))
   if c:a.env["Ans"]=c
   l={"ok":True,"in_str":s,"in_spec":b,"exact":c,"approx":d,"spec2d":g,"forms":forms,"form_idx":0,"is_antideriv":k,"steps_data":None,"error":None};l["steps_hint"]=a._likely_has_steps(s)
  else:n=h.get("error")or "Error";l={"ok":False,"in_str":s,"in_spec":b,"exact":n,"approx":None,"spec2d":("sym",n),"forms":[],"form_idx":0,"is_antideriv":False,"steps_data":None,"steps_hint":False,"error":n}
  a.history.append(l);a._prune_history(keep_full=3,max_len=MAX_HISTORY);a._ensure_editor().reset();a.answer_focused=True;a.action_row_active=False;a.action_sel=0;gc.collect()
 def _likely_has_steps(c,expr_str):
  a=expr_str.strip().lower()
  for b in("integrate(","int(","diff(","d/dx","limit(","lim(","sum(","taylor(","series(","factor(","solve(","csolve(","partfrac(","quo(","rem(","desolve(","converges(","ioc(","dot(","cross(","proj(","grad(",):
   if b in a:return True
  if "=" in a or "<" in a or ">" in a:return True
  return False
 def _execute_what_next(b,act_code):
  if not b.history:return
  c=b.history[-1];a=c.get("exact")or c.get("in_str")or ""
  if act_code=="steps":b._open_steps_for_latest();return
  if act_code=="graph":b._open_graph(a);return
  if act_code=="analyze":b._open_appc_screen("AnalyzeScreen",b,a);return
  if act_code=="factor":b.evaluate_input("factor("+a+")")
  elif act_code=="solve0":b.evaluate_input("solve("+a+"=0, x)")
  elif act_code=="diff":b.evaluate_input("diff("+a+", x)")
  elif act_code=="integrate":b.evaluate_input("integrate("+a+", x)")
 def _open_steps_for_latest(a):
  if not a.history:a.status_msg="No calculation for steps";return
  b=a.history[-1]
  if b.get("steps_data")is not None:a._open_appc_screen("StepsScreen",a,b["in_str"],custom_result=b["steps_data"])
  else:a._open_appc_screen("StepsScreen",a,b["in_str"])
 def _apply_popover_action(a,action):
  c,b=action;a.popover=None;d=a._ensure_editor();e=bool(a.last_ans_str())
  if c=="wrap":d.wrap_with_func(b,fallback_ans=e);a.answer_focused=False
  elif c=="wrap_x":
   if not d.is_empty():d.wrap_with_func(b,fallback_ans=False)
   elif e:d.set_from_str(b+"(Ans, x)")
   else:d.wrap_with_func(b,fallback_ans=False)
   a.answer_focused=False
  elif c=="wrap_or_fn":d.wrap_with_func(b,fallback_ans=False);a.answer_focused=False
  elif c=="tpl":d.insert_template(b,wrap_existing=True);a.answer_focused=False
  elif c=="sym":
   if hasattr(d,"insert_text"):d.insert_text(b)
   else:
    for g in b:d.handle_key(_s(g),last_ans_str=a.last_ans_str(),history_inputs=a.input_history)
   a.answer_focused=False
  elif c=="insert":
   if d.is_empty():d.set_from_str(b)
   else:d.set_from_str(d.to_expr_str()+b)
   a.answer_focused=False
  elif c=="analyze_or_wrap":
   if not d.is_empty():f=d.to_expr_str();d.reset();a._open_appc_screen("AnalyzeScreen",a,f)
   elif a.last_ans_str():a._open_appc_screen("AnalyzeScreen",a,a._current_expr_for_tool())
   else:d.wrap_with_func("analyze",fallback_ans=False);a.answer_focused=False
  elif c=="screen":
   if b=="graph":a._open_graph(a._current_expr_for_tool())
   elif b=="themes":a._open_apps_screen("ThemesScreen",a)
   elif b=="stats":a._open_appp_screen("StatsScreen")
   elif b=="prob":a._open_appp_screen("ProbScreen")
   elif b=="analyze":a._open_appc_screen("AnalyzeScreen",a,a._current_expr_for_tool())
   elif b=="catalog":a._open_apps_screen("CatalogScreen",a)
   elif b=="packs":a._open_apps_screen("ModeScreen",a,start_sub="packs_direct")
   elif b=="apps_chooser":a._open_appc_screen("AppsChooserScreen",a)
  elif c=="cmd":
   if b=="clear_history":a.history=[];a.input_history=[];a.env={};a.answer_focused=False;a.action_row_active=False;a.status_msg="History cleared";_f(_B)
   elif b=="quit":a.quit_flag=True
 def step_key(a,raw_key):
  c=_s(raw_key)
  if not c:return not a.quit_flag
  if a.screen is None and a.popover is None:
   if c=="2nd":a.second_mod=not a.second_mod;a.alpha_mod=False;return True
   if c=="alpha":a.alpha_mod=not a.alpha_mod;a.second_mod=False;return True
   if a.second_mod:
    a.second_mod=False
    if c in("mode","quit"):a.quit_flag=True;return False
    if c=="neg":c="ans"
    elif c=="enter":c="entry"
    elif c=="sq":c="sqrt"
    elif c=="f4":a._open_popover("f4");return True
  if a.screen is not None:
   try:j=a.screen.step_key(c)
   except MemoryError:a._close_screen();a._prune_history(keep_full=1,max_len=4);_f(_B);a.status_msg="Out of memory";return True
   except Exception as e:a._close_screen();a.status_msg=str(e)[:28];return True
   if j=="back":a._close_screen();return True
   if isinstance(j,str)and j.startswith("analyze:"):a._open_appc_screen("AnalyzeScreen",a,j[8:]);return True
   if isinstance(j,tuple):
    f,b=j
    if f=="back":a._close_screen()
    elif f=="quit":a.quit_flag=True;return False
    elif f=="paste":
     a._close_screen()
     if b:a._ensure_editor().set_from_str(b);a.answer_focused=False
    elif f=="insert":
     a._close_screen();g=a._ensure_editor()
     if b:
      if b.endswith("(")and len(b)>1:g.wrap_with_func(b[:-1],fallback_ans=False)
      elif hasattr(g,"insert_text"):g.insert_text(b)
      elif g.is_empty():g.set_from_str(b)
      else:g.set_from_str(g.to_expr_str()+b)
      a.answer_focused=False
    elif f=="open_form":g=a._ensure_editor();q=g.to_expr_str()if not g.is_empty()else "";a._open_appc_screen("AppsFormScreen",a,b,prefill_f=q)
    elif f=="app_result":a._close_screen();a._add_app_result(b)
    elif f=="graph":a._open_graph(b)
    elif f=="graph_fit":
     xs,ys,h=b;r=[(xs[i],ys[i])for i in range(min(len(xs),len(ys)))];a._open_graph(h or "0",mode="func",points=r)
     if not h and a.screen is not None:a.screen.set_points(xs,ys,fit_expr=None)
   return not a.quit_flag
  if a.popover is not None:
   j=a.popover.step_key(c)
   if j is not None:
    f,b=j
    if f=="close":
     a.popover=None
     if _p()>=0:_f(("feapps",))
    elif f=="switch_menu":a._open_popover(b)
    elif f=="pick":a._apply_popover_action(b)
   return not a.quit_flag
  g=a._ensure_editor();a.status_msg=""
  if c=="quit":a.quit_flag=True;return False
  if c=="mode":a._open_apps_screen("ModeScreen",a);return True
  if c=="math":a._open_popover("math");return True
  if c in("f1","f2","f3","f5"):a._open_popover(c);return True
  if c=="f4":
   if g.is_empty()and a.answer_focused and a.history:
    o=a.history[-1];k=o.get("forms")or[]
    if len(k)>1:o["form_idx"]=(o.get("form_idx",0)+1)%len(k);s,t,u=k[o["form_idx"]];a.status_msg="Form: "+s;return True
   a._open_popover("f4");return True
  if a.action_row_active and a.history:
   p=_x(a.history[-1])
   if c=="right":a.action_sel=(a.action_sel+1)%len(p);return True
   if c=="left":
    if a.action_sel>0:a.action_sel-=1
    else:a.action_row_active=False
    return True
   if c=="enter":l=p[a.action_sel][1];a.action_row_active=False;a._execute_what_next(l);return True
   if c=="clear":a.action_row_active=False;return True
   if c in("up","down"):a.action_row_active=False
   else:a.action_row_active=False
  if c=="right" and g.is_empty()and a.answer_focused and a.history:a.action_row_active=True;a.action_sel=0;return True
  if c=="enter":
   if g.is_empty():
    if a.answer_focused and a.history:a._open_steps_for_latest()
    return True
   m=g.to_expr_str();n=g.to_2d_spec(show_caret=False);a.evaluate_input(m,pre_spec=n);return True
  if c=="clear":
   if not g.is_empty():g.reset();return True
   if a.answer_focused:a.answer_focused=False;a.action_row_active=False;return True
   return True
  d=g.handle_key(c,last_ans_str=a.last_ans_str(),history_inputs=a.input_history,)
  if d=="open_history":a._open_apps_screen("HistoryScreen",a);return True
  if d=="open_search":a._open_apps_screen("CatalogScreen",a);return True
  if d=="clear_ans":a.answer_focused=False;a.action_row_active=False;return True
  if d in("submit","eval"):
   if not g.is_empty():a.evaluate_input(g.to_expr_str(),pre_spec=g.to_2d_spec(show_caret=False))
   return True
  if d=="enter_empty":
   if a.answer_focused and a.history:a._open_steps_for_latest()
   return True
  if d=="action_row":
   if a.answer_focused and a.history:a.action_row_active=True;a.action_sel=0
   return True
  if not g.is_empty():a.answer_focused=False;a.action_row_active=False
  elif c=="up":a._open_apps_screen("HistoryScreen",a)
  elif c=="down":a._open_apps_screen("CatalogScreen",a)
  return not a.quit_flag
 def _add_app_result(c,payload):
  a=payload.get("exact")or "";b=payload.get("approx");d=payload.get("spec2d")or _safe_spec2d(a);forms=list(payload.get("forms")or[])
  if not forms:forms=[("exact",a,d)]
  elif forms[0][1]!=a:forms.insert(0,("exact",a,d))
  if b and not any(f[0]=="decimal" for f in forms):forms.append(("decimal",str(b),("num",str(b))))
  if a:c.env["Ans"]=a
  e={"ok":True,"in_str":payload.get("in_str",""),"in_spec":payload.get("in_spec"),"exact":a,"approx":b,"spec2d":d,"forms":forms,"form_idx":0,"is_antideriv":False,"steps_data":payload.get("steps_data"),"steps_hint":True,"error":None};c.history.append(e);c._prune_history(keep_full=3,max_len=MAX_HISTORY);c._ensure_editor().reset();c.answer_focused=True;c.action_row_active=False
 def render(a):
  b=_L()
  if a.screen is not None:
   try:a.screen.render()
   except Exception as e:c=a.theme;b.clear(c["bg"]);b.draw_chrome_header("ERROR","FlowEvo",c);b.draw_text(12,80,str(e)[:42],c["error"],"sm");b.draw_softkeys(["","","","","back"],-1,c);b.flush()
   return
  a._render_home()
  if a.popover is not None:a.popover.render_over()
  b.flush()
 def _render_home(a):
  n=_L();q=a._ensure_editor();j=a.theme;n.clear(j["bg"]);v="DEG" if a.angle_mode=="deg" else "RAD";r="EXACT" if a.simplify_on else "RAW";o=a.status_msg if a.status_msg else(v+"  "+r);i="2nd" if a.second_mod else("ALPHA" if a.alpha_mod else "FlowEvo");n.draw_chrome_header(o,i,j);k="Sym"
  if q.is_empty()and a.answer_focused and a.history:
   s=a.history[-1].get("forms")or[]
   if len(s)>1:k="forms"
  f=-1
  if a.popover is not None:t={"f1":0,"f2":1,"f3":2,"f4":3,"f5":4};f=t.get(a.popover.menu_id,-1)
  n.draw_softkeys(["Alg","Calc","Trig",k,"more"],f,j);g=None
  if not q.is_empty():
   if hasattr(q,"active_hint"):
    try:g=q.active_hint()
    except Exception:g=None
   if not g:g=_K().lookup_hint(q.to_expr_str())
  l=13 if g else 0
  if q.is_empty():h=None;m=0;p=14;b=22 if(a.answer_focused and a.history)else 28
  else:h=q.to_2d_spec(show_caret=(a.popover is None and not a.action_row_active));_,_,m,p=n.fit_layout_2d(h,SCREEN_W-24,"md");b=max(28,min(68,p+12))
  c=SOFTKEY_Y-l-b-3;d=HEADER_H+2;e=c-3
  if not a.history:a._render_welcome_stage(d,e,j)
  elif a.answer_focused and q.is_empty():a._render_answer_focus_stage(d,e,j)
  else:a._render_history_stage(d,e,j)
  n.fill_rrect(6,c,SCREEN_W-12,b,5,j["card_bg"]);u=j["accent"]if(not q.is_empty()or not a.answer_focused)else j["border"];n.draw_rrect(6,c,SCREEN_W-12,b,5,u)
  if q.is_empty():
   if not a.action_row_active:n.fill_rect(14,c+4,2,b-8,j["accent"])
   w="Type math, or press F1-F5 / math"
   if a.answer_focused and a.history:w="enter: steps   \u25b6: actions   or type..."
   n.draw_text(21,c+(b-n.line_height("sm"))//2,w,j["muted"],"sm")
  else:
   n.set_clip(9,c+1,SCREEN_W-18,b-2);y=c+max(3,(b-p)//2);x=12
   if m>SCREEN_W-24:x=SCREEN_W-12-m
   n.draw_spec2d_top(h,x,y,max(m,SCREEN_W-24),j["fg"],j,pref_size="md",align="left");n.clear_clip()
  if g:z=SOFTKEY_Y-l-1;n.draw_text(8,z+1,g[:52],j["muted"],"sm",max_w=SCREEN_W-16)
 def _render_welcome_stage(c,y0,y1,th):b=_L();a=(y0+y1)//2;b.draw_text(SCREEN_W//2,a-26,"FlowEvo",th["accent"],"lg",bold=True,align="center");b.draw_text(SCREEN_W//2,a-6,"Type math as it looks.",th["fg"],"md",align="center");b.draw_text(SCREEN_W//2,a+12,"Exact answers & textbook steps.",th["muted"],"sm",align="center");b.draw_text(SCREEN_W//2,a+28,"\u25b2 history   \u25bc search   math templates",th["muted"],"sm",align="center")
 def _render_answer_focus_stage(f,y0,y1,th):
  ui=_L();g=f.history[-1];a=y0+2
  if len(f.history)>=2 and(y1-y0)>155:
   l=f.history[-2];d=26;D=l.get("in_spec")or _safe_spec2d(l["in_str"]);A=l.get("spec2d")or _safe_spec2d(l.get("exact",""));K,_=ui.layout_2d_fit(D,145,d-4,preferred="xs");H,_=ui.layout_2d_fit(A,145,d-4,preferred="xs")
   if K.h<=d-2:ui.draw_2d_top(10,a+(d-K.h)//2,K,th["muted"],th)
   else:ui.draw_text(10,a+8,l["in_str"][:24],th["muted"],"sm",max_w=145)
   if H.h<=d-2:ui.draw_2d_top(max(162,SCREEN_W-10-H.w),a+(d-H.h)//2,H,th["muted"],th)
   else:ui.draw_text(SCREEN_W-10,a+8,(l.get("exact")or "")[:22],th["muted"],"sm",align="right",max_w=145)
   a+=d+2;ui.draw_line(10,a,SCREEN_W-10,a,th["border"]);a+=4
  k=18;r=16;b=y1-k-r-4;s=g.get("in_spec")or _safe_spec2d(g["in_str"]);_,_,_,O=ui.fit_layout_2d(s,SCREEN_W-24,"md");t=min(O,36);ui.set_clip(8,a,SCREEN_W-16,t+4);ui.draw_spec2d_top(s,12,a,SCREEN_W-24,th["muted"],th,pref_size="md",align="center");ui.clear_clip();a+=t+4;o=g.get("forms")or[];v=g.get("form_idx",0)
  if o and 0<=v<len(o):m,n,h=o[v]
  else:m="exact";n=g.get("exact","");h=g.get("spec2d")or _safe_spec2d(n)
  p=g.get("approx");x=14 if(p and v==0)else 0;e=max(24,b-a-x-4)
  if not g.get("ok"):
   j=ui.wrap_text(g.get("error","Error"),SCREEN_W-32,"md");L=a+max(4,(e-len(j)*16)//2)
   for P in j[:3]:ui.draw_text(SCREEN_W//2,L,P,th["error"],"md",align="center");L+=16
  else:
   y,V=ui.layout_2d_fit(h,SCREEN_W-24,max(20,e),preferred="lg");M=a+max(0,(e-y.h)//2);Q=max(10,(SCREEN_W-y.w)//2);ui.set_clip(6,a,SCREEN_W-12,e+4);ui.draw_2d_top(Q,M,y,th["fg"],th);ui.clear_clip()
   if p and v==0:B="\u2248 "+str(p);ui.draw_text(SCREEN_W//2,M+y.h+3,B,th["muted"],"sm",align="center")
  if g.get("ok"):
   cy=b;chips=[]
   if len(o)>1:chips.append((m,"F4",False))
   if g.get("steps_hint")or g.get("steps_data")is not None:chips.append(("steps","enter",True))
   if chips:
    w=[ui.draw_chip(-1,cy,c[0],c[1],th,active=c[2])for c in chips];C=sum(w)+8*(len(chips)-1);N=(SCREEN_W-C)//2
    for i,(R,S,E)in enumerate(chips):ui.draw_chip(N,cy,R,S,th,active=E);N+=w[i]+8
   I=b+r+2;z=_x(g);ui.draw_text(10,I+3,"\u25b6",th["accent"]if f.action_row_active else th["muted"],"sm");F=22;u=0
   if f.action_row_active and f.action_sel>=3:u=f.action_sel-2
   for i in range(u,len(z)):
    G,_=z[i];J=ui.text_width(G,"sm",bold=True)+12
    if F+J>SCREEN_W-8:break
    q=f.action_row_active and(i==f.action_sel);T=th["accent"]if q else th.get("tile_bg",th["card_bg"]);U=th["sel_fg"]if q else th["fg"];ui.fill_rrect(F,I,J,15,6,T)
    if not q:ui.draw_rrect(F,I,J,15,6,th["border"])
    ui.draw_text(F+6,I+3,G,U,"sm",bold=True);F+=J+5
 def _render_history_stage(p,y0,y1,th):
  l=_L();m=y1-y0
  if m<24:return
  a=y1-2
  for f in reversed(p.history[-6:]):
   h=f.get("in_spec")or _safe_spec2d(f["in_str"]);g=f.get("spec2d")or _safe_spec2d(f.get("exact",""));c,_=l.layout_2d_fit(h,SCREEN_W-24,30,preferred="sm");b,_=l.layout_2d_fit(g,SCREEN_W-24,38,preferred="md");d=f.get("approx");n=12 if d else 0;e=c.h+4+b.h+n+10
   if a-e<y0:
    if a==y1-2:e=a-y0
    else:break
   i=a-e;l.set_clip(6,max(y0,i),SCREEN_W-12,min(e,a-max(y0,i)));l.draw_2d_top(10,i+2,c,th["muted"],th);j=i+2+c.h+3;k=th["fg"]if f.get("ok")else th["error"];q=max(10,SCREEN_W-12-b.w);l.draw_2d_top(q,j,b,k,th)
   if d:o="\u2248 "+str(d);l.draw_text(SCREEN_W-12,j+b.h+1,o,th["muted"],"sm",align="right")
   l.clear_clip();l.draw_line(10,a-1,SCREEN_W-10,a-1,th["border"]);a=i-2
 def run(a):
  a.render()
  while not a.quit_flag:
   try:b=_L().read_key(True)
   except KeyboardInterrupt:break
   if not b:continue
   c=a.step_key(b)
   if not c or a.quit_flag:break
   a.render()
def main():a=FlowEvoApp();a.run()
if __name__=="__main__":main()

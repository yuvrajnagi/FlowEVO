import gc;import sys;SCREEN_W=320;SCREEN_H=240;HEADER_H=16;SOFTKEY_Y=222;MAX_HISTORY=16;_c=("fecas","fesimp","fefac","fealg","fediff","fecalc","felim");_b=("fefmt","feparse","febase","fecore");_d=("festep","festfac","festalg","festcal","festlim");_i=("fegrph","fegrx","fegrut");_o=("fepop","feapps","feappc","feappp");_f=("fepksr","fepkvc","fepkde","fepkst");_j=("fectrl","fehome","fe2d","feedp","feedit","feplt","feui");_m=_c+_b+_d+_i+_o+_f+("fenum","fectrl")
def _q():import feui;return feui
def _g():
 a=getattr(gc,"mem_free",None)
 if a is None:return-1
 try:return int(a())
 except Exception:return-1
def _a(names,keep=()):
 a=False
 for m in names:
  if m not in keep and sys.modules.get(m)is not None:del sys.modules[m];a=True
 if a:gc.collect()
 return a
def _n(a):
 if not a:return ""
 b=_q()
 try:
  k=b.normalize_key(a)
  if k:return k
 except Exception:pass
 return str(a)
def _p(a):import fehome;r=fehome.context_actions_for(a);_a(("fehome",));return r
class FlowEvoApp:
 def __init__(a):b=_q();a.theme_name=b.THEME_NAMES[0];a.theme=dict(b.THEMES[a.theme_name]);a.angle_mode="rad";a.simplify_on=True;a.env={};a.history=[];a.input_history=[];a.stats_x=[];a.stats_y=[];import feedit;a.editor=feedit.MathEditor();a._saved_ed="";a.quit_flag=False;a.status_msg="";a.second_mod=False;a.alpha_mod=False;a.answer_focused=False;a.action_row_active=False;a.action_sel=0;a.hist_scroll=0;a.screen=None;a.popover=None;a.load_session()
 def _evict_heavy(a):_a(_m)
 def _ensure_editor(a):
  if a.editor is None:
   import feedit;a.editor=feedit.MathEditor()
   if a._saved_ed:a.editor.set_from_str(a._saved_ed);a._saved_ed=""
  return a.editor
 def _stash_editor_if_low_mem(a):
  if _g()>=0:
   if a.editor is not None:a._saved_ed="" if a.editor.is_empty()else a.editor.to_expr_str();a.editor=None
   _a(("feedit","feedp"))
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
  b=sys.modules.get("fefmt")or sys.modules.get("feparse")
  for k in list(a.env.keys()):
   v=a.env[k]
   if v is None or isinstance(v,(str,int,float)):continue
   try:a.env[k]=b.to_str(v)if b is not None else str(v)
   except Exception:a.env[k]=str(v)
 def _close_screen(a):
  a.screen=None;_a(_i+("feappc","feappp")+_d+_f+("fenum",))
  if _g()>=0:_a(_c+_b+("fepop","feapps","fehome","fe2d","feedp","fectrl"))
 def _open_popover(a,menu_id):a._stash_editor_if_low_mem();_a(("fehome","fe2d","feedp","fectrl")+_i+_d+_c+("feapps","feappc","feappp")+_f+("fenum",));import fepop;a.popover=fepop.PopoverMenu(a,menu_id)
 def _open_graph(a,expr_str,mode=None,points=None):a.screen=a.popover=None;a._prune_history(keep_full=2);a._stash_editor_if_low_mem();_a(("fehome","fe2d","feedp","fectrl")+_d+_c+_b+_o+_f);import fegrph;a.screen=fegrph.GraphScreen(a,expr_str)if(mode is None and points is None)else fegrph.GraphScreen(a,expr_str,mode=mode,points=points)
 def _open_mod_screen(a,mod,cls_name,args,kwargs,stash=True,ev=()):
  a.screen=a.popover=None
  if stash:a._stash_editor_if_low_mem()
  _a(("fehome","fe2d","feedp","fectrl")+ev);m=__import__(mod);a.screen=getattr(m,cls_name)(*args,**kwargs)
 def _open_appc_screen(a,cls_name,*args,**kwargs):a._open_mod_screen("feappc",cls_name,args,kwargs,cls_name!="AppsFormScreen",_i+("fepop","feapps","feappp")+_f)
 def _open_appp_screen(a,cls_name):a._open_mod_screen("feappp",cls_name,(a,),{},True,_i+_d+_c+_b+("fepop","feapps","feappc"))
 def _open_apps_screen(a,cls_name,*args,**kwargs):a._open_mod_screen("feapps",cls_name,args,kwargs,True,_i+_d+_c+_b+("fepop","feappc","feappp")+_f+("fenum",))
 def _prepare_math_mem(b,keep=(),swap_ui=False):
  c=_g()>=0;b._prune_history(keep_full=2 if(swap_ui or c)else 3);_a(_m,keep=keep)
  if swap_ui or c:
   a=""
   if b.editor is not None:
    if not b.editor.is_empty():a=b.editor.to_expr_str()
    b.editor=None
   b._saved_ed=a;_a(_j,keep=keep);return True,a
  return False,""
 def _finish_math_mem(a,swapped_ui,restore_ed_str=""):
  a._normalize_env()
  if swapped_ui or _g()>=0:_a(_c+_b+_d+_f+("fenum","feappc","fectrl"))
  if restore_ed_str:a._ensure_editor().set_from_str(restore_ed_str)
  elif swapped_ui and _g()<0:a._ensure_editor()
 def _compute_steps(b,expr_str,method_idx=0,known_ans=None):
  c,a=False,""
  for d in range(2):
   g,h=b._prepare_math_mem(keep=(),swap_ui=(d==1))
   if g:
    c=True
    if not a:a=h
   try:import festep;f=festep.explain_steps(expr_str,env=b.env,method_idx=method_idx,angle_mode=b.angle_mode,known_ans=known_ans);b._finish_math_mem(c,restore_ed_str=a);_a(_d+_c+_b+_f+("fenum",));return f
   except MemoryError:
    _a(_m+_j);b._prune_history(keep_full=1,max_len=4);gc.collect()
    if d==1:b._finish_math_mem(True,restore_ed_str=a);return{"has_steps":False,"error":"Out of memory","steps":[],"methods":[]}
   except Exception as e:b._finish_math_mem(c,restore_ed_str=a);return{"has_steps":False,"error":str(e),"steps":[],"methods":[]}
  return{"has_steps":False,"error":"Out of memory","steps":[],"methods":[]}
 def _run_application(a,aid,vals):
  g,_=a._prepare_math_mem(keep=(),swap_ui=True)
  try:
   import fectrl;b=fectrl.prepare_application(aid,vals,a.env,a.angle_mode,allow_defer=True);_a(("fectrl","feappc","fenum")+_c+_b)
   if b.get("need_solve"):import fecas;f=fecas.eval_cas(b["need_solve"],env=a.env,simplify=True,angle_mode=a.angle_mode,want_forms=False);h=f.get("exact")if f.get("ok")else "";_a(_c+_b);import fectrl;b=fectrl.prepare_application(aid,vals,a.env,a.angle_mode,solve_exact=h);_a(("fectrl","fenum")+_c+_b)
   if not b.get("ok"):a._finish_math_mem(g);a.status_msg=b.get("error","Check inputs")[:28];return
   import fecas;c=fecas.eval_cas(b["cmd"],env=a.env,simplify=True,angle_mode=a.angle_mode);c["expr"]=None;_a(_c+_b);i=a._compute_steps(b["cmd"],0,known_ans=c.get("exact")if c.get("ok")else None);import fectrl;d=fectrl.finish_application(b,c,i,a.env,a.angle_mode)
   if d.get("ok"):fectrl.add_app_result(a,d)
   else:a.status_msg=d.get("error","Check inputs")[:28]
   _a(("fectrl","fenum"));a._finish_math_mem(g)
  except MemoryError:_a(_m+_j);a._prune_history(keep_full=1,max_len=4);gc.collect();a._finish_math_mem(True);a.status_msg="Out of memory"
  except Exception as e:a._finish_math_mem(g);a.status_msg=str(e)[:28]
 def set_theme(a,name):import fectrl;fectrl.set_theme(a,name);_a(("fectrl",))
 def load_session(a):import fectrl;fectrl.load_session(a);_a(("fectrl",))
 def save_session(a):import fectrl;fectrl.save_session(a);_a(("fectrl",))
 def last_ans_str(a):
  if a.history and a.history[-1].get("ok")and a.history[-1].get("exact"):return a.history[-1]["exact"]
  return None
 def _current_expr_for_tool(a):
  if a.editor is not None and not a.editor.is_empty():return a.editor.to_expr_str()
  if a._saved_ed:return a._saved_ed
  if a.history:
   e=a.history[-1]
   if e.get("ok")and e.get("exact")and "x" in e["exact"]:return e["exact"]
   if e.get("in_str"):return e["in_str"]
  return "x^3 - 3*x"
 def evaluate_input(b,expr_str,pre_spec=None):
  s=(expr_str or "").strip()
  if not s:return
  import fectrl;g=fectrl.preprocess_eval(b,s);_a(("fectrl",))
  if g:return
  f,c,d=None,pre_spec,False;i=_g()>=0
  for a in range(2):
   h=("fecas",)if(a==0 and i)else((_c+_b)if a==0 else());j,_=b._prepare_math_mem(keep=h,swap_ui=(a==1))
   if j:d=True
   try:
    import fecas;f=fecas.eval_cas(s,env=b.env,simplify=b.simplify_on,angle_mode=b.angle_mode)
    if c is None:c=f.get("in_spec")or("sym",s)
    f["expr"]=None;break
   except MemoryError:
    _a(_m+_j);b._prune_history(keep_full=1,max_len=4);gc.collect()
    if a==1:d=True;f={"ok":False,"error":"Out of memory - cleared old history"}
   except KeyboardInterrupt:f={"ok":False,"error":"Calculation stopped"};break
   except Exception as e:f={"ok":False,"error":str(e)or "Evaluation error"};break
  b._finish_math_mem(d);import fectrl;fectrl.record_eval_result(b,s,f,c);_a(("fectrl",))
 def _open_steps_for_latest(a):
  if not a.history:a.status_msg="No calculation for steps";return
  c=a.history[-1];b=c.get("steps_data")
  if b is None:d=c.get("exact")if c.get("ok")else None;b=a._compute_steps(c["in_str"],0,known_ans=d);c["steps_data"]=b
  a._open_appc_screen("StepsScreen",a,c["in_str"],custom_result=b)
 def _execute_what_next(a,act_code):import fehome;r=fehome.execute_what_next(a,act_code);_a(("fehome",));return r
 def _apply_popover_action(a,action):import fehome;r=fehome.apply_popover_action(a,action);_a(("fehome",));return r
 def step_key(a,raw_key):
  b=_n(raw_key)
  if not b:return not a.quit_flag
  if a.screen is None and a.popover is None:
   if b=="2nd":a.second_mod,a.alpha_mod=not a.second_mod,False;return True
   if b=="alpha":a.alpha_mod,a.second_mod=not a.alpha_mod,False;return True
   if a.second_mod:
    a.second_mod=False
    if b in("mode","quit"):a.quit_flag=True;return False
    if b=="f4":a._open_popover("f4");return True
    b={"neg":"ans","enter":"entry","sq":"sqrt"}.get(b,b)
  if a.screen is not None:import fectrl;r=fectrl.handle_screen_key(a,b);_a(("fectrl",));return r
  if a.popover is not None:
   e=a.popover.step_key(b)
   if e is not None:
    d,c=e
    if d=="close":
     a.popover=None
     if _g()>=0:_a(("fepop","feapps"))
    elif d=="switch_menu":a._open_popover(c)
    elif d=="pick":a._apply_popover_action(c)
   return not a.quit_flag
  import fehome;r=fehome.step_home_key(a,b);_a(("fehome",));return r
 def render(a):
  b=_q()
  if a.screen is not None:
   try:a.screen.render()
   except Exception as e:c=a.theme;b.clear(c["bg"]);b.draw_chrome_header("ERROR","FlowEvo",c);b.draw_text(12,80,str(e)[:42],c["error"],"sm");b.draw_softkeys(["","","","","back"],-1,c);b.flush()
   if _g()>=0:_a(("fe2d","feedp"))
   return
  import fehome;fehome.render_home(a)
  if a.popover is not None:a.popover.render_over()
  b.flush();_a(("fehome","fectrl","feedp"))
  if _g()>=0:_a(("fe2d",))
 def run(a):
  a.render()
  while not a.quit_flag:
   try:b=_q().read_key(True)
   except KeyboardInterrupt:break
   if not b:continue
   if not a.step_key(b)or a.quit_flag:break
   a.render()
def main():FlowEvoApp().run()
if __name__=="__main__":main()

import feui as _ui_mod;SCREEN_W=320;HEADER_H=16;SOFTKEY_Y=222
def context_actions_for(entry):
 b=(entry.get("exact")or "").strip();d=(entry.get("in_str")or "").strip().lower();c="x" in b;e="x" in d;a=[]
 if c and "=" not in b and "does not exist" not in b.lower()and "diverges" not in b.lower():
  if not d.startswith("factor("):a.append(("Factor","factor"))
  a.extend([("Solve = 0","solve0"),("Graph","graph"),("Derivative","diff"),("Integrate","integrate"),("Steps","steps"),("Analyze","analyze")])
 else:
  a.append(("Steps","steps"))
  if e:a.extend([("Graph","graph"),("Analyze","analyze")])
  a.extend([("Factor","factor"),("Derivative","diff"),("Integrate","integrate")])
 return a
_d=context_actions_for
def execute_what_next(app,act_code):
 if not app.history:return
 b=app.history[-1];a=b.get("exact")or b.get("in_str")or ""
 if act_code=="steps":app._open_steps_for_latest()
 elif act_code=="graph":app._open_graph(a)
 elif act_code=="analyze":app._open_appc_screen("AnalyzeScreen",app,a)
 elif act_code=="factor":app.evaluate_input("factor("+a+")")
 elif act_code=="solve0":app.evaluate_input("solve("+a+"=0, x)")
 elif act_code=="diff":app.evaluate_input("diff("+a+", x)")
 elif act_code=="integrate":app.evaluate_input("integrate("+a+", x)")
def apply_popover_action(app,action):
 b,a=action;app.popover=None;c=app._ensure_editor();d=bool(app.last_ans_str())
 if b=="wrap":c.wrap_with_func(a,fallback_ans=d);app.answer_focused=False
 elif b=="wrap_x":
  if not c.is_empty():c.wrap_with_func(a,fallback_ans=False)
  elif d:c.set_from_str(a+"(Ans, x)")
  else:c.wrap_with_func(a,fallback_ans=False)
  app.answer_focused=False
 elif b=="wrap_or_fn":c.wrap_with_func(a,fallback_ans=False);app.answer_focused=False
 elif b=="tpl":c.insert_template(a,wrap_existing=True);app.answer_focused=False
 elif b=="sym":
  if hasattr(c,"insert_text"):c.insert_text(a)
  else:
   for f in a:c.handle_key(_ui_mod.normalize_key(f),last_ans_str=app.last_ans_str(),history_inputs=app.input_history)
  app.answer_focused=False
 elif b=="insert":c.set_from_str(a if c.is_empty()else(c.to_expr_str()+a));app.answer_focused=False
 elif b=="analyze_or_wrap":
  if not c.is_empty():e=c.to_expr_str();c.reset();app._open_appc_screen("AnalyzeScreen",app,e)
  elif app.last_ans_str():app._open_appc_screen("AnalyzeScreen",app,app._current_expr_for_tool())
  else:c.wrap_with_func("analyze",fallback_ans=False);app.answer_focused=False
 elif b=="screen":
  if a=="graph":app._open_graph(app._current_expr_for_tool())
  elif a=="themes":app._open_apps_screen("ThemesScreen",app)
  elif a=="stats":app._open_appp_screen("StatsScreen")
  elif a=="prob":app._open_appp_screen("ProbScreen")
  elif a=="analyze":app._open_appc_screen("AnalyzeScreen",app,app._current_expr_for_tool())
  elif a=="catalog":app._open_apps_screen("CatalogScreen",app)
  elif a=="packs":app._open_apps_screen("ModeScreen",app,start_sub="packs_direct")
  elif a=="apps_chooser":app._open_appc_screen("AppsChooserScreen",app)
 elif b=="cmd":
  if a=="clear_history":app.history=[];app.input_history=[];app.env={};app.answer_focused=False;app.action_row_active=False;app.status_msg="History cleared";app._evict_heavy()
  elif a=="quit":app.quit_flag=True
def step_home_key(app,key):
 d=app._ensure_editor();app.status_msg=""
 if key=="quit":app.quit_flag=True;return False
 if key=="mode":app._open_apps_screen("ModeScreen",app);return True
 if key=="math":app._open_popover("math");return True
 if key in("f1","f2","f3","f5"):app._open_popover(key);return True
 if key=="f4":
  if d.is_empty()and app.answer_focused and app.history:
   e=app.history[-1];b=e.get("forms")or[]
   if len(b)>1:e["form_idx"]=(e.get("form_idx",0)+1)%len(b);app.status_msg="Form: "+b[e["form_idx"]][0];return True
  app._open_popover("f4");return True
 if app.action_row_active and app.history:
  f=context_actions_for(app.history[-1])
  if key=="right":app.action_sel=(app.action_sel+1)%len(f);return True
  if key=="left":
   if app.action_sel>0:app.action_sel-=1
   else:app.action_row_active=False
   return True
  if key=="enter":c=f[app.action_sel][1];app.action_row_active=False;execute_what_next(app,c);return True
  if key=="clear":app.action_row_active=False;return True
  app.action_row_active=False
 if key=="right" and d.is_empty()and app.answer_focused and app.history:app.action_row_active=True;app.action_sel=0;return True
 if key=="enter":
  if d.is_empty():
   if app.answer_focused and app.history:app._open_steps_for_latest()
   return True
  app.evaluate_input(d.to_expr_str(),pre_spec=d.to_2d_spec(show_caret=False));return True
 if key=="clear":
  if not d.is_empty():d.reset()
  elif app.answer_focused:app.answer_focused=False;app.action_row_active=False
  return True
 a=d.handle_key(key,last_ans_str=app.last_ans_str(),history_inputs=app.input_history)
 if a=="open_history":app._open_apps_screen("HistoryScreen",app);return True
 if a=="open_search":app._open_apps_screen("CatalogScreen",app);return True
 if a=="clear_ans":app.answer_focused=False;app.action_row_active=False;return True
 if a in("submit","eval"):
  if not d.is_empty():app.evaluate_input(d.to_expr_str(),pre_spec=d.to_2d_spec(show_caret=False))
  return True
 if a=="enter_empty":
  if app.answer_focused and app.history:app._open_steps_for_latest()
  return True
 if a=="action_row":
  if app.answer_focused and app.history:app.action_row_active=True;app.action_sel=0
  return True
 if not d.is_empty():app.answer_focused=False;app.action_row_active=False
 elif key=="up":app._open_apps_screen("HistoryScreen",app)
 elif key=="down":app._open_apps_screen("CatalogScreen",app)
 return not app.quit_flag
def render_home(app):
 n=_ui_mod;r=app._ensure_editor()if(app.editor is not None or app._saved_ed)else None;b=True if r is None else r.is_empty();j=app.theme;n.clear(j["bg"]);s="DEG" if app.angle_mode=="deg" else "RAD";q="EXACT" if app.simplify_on else "RAW";o=app.status_msg if app.status_msg else(s+"  "+q);i="2nd" if app.second_mod else("ALPHA" if app.alpha_mod else "FlowEvo");n.draw_chrome_header(o,i,j);k="Sym"
 if b and app.answer_focused and app.history:
  if len(app.history[-1].get("forms")or[])>1:k="forms"
 h={"f1":0,"f2":1,"f3":2,"f4":3,"f5":4}.get(app.popover.menu_id,-1)if app.popover else-1;n.draw_softkeys(["Alg","Calc","Trig",k,"more"],h,j);f=None
 if not b:
  if hasattr(r,"active_hint"):
   try:f=r.active_hint()
   except Exception:f=None
  if not f:import feedit;f=feedit.lookup_hint(r.to_expr_str())
 l=13 if f else 0
 if b:g,m,p=None,0,14;a=22 if(app.answer_focused and app.history)else 28
 else:g=r.to_2d_spec(show_caret=(app.popover is None and not app.action_row_active));_,_,m,p=n.fit_layout_2d(g,SCREEN_W-24,"md");a=max(28,min(68,p+12))
 c=SOFTKEY_Y-l-a-3;d,e=HEADER_H+2,c-3
 if not app.history:_c(d,e,j)
 elif app.answer_focused and b:_a(app,d,e,j)
 else:_b(app,d,e,j)
 n.fill_rrect(6,c,SCREEN_W-12,a,5,j["card_bg"]);n.draw_rrect(6,c,SCREEN_W-12,a,5,j["accent"]if(not b or not app.answer_focused)else j["border"])
 if b:
  if not app.action_row_active:n.fill_rect(14,c+4,2,a-8,j["accent"])
  t="enter: steps   \u25b6: actions   or type..." if(app.answer_focused and app.history)else "Type math, or press F1-F5 / math";n.draw_text(21,c+(a-n.line_height("sm"))//2,t,j["muted"],"sm")
 else:n.set_clip(9,c+1,SCREEN_W-18,a-2);u=c+max(3,(a-p)//2);v=(SCREEN_W-12-m)if m>SCREEN_W-24 else 12;n.draw_spec2d_top(g,v,u,max(m,SCREEN_W-24),j["fg"],j,pref_size="md",align="left");n.clear_clip()
 if f:n.draw_text(8,SOFTKEY_Y-l,f[:52],j["muted"],"sm",max_w=SCREEN_W-16)
def _c(d,e,b):c=_ui_mod;a=(d+e)//2;c.draw_text(SCREEN_W//2,a-26,"FlowEvo",b["accent"],"lg",bold=True,align="center");c.draw_text(SCREEN_W//2,a-6,"Type math as it looks.",b["fg"],"md",align="center");c.draw_text(SCREEN_W//2,a+12,"Exact answers & textbook steps.",b["muted"],"sm",align="center");c.draw_text(SCREEN_W//2,a+28,"\u25b2 history   \u25bc search   math templates",b["muted"],"sm",align="center")
def _a(m,H,I,th):
 ui=_ui_mod;f=m.history[-1];a=H+2
 if len(m.history)>=2 and(I-H)>155:
  j=m.history[-2];d=26;z=j.get("in_spec")or("sym",j["in_str"]);y=j.get("spec2d")or("sym",j.get("exact",""));G,_=ui.layout_2d_fit(z,145,d-4,preferred="xs");D,_=ui.layout_2d_fit(y,145,d-4,preferred="xs")
  if G.h<=d-2:ui.draw_2d_top(10,a+(d-G.h)//2,G,th["muted"],th)
  else:ui.draw_text(10,a+8,j["in_str"][:24],th["muted"],"sm",max_w=145)
  if D.h<=d-2:ui.draw_2d_top(max(162,SCREEN_W-10-D.w),a+(d-D.h)//2,D,th["muted"],th)
  else:ui.draw_text(SCREEN_W-10,a+8,(j.get("exact")or "")[:22],th["muted"],"sm",align="right",max_w=145)
  a+=d+2;ui.draw_line(10,a,SCREEN_W-10,a,th["border"]);a+=4
 b=I-38;q=f.get("in_spec")or("sym",f["in_str"]);_,_,_,M=ui.fit_layout_2d(q,SCREEN_W-24,"md");r=min(M,36);ui.set_clip(8,a,SCREEN_W-16,r+4);ui.draw_spec2d_top(q,12,a,SCREEN_W-24,th["muted"],th,pref_size="md",align="center");ui.clear_clip();a+=r+4;n=f.get("forms")or[];s=f.get("form_idx",0)
 if n and 0<=s<len(n):k,l,g=n[s]
 else:k,l="exact",f.get("exact","");g=f.get("spec2d")or("sym",l)
 o=f.get("approx");u=14 if(o and s==0)else 0;e=max(24,b-a-u-4)
 if not f.get("ok"):
  h=ui.wrap_text(f.get("error","Error"),SCREEN_W-32,"md");J=a+max(4,(e-len(h)*16)//2)
  for N in h[:3]:ui.draw_text(SCREEN_W//2,J,N,th["error"],"md",align="center");J+=16
 else:
  w,_=ui.layout_2d_fit(g,SCREEN_W-24,max(20,e),preferred="lg");K=a+max(0,(e-w.h)//2);O=max(10,(SCREEN_W-w.w)//2);ui.set_clip(6,a,SCREEN_W-12,e+4);ui.draw_2d_top(O,K,w,th["fg"],th);ui.clear_clip()
  if o and s==0:ui.draw_text(SCREEN_W//2,K+w.h+3,"\u2248 "+str(o),th["muted"],"sm",align="center")
 if f.get("ok"):
  cy=b;chips=[]
  if len(n)>1:chips.append((k,"F4",False))
  if f.get("steps_hint")or f.get("steps_data")is not None:chips.append(("steps","enter",True))
  if chips:
   t=[ui.draw_chip(-1,cy,c[0],c[1],th,active=c[2])for c in chips];L=(SCREEN_W-(sum(t)+8*(len(chips)-1)))//2
   for i,(P,Q,A)in enumerate(chips):ui.draw_chip(L,cy,P,Q,th,active=A);L+=t[i]+8
  E=b+18;x=context_actions_for(f);ui.draw_text(10,E+3,"\u25b6",th["accent"]if m.action_row_active else th["muted"],"sm");B=22;v=(m.action_sel-2)if(m.action_row_active and m.action_sel>=3)else 0
  for i in range(v,len(x)):
   C=x[i][0];F=ui.text_width(C,"sm",bold=True)+12
   if B+F>SCREEN_W-8:break
   p=m.action_row_active and(i==m.action_sel);ui.fill_rrect(B,E,F,15,6,th["accent"]if p else th.get("tile_bg",th["card_bg"]))
   if not p:ui.draw_rrect(B,E,F,15,6,th["border"])
   ui.draw_text(B+6,E+3,C,th["sel_fg"]if p else th["fg"],"sm",bold=True);B+=F+5
def _b(l,k,m,j):
 i=_ui_mod
 if m-k<24:return
 a=m-2
 for f in reversed(l.history[-6:]):
  c,_=i.layout_2d_fit(f.get("in_spec")or("sym",f["in_str"]),SCREEN_W-24,30,preferred="sm");b,_=i.layout_2d_fit(f.get("spec2d")or("sym",f.get("exact","")),SCREEN_W-24,38,preferred="md");d=f.get("approx");e=c.h+b.h+(26 if d else 14)
  if a-e<k:
   if a==m-2:e=a-k
   else:break
  g=a-e;i.set_clip(6,max(k,g),SCREEN_W-12,min(e,a-max(k,g)));i.draw_2d_top(10,g+2,c,j["muted"],j);h=g+5+c.h;i.draw_2d_top(max(10,SCREEN_W-12-b.w),h,b,j["fg"]if f.get("ok")else j["error"],j)
  if d:i.draw_text(SCREEN_W-12,h+b.h+1,"\u2248 "+str(d),j["muted"],"sm",align="right")
  i.clear_clip();i.draw_line(10,a-1,SCREEN_W-10,a-1,j["border"]);a=g-2

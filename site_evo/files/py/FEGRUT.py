import gc;import math;import sys;import feui;from fegrph import(SCREEN_W,SCREEN_H,HEADER_H,SOFTKEY_Y,PLOT_TOP,PLOT_BOT,PLOT_H,_fmt_num,_nice_step,_parse_float_expr,_compile_expr,)
def _a(s,f=","):
 a,d,b=[],0,[]
 for e in s:
  if e in "([{":d+=1;b.append(e)
  elif e in ")]}":
   if d>0:d-=1
   b.append(e)
  elif e==f and d==0:a.append("".join(b).strip());b=[]
  else:b.append(e)
 c="".join(b).strip()
 if c or a:a.append(c)
 return a
def detect_mode_and_parse(raw_expr):
 s=(raw_expr or "").strip()
 if not s:return "func",["x^3 - 3*x"]
 a=s.lower()
 if a.startswith("plotpolar(")and s.endswith(")"):parts=_a(s[10:-1],",");return "polar",[parts[0]if parts else "2*cos(2*theta)"]
 if a.startswith("plotparam(")and s.endswith(")"):
  parts=_a(s[10:-1],",")
  if parts:
   b=parts[0].strip()
   if b.startswith("[")and b.endswith("]"):
    f=_a(b[1:-1],",")
    if len(f)>=2:return "param",[f[0],f[1]]
   if len(parts)>=2:return "param",[parts[0],parts[1]]
 if a.startswith("plotfield(")and s.endswith(")"):parts=_a(s[10:-1],",");return "field",[parts[0]if parts else "x - y"]
 if a.startswith("graph(")and s.endswith(")"):s=s[6:-1].strip();a=s.lower()
 elif a.startswith("plot(")and s.endswith(")"):s=s[5:-1].strip();a=s.lower()
 if "y'" in s or "dy/dx" in a:
  if "=" in s:c=s.split("=",1)[1].strip();return "field",[c if c else "x - y"]
  return "field",[s]
 if(a.startswith("r=")or a.startswith("r ="))and "x" not in a:return "polar",[s.split("=",1)[1].strip()]
 if("theta" in a or "\u03b8" in s)and "x" not in a and "=" not in s:return "polar",[s.replace("\u03b8","theta")]
 if(s.startswith("[")and s.endswith("]"))or(s.startswith("(")and s.endswith(")")):
  parts=_a(s[1:-1],",")
  if len(parts)==2 and("t" in parts[0]or "t" in parts[1])and "x" not in parts[0]and "x" not in parts[1]:return "param",[parts[0],parts[1]]
  if s.startswith("[")and parts and "=" not in parts[0]:return "func",[p for p in parts if p]
 if "=" in s and "<=" not in s and ">=" not in s and "!=" not in s:
  g,c=s.split("=",1);d,e=g.strip(),c.strip()
  if d=="y" and "y" not in e:return "func",[e]
  if e=="y" and "y" not in d:return "func",[d]
  if d=="r":return "polar",[e.replace("\u03b8","theta")]
  return "implicit",["("+d+")-("+e+")"]
 if ";" in s:
  parts=[p.strip()for p in s.split(";")if p.strip()]
  if parts:return "func",parts
 return "func",[s]
def _b(a):
 if len(a)==1 and 32<=ord(a)<127:return a
 return{"neg":"-","var_x":"x","lparen":"(","rparen":")","comma":",","sq":"^2","sqrt":"sqrt(","sin":"sin(","cos":"cos(","tan":"tan(","ln":"ln(","log":"log("}.get(a,"")
def step_overlay_key(self,key):
 if self.overlay=="prompt":
  if key in("clear","esc","quit"):self.overlay=None;return None
  if key=="enter":
   a=self.prompt_queue[0][0];self.prompt_vals[a]=self.prompt_buf;self.prompt_queue.pop(0)
   if self.prompt_queue:self.prompt_buf=self.prompt_queue[0][2]
   else:
    e,b=self.prompt_cb,self.prompt_vals;self.overlay=None
    if e:e(b)
   return None
  if key in("del","backspace"):self.prompt_buf=self.prompt_buf[:-1];return None
  f=_b(key)
  if f:self.prompt_buf+=f
  return None
 if self.overlay=="table":
  if key in("clear","esc","enter","f4","f5"):self.overlay=None;return None
  if key=="up":self.table_x0-=3.0*self.table_step
  elif key=="down":self.table_x0+=3.0*self.table_step
  elif key=="left":self.table_step=max(0.05,self.table_step*0.5)
  elif key=="right":self.table_step=min(1000.0,self.table_step*2.0)
  return None
 if self.overlay in("zoom","points","more","modes"):
  if key in("clear","esc"):self.overlay=None;return None
  if key=="f1":self.overlay=None;self.toggle_trace();return None
  if key=="f2":
   if self.overlay=="zoom":self.overlay=None
   else:_open_zoom_menu(self)
   return None
  if key=="f3":
   if self.overlay=="points":self.overlay=None
   else:_open_points_menu(self)
   return None
  if key=="f4":_open_table(self);return None
  if key=="f5":
   if self.overlay=="more":self.overlay=None
   else:_open_more_menu(self)
   return None
  n=len(self.menu_items)
  if key=="up" and n:self.menu_sel=(self.menu_sel-1)%n
  elif key=="down" and n:self.menu_sel=(self.menu_sel+1)%n
  elif key in("1","2","3","4","5","6","7","8","9"):
   c=int(key)-1
   if c<n:self.menu_sel=c;key="enter"
  if key=="enter" and n:
   d=self.overlay
   if d=="zoom":_exec_zoom(self,self.menu_sel)
   elif d=="points":_exec_points(self,self.menu_sel)
   elif d=="more":return _exec_more(self,self.menu_sel)
   elif d=="modes":_exec_modes(self,self.menu_sel)
  return None
 return None
def _render_menu_overlay(self,th):
 a=8
 if self.menu_sel<self.menu_scroll:self.menu_scroll=self.menu_sel
 elif self.menu_sel>=self.menu_scroll+a:self.menu_scroll=self.menu_sel-a+1
 b=self.menu_items[self.menu_scroll:self.menu_scroll+a];j,f=18,216;k=26+len(b)*j;g=max(4,min(SCREEN_W-4-f,self.menu_anchor*64+32-f//2));h=max(HEADER_H+2,SOFTKEY_Y-k-2);feui.fill_rect(g,h,f,k,th["card_bg"]);feui.draw_rect(g,h,f,k,th["border"]);feui.fill_rect(g+1,h+1,f-2,17,th["accent_bg"]);feui.draw_text(g+6,h+3,self.menu_title,th["accent"],"sm")
 for i,(l,c)in enumerate(b):
  m=self.menu_scroll+i;n=h+20+i*j;p=(m==self.menu_sel)
  if p:feui.fill_rect(g+3,n,f-6,j-1,th["sel_bg"]);o=e=th["sel_fg"]
  else:o,e=th["fg"],th["muted"]
  d=(str(m+1)+": ")if m<9 else "   ";feui.draw_text(g+6,n+3,(d+l)[:24],o,"sm")
  if c:feui.draw_text(g+f-feui.text_width(c,"sm")-8,n+3,c,e,"sm")
def _render_prompt_overlay(self,th):
 if not self.prompt_queue:return
 _,c,_=self.prompt_queue[0];d,f=240,68;a,b=(SCREEN_W-d)//2,(SCREEN_H-f)//2;feui.fill_rect(a,b,d,f,th["card_bg"]);feui.draw_rect(a,b,d,f,th["accent"]);feui.draw_text(a+10,b+8,c,th["fg"],"md");feui.fill_rect(a+10,b+28,d-20,20,th["bg"]);feui.draw_rect(a+10,b+28,d-20,20,th["border"]);e=self.prompt_buf[-28:];feui.draw_text(a+14,b+32,e,th["fg"],"md");g=a+14+feui.text_width(e,"md")
 if g<a+d-14:feui.fill_rect(g+1,b+31,2,14,th["accent"])
 feui.draw_text(a+10,b+53,"enter: OK   clear: cancel",th["muted"],"sm")
def _render_table(self,th):
 feui.draw_chrome_header("TABLE OF VALUES","FlowEvo",th);f,d=HEADER_H+2,18
 if self.mode=="param":b=["t","x(t)","y(t)"]
 elif self.mode=="polar":b=["\u03b8","r(\u03b8)","x","y"]
 else:b=["x"]+["y"+str(i+1)for i in range(min(3,max(1,len(self.compiled))))]
 l=len(b);m=SCREEN_W//l;feui.fill_rect(0,f,SCREEN_W,d,th["accent_bg"])
 for c,h in enumerate(b):feui.draw_text(c*m+8,f+3,h,th["accent"],"md")
 feui.draw_line(0,f+d,SCREEN_W-1,f+d,th["border"])
 for r in range(9):
  n=f+d+1+r*d
  if r&1:feui.fill_rect(0,n,SCREEN_W,d,th["card_bg"])
  e=self.table_x0+r*self.table_step;a=[_fmt_num(e,5)]
  if self.mode=="param":j=self._eval_param_pt(e);a.extend([_fmt_num(j[0],5),_fmt_num(j[1],5)]if j else["undef","undef"])
  elif self.mode=="polar":
   g=self._eval_polar_r(e)
   if g is not None:a.extend([_fmt_num(g,4),_fmt_num(g*math.cos(e),4),_fmt_num(g*math.sin(e),4)])
   else:a.extend(["undef","undef","undef"])
  else:
   for i in range(l-1):o=self._eval_f(i,e);a.append(_fmt_num(o,5)if o is not None else "undef")
  for c,k in enumerate(a):feui.draw_text(c*m+8,n+3,k[:12],th["accent"]if c==0 else th["fg"],"sm")
 feui.draw_text(6,SOFTKEY_Y-14,"\u25b2/\u25bc scroll  \u25c0/\u25b6 step="+_fmt_num(self.table_step,3),th["muted"],"sm");feui.draw_softkeys(["","","","graph","back"],3,th)
def _open_zoom_menu(self):self.overlay,self.menu_title,self.menu_anchor,self.menu_sel,self.menu_scroll="zoom","Zoom",1,0,0;self.menu_items=[("Standard","[-10, 10]"),("Trig","[-2\u03c0, 2\u03c0]"),("Fit curve","auto Y"),("Square","1:1 aspect"),("Zoom in","+"),("Zoom out","-"),("Window...","custom")]
def _open_points_menu(self):
 if self.mode=="func" and self.kp_dirty:self.detect_key_points()
 self.overlay,self.menu_title,self.menu_anchor,self.menu_sel,self.menu_scroll="points","Key Points & Tools",2,0,0
 if self.mode=="field":a=[("Solution thru (x0,y0)","RK4"),("Clear solutions",""),("Tangent line","on" if self.tan_on else "off"),("Normal line","on" if self.norm_on else "off")]
 else:
  a=[("Tangent line","on" if self.tan_on else "off"),("Normal line","on" if self.norm_on else "off"),("Osculating circle","on" if self.osc_on else "off")]
  if self.mode=="func":
   a.extend([("Integral area [a,b]","shade"),("Interval Max/Min","[a,b]"),("Value at x =","jump"),("Key point labels","on" if self.labels_on else "off")])
   for b in self.key_points:a.append((b["kind"]+" "+b["exact"],b["label"]))
 self.menu_items=a
def _open_more_menu(self):
 self.overlay,self.menu_title,self.menu_anchor,self.menu_sel,self.menu_scroll="more","Graph More",4,0,0;a=[("Graph mode...",self.mode),("Edit expression...","")]
 if self.mode=="func" and self.exprs:a.append(("Graph f'(x) too","on" if self.deriv_added else ""));a.append(("Analyze f(x)","card"))
 a.extend([("Grid","on" if self.grid_on else "off"),("Clear overlays",""),("Back to Home","esc")]);self.menu_items=a
def _open_modes_menu(self):self.overlay,self.menu_title,self.menu_anchor,self.menu_sel,self.menu_scroll="modes","Graph Mode",4,0,0;self.menu_items=[("Function y = f(x)","y=f(x)"),("Implicit F(x,y)=0","conic"),("Parametric (x(t),y(t))","x(t),y(t)"),("Polar r(\u03b8)","r(\u03b8)"),("Slope field y'=f(x,y)","ODE")]
def _open_table(self):
 self.overlay="table"
 if self.mode in("param","polar"):self.table_step=(self.t1-self.t0)/16.0;self.table_x0=self.tx if self.trace_on else self.t0
 else:self.table_step=_nice_step(self.vx1-self.vx0,SCREEN_W,24);a=self.tx if self.trace_on else 0.5*(self.vx0+self.vx1);self.table_x0=math.floor(a/self.table_step)*self.table_step-3.0*self.table_step
def _start_prompt(self,queue,callback):
 self.overlay="prompt";self.prompt_queue=list(queue);self.prompt_vals={};self.prompt_cb=callback
 if self.prompt_queue:self.prompt_buf=self.prompt_queue[0][2]
def _exec_zoom(self,idx):
 a=self.tx if(self.trace_on and self.mode=="func")else 0.5*(self.vx0+self.vx1);b=0.5*(self.vy0+self.vy1)
 if self.trace_on:
  c=self._trace_pt()
  if c:a,b=c
 if idx==0:self.vx0,self.vx1,self.vy0,self.vy1=-10.0,10.0,-10.0,10.0
 elif idx==1:self.vx0,self.vx1,self.vy0,self.vy1=-2.0*math.pi,2.0*math.pi,-4.0,4.0
 elif idx==2:
  if self.mode in("param","polar"):self._fit_parametric_or_polar()
  elif self.mode=="func":self._fit_y()
 elif idx==3:self._square_view()
 elif idx==4:self._zoom_at(a,b,0.5)
 elif idx==5:self._zoom_at(a,b,2.0)
 elif idx==6:_start_prompt(self,[("x0","Window x min",_fmt_num(self.vx0,4)),("x1","Window x max",_fmt_num(self.vx1,4)),("y0","Window y min",_fmt_num(self.vy0,4)),("y1","Window y max",_fmt_num(self.vy1,4))],self._apply_window_prompt);return
 self.kp_dirty=True
 if self.mode=="field":self._recompute_field_curves()
 self.overlay=None
def _apply_window_prompt(self,vals):
 a,b=self._env(),self._angle();c=_parse_float_expr(vals.get("x0",""),a,b);d=_parse_float_expr(vals.get("x1",""),a,b);e=_parse_float_expr(vals.get("y0",""),a,b);f=_parse_float_expr(vals.get("y1",""),a,b)
 if None not in(c,d,e,f)and c<d and e<f:
  self.vx0,self.vx1,self.vy0,self.vy1=c,d,e,f;self.kp_dirty=True
  if self.mode=="field":self._recompute_field_curves()
def _exec_points(self,idx):
 if self.mode=="field":
  if idx==0:_start_prompt(self,[("x0","Solution thru x0 =","0"),("y0","Solution thru y0 =","1")],self._apply_field_ic);return
  elif idx==1:self.field_ics,self.field_curves=[],[]
  elif idx==2:self.toggle_tangent()
  elif idx==3:self.toggle_normal()
  self.overlay=None;return
 if idx==0:self.toggle_tangent();self.overlay=None
 elif idx==1:self.toggle_normal();self.overlay=None
 elif idx==2:self.toggle_osculating();self.overlay=None
 elif self.mode=="func":
  if idx==3:_start_prompt(self,[("a","Integral area from x =","0"),("b","Integral area to x =","2")],self._apply_area_prompt)
  elif idx==4:_start_prompt(self,[("a","Max/Min from x =","-2"),("b","Max/Min to x =","2")],self._apply_minmax_prompt)
  elif idx==5:_start_prompt(self,[("x","Jump to value x =","0")],self._apply_value_at_prompt)
  elif idx==6:self.labels_on=not self.labels_on;self.overlay=None
  else:
   a=idx-7
   if 0<=a<len(self.key_points):b=self.key_points[a];self.trace_on,self.trace_idx,self.tx=True,b["f"],b["x"];self.readout_note=b["kind"]+" "+b["exact"];self._follow_trace()
   self.overlay=None
 else:self.overlay=None
def _apply_field_ic(self,vals):
 a=_parse_float_expr(vals.get("x0",""),self._env(),self._angle());b=_parse_float_expr(vals.get("y0",""),self._env(),self._angle())
 if a is not None and b is not None:
  if len(self.field_ics)>=4:self.field_ics.pop(0)
  self.field_ics.append((a,b));self._recompute_field_curves()
def _apply_area_prompt(self,vals):
 a=_parse_float_expr(vals.get("a",""),self._env(),self._angle());b=_parse_float_expr(vals.get("b",""),self._env(),self._angle())
 if a is not None and b is not None and a!=b:self.set_area(a,b)
def _apply_minmax_prompt(self,vals):
 a=_parse_float_expr(vals.get("a",""),self._env(),self._angle());b=_parse_float_expr(vals.get("b",""),self._env(),self._angle())
 if a is not None and b is not None and a!=b:self.compute_interval_minmax(a,b)
def _apply_value_at_prompt(self,vals):
 x=_parse_float_expr(vals.get("x",""),self._env(),self._angle())
 if x is not None:
  import fegrx;self.trace_on,self.tx=True,x;y=self._eval_f(self.trace_idx,x)
  if y is not None:self.readout_note="f("+fegrx._exact_nice_label(x)+") = "+fegrx._exact_nice_label(y)
  else:self.readout_note="Undefined at x="+_fmt_num(x,4)
  self._follow_trace()
def _exec_more(self,idx):
 a=self.menu_items[idx][0]
 if a.startswith("Graph mode"):_open_modes_menu(self);return None
 if a.startswith("Edit expr"):_start_prompt(self,[("expr","Expression to graph",self.raw_expr)],self._apply_edit_expr);return None
 if a.startswith("Graph f'"):
  if self.mode=="func" and self.exprs and not self.deriv_added:
   try:
    import fecas;b=fecas.eval_cas("diff("+self.exprs[0]+", x)",env=self._env(),simplify=True,angle_mode=self._angle(),want_forms=False)
    if b.get("ok")and b.get("exact"):self.exprs.append(b["exact"]);self.compiled.append(_compile_expr(b["exact"]));self.deriv_added=True;self.kp_dirty=True
    if getattr(gc,"mem_free",None)is not None:
     for m in("fecas","fesimp","fealg","fecalc","felim","fefmt","feparse","febase","fecore"):sys.modules.pop(m,None)
     gc.collect()
   except Exception:pass
  self.overlay=None;return None
 if a.startswith("Analyze"):self.overlay=None;return("analyze:"+self.exprs[0])if self.exprs else None
 if a=="Grid":self.grid_on=not self.grid_on;self.overlay=None;return None
 if a=="Clear overlays":self.tan_on=self.norm_on=self.osc_on=False;self.area_range=self.minmax_pts=None;self.readout_note="";self.overlay=None;return None
 if a.startswith("Back"):self.overlay=None;return "back"
 self.overlay=None;return None
def _exec_modes(self,idx):a=(("func","x^3 - 3*x","y = f(x)"),("implicit","x^2/9 + y^2/4 = 1","F(x, y) = 0"),("param","[3*cos(t), 2*sin(t)]","[x(t), y(t)]"),("polar","2*cos(2*theta)","r(theta)"),("field","x - y","y' = f(x, y)"),);m,ex,b=a[idx%len(a)];_start_prompt(self,[("expr",b,ex)],lambda vals,mv=m:self.set_expr(vals.get("expr",ex),mode=mv))
def _apply_edit_expr(self,vals):
 s=vals.get("expr","").strip()
 if s:self.set_expr(s)

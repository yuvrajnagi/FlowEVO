import gc;import math;import sys;import feui;import feparse;SCREEN_W=320;SCREEN_H=240;HEADER_H=17;SOFTKEY_Y=222;PLOT_TOP=HEADER_H;PLOT_BOT=SOFTKEY_Y-1;PLOT_H=PLOT_BOT-PLOT_TOP
def _is_finite(v):
 if v is None:return False
 try:return not(math.isnan(v)or math.isinf(v))
 except Exception:return False
def _fmt_num(v,sig=5):
 if not _is_finite(v):return "undef"
 if abs(v)<1e-11:return "0"
 a=abs(v)
 if a>=1e6 or(a>0 and a<1e-4):s=("{0:."+str(max(1,sig-1))+"e}").format(v);return s.replace("e+0","e").replace("e+","e").replace("e-0","e-")
 try:c=int(math.floor(math.log10(a)))
 except Exception:c=0
 b=max(0,sig-1-c)
 if b>5:b=5
 d="{0:."+str(b)+"f}";s=d.format(v)
 if "." in s:
  while s.endswith("0"):s=s[:-1]
  if s.endswith("."):s=s[:-1]
 if s=="-0":return "0"
 return s
def _nice_step(span,pixels,min_px):
 if span<=0 or pixels<=0:return 1.0
 c=span*float(min_px)/float(pixels)
 if c<=0 or not _is_finite(c):return 1.0
 b=1.0;k=0
 while b*10.0<=c and k<40:b*=10.0;k+=1
 k=0
 while b>c and k<40:b/=10.0;k+=1
 r=c/b
 if r<=1.0:a=1.0
 elif r<=2.0:a=2.0
 elif r<=5.0:a=5.0
 else:a=10.0
 return a*b
def _j(s):
 s=s.strip()
 while len(s)>=2 and s[0]=="(" and s[-1]==")":
  d=0;a=True
  for i in range(len(s)-1):
   c=s[i]
   if c=="(":d+=1
   elif c==")":
    d-=1
    if d==0:a=False;break
  if a:s=s[1:-1].strip()
  else:break
 return s
def _f(s,f=","):
 a=[];d=0;b=[]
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
def _parse_float_expr(s,env=None,angle_mode="rad"):
 if not s:return None
 a=s.strip()
 if not a:return None
 try:
  v=feparse.eval_num_ast(a,{},env=env,angle_mode=angle_mode)
  if _is_finite(v):return float(v)
 except Exception:pass
 try:return float(a)
 except Exception:return None
def _exact_nice_label(val):
 if not _is_finite(val):return "?"
 if abs(val)<1e-6:return "0"
 f=round(val)
 if abs(val-f)<1e-5:return str(int(f))
 for q in(2,3,4,5,6,8,10,12):
  p=round(val*q)
  if p!=0 and abs(val-p/float(q))<1e-5:
   a,b=abs(int(p)),q
   while b:a,b=b,a%b
   d=int(p)//a;e=q//a
   if e==1:return str(d)
   return str(d)+"/"+str(e)
 for q in(1,2,3,4,6):
  r=val/(math.pi/q);p=round(r)
  if p!=0 and abs(r-p)<1e-4 and abs(p)<=12:
   if q==1:
    if p==1:return "\u03c0"
    if p==-1:return "-\u03c0"
    return str(int(p))+"\u03c0"
   if p==1:return "\u03c0/"+str(q)
   if p==-1:return "-\u03c0/"+str(q)
   return str(int(p))+"\u03c0/"+str(q)
 g=val*val;c=round(g)
 if c>=2 and c<=20 and abs(g-c)<1e-4:
  h=int(round(math.sqrt(c)))
  if h*h!=c:return("-" if val<0 else "")+"\u221a"+str(int(c))
 return _fmt_num(val,4)
def _i(c):
 s=(c or "").strip()
 if not s:return "func",["x^3 - 3*x"]
 a=s.lower()
 if a.startswith("plotpolar(")and s.endswith(")"):b=s[10:-1];parts=_f(b,",");return "polar",[parts[0]if parts else "2*cos(2*theta)"]
 if a.startswith("plotparam(")and s.endswith(")"):
  b=s[10:-1];parts=_f(b,",")
  if parts:
   d=parts[0].strip()
   if d.startswith("[")and d.endswith("]"):
    h=_f(d[1:-1],",")
    if len(h)>=2:return "param",[h[0],h[1]]
   if len(parts)>=2:return "param",[parts[0],parts[1]]
 if a.startswith("plotfield(")and s.endswith(")"):b=s[10:-1];parts=_f(b,",");return "field",[parts[0]if parts else "x - y"]
 if a.startswith("graph(")and s.endswith(")"):s=s[6:-1].strip()
 elif a.startswith("plot(")and s.endswith(")"):s=s[5:-1].strip()
 if "y'" in s or "dy/dx" in a:
  if "=" in s:e=s.split("=",1)[1].strip();return "field",[e if e else "x - y"]
  return "field",[s]
 if(a.startswith("r=")or a.startswith("r ="))and "x" not in a:return "polar",[s.split("=",1)[1].strip()]
 if("theta" in a or "\u03b8" in s)and "x" not in a and "=" not in s:return "polar",[s.replace("\u03b8","theta")]
 if(s.startswith("[")and s.endswith("]"))or(s.startswith("(")and s.endswith(")")):
  parts=_f(s[1:-1],",")
  if len(parts)==2 and("t" in parts[0]or "t" in parts[1])and "x" not in parts[0]and "x" not in parts[1]:return "param",[parts[0],parts[1]]
  if s.startswith("[")and len(parts)>=1 and "=" not in parts[0]:return "func",[p for p in parts if p]
 if "=" in s and "<=" not in s and ">=" not in s and "!=" not in s:
  i,e=s.split("=",1);f=i.strip();g=e.strip()
  if f=="y" and "y" not in g:return "func",[g]
  if g=="y" and "y" not in f:return "func",[f]
  if f=="r":return "polar",[g.replace("\u03b8","theta")]
  return "implicit",["("+f+")-("+g+")"]
 if ";" in s:
  parts=[p.strip()for p in s.split(";")if p.strip()]
  if parts:return "func",parts
 return "func",[s]
def _compile_expr(expr_str):
 try:return feparse.parse_expr(expr_str)
 except Exception:return expr_str
class GraphScreen:
 def __init__(a,app,expr_str="x^3 - 3*x",mode=None,points=None):a.app=app;a.raw_expr=expr_str or "x^3 - 3*x";a.mode="func";a.exprs=[];a.compiled=[];a.vx0=-10.0;a.vx1=10.0;a.vy0=-6.5;a.vy1=6.5;a.t0=0.0;a.t1=2.0*math.pi;a.grid_on=True;a.trace_on=False;a.trace_idx=0;a.tx=0.0;a.labels_on=True;a.key_points=[];a.kp_dirty=True;a.tan_on=False;a.norm_on=False;a.osc_on=False;a.area_range=None;a.minmax_pts=None;a.readout_note="";a.status_msg="";a.data_points=points or[];a.field_ics=[(0.0,1.0)];a.field_curves=[];a.deriv_added=False;a.overlay=None;a.menu_sel=0;a.menu_scroll=0;a.menu_items=[];a.menu_title="";a.menu_anchor=0;a.table_x0=-4.0;a.table_step=1.0;a.prompt_queue=[];a.prompt_vals={};a.prompt_buf="";a.prompt_cb=None;a.set_expr(a.raw_expr,mode=mode)
 def _theme(a):return a.app.theme
 def _angle(a):return a.app.angle_mode
 def _env(a):return a.app.env
 def _curve_color(c,idx):b=c._theme();a=[b.get("curve1",b["accent"]),b.get("curve2",b["error"]),b.get("curve3",b["ok"]),b.get("accent",(36,92,204))];return a[idx%len(a)]
 def set_expr(self,expr_str,mode=None):
  self.raw_expr=(expr_str or "x^3 - 3*x").strip();a,parts=_i(self.raw_expr);self.mode=mode if mode else a
  if self.mode=="param" and len(parts)<2:parts=[parts[0]if parts else "3*cos(t)","2*sin(t)"]
  self.exprs=[p.replace("\u03b8","theta")for p in parts if p]
  if not self.exprs:self.exprs=["x"]
  self.compiled=[_compile_expr(e)for e in self.exprs];self.trace_on=False;self.tan_on=False;self.norm_on=False;self.osc_on=False;self.area_range=None;self.minmax_pts=None;self.readout_note="";self.deriv_added=False;self.kp_dirty=True;self.key_points=[];self.trace_idx=0
  if self.mode=="func":self.vx0,self.vx1=-6.0,6.0;self.vy0,self.vy1=-6.0,6.0;self._auto_window_func();self.tx=0.0
  elif self.mode=="implicit":self.vx0,self.vx1=-8.0,8.0;self._square_view();self.tx=0.0
  elif self.mode=="param":self.t0,self.t1=0.0,2.0*math.pi;self._fit_parametric_or_polar();self.tx=self.t0
  elif self.mode=="polar":self.t0,self.t1=0.0,2.0*math.pi;self._fit_parametric_or_polar();self.tx=0.0
  elif self.mode=="field":self.vx0,self.vx1=-5.0,5.0;self._square_view();self.field_ics=[(0.0,1.0)];self._recompute_field_curves();self.tx=0.0
  if self.data_points:self._fit_data_points()
 def set_points(a,xs,ys,fit_expr=None):
  a.data_points=[];n=min(len(xs),len(ys))
  for i in range(n):
   try:a.data_points.append((float(xs[i]),float(ys[i])))
   except Exception:pass
  if fit_expr:a.set_expr(fit_expr,mode="func")
  else:a.mode="func";a.exprs=[];a.compiled=[]
  a._fit_data_points()
 def _fit_data_points(self):
  if not self.data_points:return
  e=[p[0]for p in self.data_points];f=[p[1]for p in self.data_points];a,b=min(e),max(e);c,d=min(f),max(f);g=max(1.0,(b-a)*0.2);h=max(1.0,(d-c)*0.25);self.vx0,self.vx1=a-g,b+g;self.vy0,self.vy1=c-h,d+h
 def _eval_f(a,idx,x):
  if idx<0 or idx>=len(a.compiled):return None
  try:v=feparse.eval_num_ast(a.compiled[idx],{"x":x},env=a._env(),angle_mode=a._angle());return v if _is_finite(v)else None
  except Exception:return None
 def _eval_xy(a,idx,x,y):
  if idx<0 or idx>=len(a.compiled):return None
  try:v=feparse.eval_num_ast(a.compiled[idx],{"x":x,"y":y},env=a._env(),angle_mode=a._angle());return v if _is_finite(v)else None
  except Exception:return None
 def _eval_slope_field(a,x,y):
  pk=sys.modules.get("fepkde")
  if pk is None and "fepkde" not in sys.modules:
   try:import fepkde as pk
   except Exception:pk=None
  if pk is not None and hasattr(pk,"slope_at"):
   try:
    v=pk.slope_at(a.exprs[0],x,y)
    if _is_finite(v):return float(v)
   except Exception:pass
  return a._eval_xy(0,x,y)
 def _eval_param_pt(a,t):
  if a.mode=="param" and len(a.compiled)>=2:
   try:
    x=feparse.eval_num_ast(a.compiled[0],{"t":t,"x":t},env=a._env(),angle_mode=a._angle());y=feparse.eval_num_ast(a.compiled[1],{"t":t,"x":t},env=a._env(),angle_mode=a._angle())
    if _is_finite(x)and _is_finite(y):return(x,y)
   except Exception:return None
  elif a.mode=="polar" and len(a.compiled)>=1:
   try:
    r=feparse.eval_num_ast(a.compiled[0],{"theta":t,"t":t,"x":t},env=a._env(),angle_mode=a._angle())
    if _is_finite(r):return(r*math.cos(t),r*math.sin(t))
   except Exception:return None
  return None
 def _eval_polar_r(a,th):
  if not a.compiled:return None
  try:r=feparse.eval_num_ast(a.compiled[0],{"theta":th,"t":th,"x":th},env=a._env(),angle_mode=a._angle());return r if _is_finite(r)else None
  except Exception:return None
 def _auto_window_func(a):
  if not a.compiled:return
  b=[];c=0;n=64
  for i in range(n+1):
   x=a.vx0+(a.vx1-a.vx0)*i/float(n);y=a._eval_f(0,x)
   if y is not None and abs(y)<1e4:
    b.append(y)
    if-6.0<=y<=6.0:c+=1
  if not b:a.vx0,a.vx1,a.vy0,a.vy1=-10.0,10.0,-10.0,10.0;return
  d=min(b);e=max(b)
  if c*4>=len(b)and(e-d)>=2.5:a.vy0,a.vy1=-6.0,6.0;return
  b.sort();d=b[max(0,len(b)//10)];e=b[min(len(b)-1,len(b)*9//10)]
  if e-d<1e-4:d-=3.0;e+=3.0
  f=(e-d)*0.35;a.vy0=d-f;a.vy1=e+f
 def _fit_y(a):
  if not a.compiled:return
  b=None;c=None
  for e in range(len(a.compiled)):
   for i in range(81):
    x=a.vx0+(a.vx1-a.vx0)*i/80.0;y=a._eval_f(e,x)
    if y is not None and abs(y)<1e5:
     if b is None or y<b:b=y
     if c is None or y>c:c=y
  if b is None or c is None:a.vy0,a.vy1=-10.0,10.0;return
  if c-b<1e-4:b-=2.0;c+=2.0
  d=(c-b)*0.25;a.vy0=b-d;a.vy1=c+d
 def _fit_parametric_or_polar(a):
  c=d=e=f=None;n=120
  for i in range(n+1):
   t=a.t0+(a.t1-a.t0)*i/float(n);g=a._eval_param_pt(t)
   if g is None:continue
   x,y=g
   if abs(x)>1e4 or abs(y)>1e4:continue
   if c is None or x<c:c=x
   if d is None or x>d:d=x
   if e is None or y<e:e=y
   if f is None or y>f:f=y
  if c is None:a.vx0,a.vx1=-5.0,5.0;a._square_view();return
  j=0.5*(c+d);k=0.5*(e+f);w=max(2.0,(d-c)*1.35);h=max(2.0,(f-e)*1.35);b=float(SCREEN_W)/float(PLOT_H)
  if w/h<b:w=h*b
  else:h=w/b
  a.vx0=j-w*0.5;a.vx1=j+w*0.5;a.vy0=k-h*0.5;a.vy1=k+h*0.5
 def _square_view(a):b=0.5*(a.vy0+a.vy1);h=(a.vx1-a.vx0)*float(PLOT_H)/float(SCREEN_W);a.vy0=b-h*0.5;a.vy1=b+h*0.5
 def _px(a,x):return int(round((x-a.vx0)*(SCREEN_W-1)/(a.vx1-a.vx0)))
 def _py(a,y):return int(round(PLOT_TOP+(a.vy1-y)*(PLOT_H-1)/(a.vy1-a.vy0)))
 def _col_x(a,px):return a.vx0+(a.vx1-a.vx0)*float(px)/float(SCREEN_W-1)
 def _recompute_field_curves(a):import fegrx;return fegrx._recompute_field_curves(a)
 def _bisect(j,fn,a,b,iters=22):
  e=fn(a);g=fn(b)
  if e is None or g is None:return None
  if abs(e)<1e-9:return a
  if abs(g)<1e-9:return b
  if e*g>0:return None
  h,i=a,b;d=e
  for _ in range(iters):
   c=0.5*(h+i);f=fn(c)
   if f is None:return c
   if abs(f)<1e-9:return c
   if d*f<=0:i=c
   else:h=c;d=f
  return 0.5*(h+i)
 def _slope_func(a,idx,x):
  h=max(1e-5,(a.vx1-a.vx0)/4000.0);b=a._eval_f(idx,x-h);c=a._eval_f(idx,x+h)
  if b is None or c is None:return None
  return(c-b)/(2.0*h)
 def _curv_func(a,idx,x):
  H=max(1e-4,(a.vx1-a.vx0)/100.0);f=a._eval_f(idx,x);b=a._eval_f(idx,x-H);c=a._eval_f(idx,x+H);d=a._eval_f(idx,x-2.0*H);e=a._eval_f(idx,x+2.0*H)
  if None in(f,b,c,d,e):return None
  g=(c-2.0*f+b)/(H*H);h=(e-2.0*f+d)/(4.0*H*H);return(4.0*g-h)/3.0
 def detect_key_points(a):
  try:import fegrx;return fegrx.detect_key_points(a)
  except MemoryError:a.key_points=[];a.kp_dirty=False;gc.collect()
 def _trace_pt(a):
  if a.mode=="func":
   y=a._eval_f(a.trace_idx,a.tx)
   if y is None:return None
   return(a.tx,y)
  if a.mode in("param","polar"):return a._eval_param_pt(a.tx)
  if a.mode=="field" and a.field_curves:
   c=a.field_curves[a.trace_idx%len(a.field_curves)]
   if c:
    b=c[0];e=abs(b[0]-a.tx)
    for p in c:
     d=abs(p[0]-a.tx)
     if d<e:e=d;b=p
    return b
  return None
 def _trace_slope_and_radius(a):import fegrx;return fegrx._trace_slope_and_radius(a)
 def _simpson(c,idx,a,b,n=64):import fegrx;return fegrx._simpson(c,idx,a,b,n)
 def set_area(c,a,b):import fegrx;return fegrx.set_area(c,a,b)
 def compute_interval_minmax(c,a,b):import fegrx;return fegrx.compute_interval_minmax(c,a,b)
 def toggle_trace(a):
  a.trace_on=not a.trace_on
  if a.trace_on:
   if a.mode in("param","polar"):a.tx=a.t0
   else:a.tx=0.5*(a.vx0+a.vx1)
 def toggle_tangent(a):
  a.tan_on=not a.tan_on
  if a.tan_on and not a.trace_on:
   a.trace_on=True
   if a.mode=="func":a.tx=0.5*(a.vx0+a.vx1)
 def toggle_normal(a):
  a.norm_on=not a.norm_on
  if a.norm_on and not a.trace_on:
   a.trace_on=True
   if a.mode=="func":a.tx=0.5*(a.vx0+a.vx1)
 def toggle_osculating(a):
  a.osc_on=not a.osc_on
  if a.osc_on:
   a._square_view()
   if not a.trace_on:
    a.trace_on=True
    if a.mode=="func":a.tx=0.5*(a.vx0+a.vx1)
 def toggle_labels(a):a.labels_on=not a.labels_on
 def _open_zoom_menu(a):import fegrx;return fegrx._open_zoom_menu(a)
 def _open_points_menu(a):import fegrx;return fegrx._open_points_menu(a)
 def _open_more_menu(a):import fegrx;return fegrx._open_more_menu(a)
 def _open_modes_menu(a):import fegrx;return fegrx._open_modes_menu(a)
 def _open_table(a):import fegrx;return fegrx._open_table(a)
 def _start_prompt(a,specs,done_cb):import fegrx;return fegrx._start_prompt(a,specs,done_cb)
 def _exec_zoom(a,idx):import fegrx;return fegrx._exec_zoom(a,idx)
 def _apply_window_prompt(a,vals):import fegrx;return fegrx._apply_window_prompt(a,vals)
 def _exec_points(a,idx):import fegrx;return fegrx._exec_points(a,idx)
 def _apply_field_ic(a,vals):import fegrx;return fegrx._apply_field_ic(a,vals)
 def _apply_area_prompt(a,vals):import fegrx;return fegrx._apply_area_prompt(a,vals)
 def _apply_minmax_prompt(a,vals):import fegrx;return fegrx._apply_minmax_prompt(a,vals)
 def _apply_value_at_prompt(a,vals):import fegrx;return fegrx._apply_value_at_prompt(a,vals)
 def _exec_more(a,idx):import fegrx;return fegrx._exec_more(a,idx)
 def _exec_modes(a,idx):import fegrx;return fegrx._exec_modes(a,idx)
 def _apply_edit_expr(a,vals):import fegrx;return fegrx._apply_edit_expr(a,vals)
 def _zoom_at(a,cx,cy,factor):
  w=(a.vx1-a.vx0)*factor;h=(a.vy1-a.vy0)*factor
  if w<1e-4 or w>1e6 or h<1e-4 or h>1e6:return
  a.vx0=cx+(a.vx0-cx)*factor;a.vx1=cx+(a.vx1-cx)*factor;a.vy0=cy+(a.vy0-cy)*factor;a.vy1=cy+(a.vy1-cy)*factor;a.kp_dirty=True
  if a.mode=="field":a._recompute_field_curves()
 def _follow_trace(a):
  b=a._trace_pt()
  if b is None:return
  x,y=b;w=a.vx1-a.vx0;h=a.vy1-a.vy0
  if x<a.vx0+w*0.08 or x>a.vx1-w*0.08:a.vx0=x-w*0.5;a.vx1=x+w*0.5;a.kp_dirty=True
  if y<a.vy0+h*0.1 or y>a.vy1-h*0.1:a.vy0=y-h*0.5;a.vy1=y+h*0.5;a.kp_dirty=True
 def step_key(a,key):
  a.status_msg=""
  if a.overlay=="prompt":
   if key in("clear","esc","quit"):a.overlay=None;return None
   if key=="enter":
    c=a.prompt_queue[0][0];a.prompt_vals[c]=a.prompt_buf;a.prompt_queue.pop(0)
    if a.prompt_queue:a.prompt_buf=a.prompt_queue[0][2]
    else:
     m=a.prompt_cb;e=a.prompt_vals;a.overlay=None
     if m:m(e)
    return None
   if key in("del","backspace"):a.prompt_buf=a.prompt_buf[:-1];return None
   o=a._key_to_char(key)
   if o:a.prompt_buf+=o
   return None
  if a.overlay=="table":
   if key in("clear","esc","enter","f4","f5"):a.overlay=None;return None
   if key=="up":a.table_x0-=3.0*a.table_step
   elif key=="down":a.table_x0+=3.0*a.table_step
   elif key=="left":a.table_step=max(0.05,a.table_step*0.5)
   elif key=="right":a.table_step=min(1000.0,a.table_step*2.0)
   return None
  if a.overlay in("zoom","points","more","modes"):
   if key in("clear","esc"):a.overlay=None;return None
   if key=="f1":a.overlay=None;a.toggle_trace();return None
   if key=="f2":
    if a.overlay=="zoom":a.overlay=None
    else:a._open_zoom_menu()
    return None
   if key=="f3":
    if a.overlay=="points":a.overlay=None
    else:a._open_points_menu()
    return None
   if key=="f4":a._open_table();return None
   if key=="f5":
    if a.overlay=="more":a.overlay=None
    else:a._open_more_menu()
    return None
   n=len(a.menu_items)
   if key=="up" and n:a.menu_sel=(a.menu_sel-1)%n
   elif key=="down" and n:a.menu_sel=(a.menu_sel+1)%n
   elif key in("1","2","3","4","5","6","7","8","9"):
    f=int(key)-1
    if f<n:a.menu_sel=f;key="enter"
   if key=="enter" and n:
    j=a.overlay
    if j=="zoom":a._exec_zoom(a.menu_sel)
    elif j=="points":a._exec_points(a.menu_sel)
    elif j=="more":return a._exec_more(a.menu_sel)
    elif j=="modes":a._exec_modes(a.menu_sel)
   return None
  if key in("clear","esc","quit"):return "back"
  if key=="f1":a.toggle_trace();return None
  if key=="f2":a._open_zoom_menu();return None
  if key=="f3":a._open_points_menu();return None
  if key=="f4":a._open_table();return None
  if key=="f5":a._open_more_menu();return None
  if key=="+":
   g=0.5*(a.vx0+a.vx1);h=0.5*(a.vy0+a.vy1)
   if a.trace_on:
    i=a._trace_pt()
    if i:g,h=i
   a._zoom_at(g,h,0.75);return None
  if key in("-","neg"):
   g=0.5*(a.vx0+a.vx1);h=0.5*(a.vy0+a.vy1)
   if a.trace_on:
    i=a._trace_pt()
    if i:g,h=i
   a._zoom_at(g,h,1.333333);return None
  if a.trace_on:
   if key in("left","right"):
    d=1.0 if key=="right" else-1.0
    if a.mode in("param","polar"):
     a.tx+=d*(a.t1-a.t0)/48.0
     if a.tx<a.t0:a.tx=a.t0
     elif a.tx>a.t1:a.tx=a.t1
    else:a.tx+=d*(a.vx1-a.vx0)/40.0
    a.readout_note="";a._follow_trace();return None
   if key in("up","down"):
    if a.mode=="func" and len(a.compiled)>1:a.trace_idx=(a.trace_idx+(1 if key=="down" else-1))%len(a.compiled);a.kp_dirty=True
    elif a.mode=="field" and len(a.field_curves)>1:a.trace_idx=(a.trace_idx+1)%len(a.field_curves)
    return None
   if key=="enter":
    if a.mode=="func":
     if a.kp_dirty:a.detect_key_points()
     if a.key_points:
      b=None
      for p in a.key_points:
       if p["x"]>a.tx+1e-4:b=p;break
      if b is None:b=a.key_points[0]
      a.tx=b["x"];a.readout_note=b["kind"]+" "+b["exact"];a._follow_trace()
    return None
  else:
   k=(a.vx1-a.vx0)*0.14;l=(a.vy1-a.vy0)*0.14
   if key=="left":a.vx0-=k;a.vx1-=k;a.kp_dirty=True
   elif key=="right":a.vx0+=k;a.vx1+=k;a.kp_dirty=True
   elif key=="up":a.vy0+=l;a.vy1+=l;a.kp_dirty=True
   elif key=="down":a.vy0-=l;a.vy1-=l;a.kp_dirty=True
   if a.mode=="field" and key in("left","right","up","down"):a._recompute_field_curves()
  return None
 def _key_to_char(a,key):
  if len(key)==1 and 32<=ord(key)<127:return key
  m={"neg":"-","var_x":"x","lparen":"(","rparen":")","comma":",","sq":"^2","sqrt":"sqrt(","sin":"sin(","cos":"cos(","tan":"tan(","ln":"ln(","log":"log("};return m.get(key,"")
 def render(a):
  e=a._theme();feui.clear(e["bg"])
  if a.overlay=="table":a._render_table(e);feui.flush();return
  if a.mode=="func" and a.kp_dirty and a.compiled:a.detect_key_points()
  c="TRACE" if a.trace_on else "PAN"
  if a.mode=="implicit":c="CONIC"
  elif a.mode=="param":c="PARAM"
  elif a.mode=="polar":c="POLAR"
  elif a.mode=="field":c="FIELD"
  d="GRAPH  "+c
  if a.status_msg:d=a.status_msg
  feui.draw_chrome_header(d,"FlowEvo",e);a._render_grid_axes(e)
  if a.mode=="func" and a.area_range is not None and a.compiled:a._render_area_shade(e)
  if a.mode=="func":a._render_funcs(e)
  elif a.mode=="implicit":a._render_implicit(e)
  elif a.mode in("param","polar"):a._render_param_polar(e)
  elif a.mode=="field":a._render_field(e)
  if a.data_points:
   for(l,m)in a.data_points:
    i,j=a._px(l),a._py(m)
    if 2<=i<SCREEN_W-2 and PLOT_TOP+2<=j<PLOT_BOT-2:feui.draw_circle(i,j,3,e["fg"],fill=True)
  a._render_overlays_on_plot(e)
  if a.mode=="func" and a.key_points:a._render_key_points(e)
  if a.minmax_pts:
   for(n,o,p)in a.minmax_pts:
    i,j=a._px(n),a._py(o)
    if 0<=i<SCREEN_W and PLOT_TOP<=j<PLOT_BOT:feui.draw_circle(i,j,4,e["error"],fill=True)
  if a.trace_on:
   k=a._trace_pt()
   if k is not None:
    g,h=a._px(k[0]),a._py(k[1])
    if 0<=g<SCREEN_W and PLOT_TOP<=h<=PLOT_BOT:feui.draw_circle(g,h,4,e["accent"],fill=True);feui.draw_circle(g,h,5,e["fg"],fill=False)
  a._render_readout(e);f="trace" if a.trace_on else "pan";b=0
  if a.overlay=="zoom":b=1
  elif a.overlay=="points":b=2
  elif a.overlay in("more","modes"):b=4
  feui.draw_softkeys([f,"zoom","points","table","more"],b,e)
  if a.overlay in("zoom","points","more","modes"):a._render_menu_overlay(e)
  elif a.overlay=="prompt":a._render_prompt_overlay(e)
  feui.flush()
 def _render_grid_axes(a,th):
  l=_nice_step(a.vx1-a.vx0,SCREEN_W,52);m=_nice_step(a.vy1-a.vy0,PLOT_H,40);h=a._px(0.0);p=a._py(0.0)
  if a.grid_on:
   d=int(math.ceil(a.vx0/l));i=int(math.floor(a.vx1/l))
   for k in range(d,min(i+1,d+25)):
    n=a._px(k*l)
    if 0<=n<SCREEN_W:feui.draw_line(n,PLOT_TOP,n,PLOT_BOT,th["grid"])
   d=int(math.ceil(a.vy0/m));i=int(math.floor(a.vy1/m))
   for k in range(d,min(i+1,d+20)):
    o=a._py(k*m)
    if PLOT_TOP<=o<=PLOT_BOT:feui.draw_line(0,o,SCREEN_W-1,o,th["grid"])
  if 0<=h<SCREEN_W:feui.draw_line(h,PLOT_TOP,h,PLOT_BOT,th["muted"])
  if PLOT_TOP<=p<=PLOT_BOT:feui.draw_line(0,p,SCREEN_W-1,p,th["muted"])
  b=p+3
  if b<PLOT_TOP+2:b=PLOT_TOP+2
  elif b>PLOT_BOT-12:b=PLOT_BOT-12
  d=int(math.ceil(a.vx0/l));i=int(math.floor(a.vx1/l));c=-50
  for k in range(d,min(i+1,d+25)):
   if k==0:continue
   e=k*l;n=a._px(e);f=_fmt_num(e,4);j=feui.text_width(f,"sm");g=n-j//2
   if g>c+6 and g>=2 and g+j<=SCREEN_W-2:feui.draw_text(g,b,f,th["muted"],"sm");c=g+j
  d=int(math.ceil(a.vy0/m));i=int(math.floor(a.vy1/m))
  for k in range(d,min(i+1,d+20)):
   if k==0:continue
   e=k*m;o=a._py(e);f=_fmt_num(e,4);j=feui.text_width(f,"sm")
   if h<6:g=3
   elif h>SCREEN_W-6:g=SCREEN_W-j-3
   elif h-j-4>=2:g=h-j-4
   else:g=h+4
   q=o-5
   if PLOT_TOP+2<=q<=PLOT_BOT-12:feui.draw_text(g,q,f,th["muted"],"sm")
 def _render_area_shade(d,th):
  a,b,_=d.area_range;j=max(0,d._px(a));k=min(SCREEN_W-1,d._px(b));l=d._py(0.0);e=max(PLOT_TOP,min(PLOT_BOT,l));f=th["accent_bg"]
  for c in range(j,k+1,2):
   x=d._col_x(c);y=d._eval_f(d.trace_idx,x)
   if y is None:continue
   h=max(PLOT_TOP,min(PLOT_BOT,d._py(y)));g=min(h,e);i=max(h,e)
   if i>g:feui.fill_rect(c,g,2,i-g,f)
 def _draw_clipped_seg(c,x1,y1,x2,y2,color):
  if(y1<PLOT_TOP and y2<PLOT_TOP)or(y1>PLOT_BOT and y2>PLOT_BOT):return
  if(x1<0 and x2<0)or(x1>=SCREEN_W and x2>=SCREEN_W):return
  b=x2-x1;a=y2-y1
  if y1<PLOT_TOP and a!=0:t=float(PLOT_TOP-y1)/float(a);x1=int(round(x1+b*t));y1=PLOT_TOP
  elif y1>PLOT_BOT and a!=0:t=float(PLOT_BOT-y1)/float(a);x1=int(round(x1+b*t));y1=PLOT_BOT
  b=x2-x1;a=y2-y1
  if y2<PLOT_TOP and a!=0:t=float(PLOT_TOP-y1)/float(a);x2=int(round(x1+b*t));y2=PLOT_TOP
  elif y2>PLOT_BOT and a!=0:t=float(PLOT_BOT-y1)/float(a);x2=int(round(x1+b*t));y2=PLOT_BOT
  if x1<0:x1=0
  if x1>=SCREEN_W:x1=SCREEN_W-1
  if x2<0:x2=0
  if x2>=SCREEN_W:x2=SCREEN_W-1
  feui.draw_line(x1,y1,x2,y2,color)
 def _render_funcs(b,th):
  f=2
  for g in range(len(b.compiled)):
   h=b._curve_color(g);c=None;d=None;a=None;e=b.vy1-b.vy0
   for i in range(0,SCREEN_W,f):
    x=b._col_x(i);y=b._eval_f(g,x)
    if y is None:c=None;d=None;a=None;continue
    j=b._py(y)
    if c is not None:
     if abs(y-a)<e*3.5 or(y*a>=0):
      b._draw_clipped_seg(c,d,i,j,h)
      if PLOT_TOP<=j+1<=PLOT_BOT and PLOT_TOP<=d+1<=PLOT_BOT:b._draw_clipped_seg(c,d+1,i,j+1,h)
    c=i;d=j;a=y
 def _render_implicit(a,th):import fegrx;return fegrx._render_implicit(a,th)
 def _render_param_polar(a,th):import fegrx;return fegrx._render_param_polar(a,th)
 def _render_field(a,th):import fegrx;return fegrx._render_field(a,th)
 def _render_key_points(a,th):import fegrx;return fegrx._render_key_points(a,th)
 def _render_overlays_on_plot(a,th):import fegrx;return fegrx._render_overlays_on_plot(a,th)
 def _render_readout(a,th):
  b=[]
  if a.trace_on:
   e=a._trace_pt()
   if a.mode=="polar":r=a._eval_polar_r(a.tx);s="\u03b8="+_fmt_num(a.tx,4)+"  r="+(_fmt_num(r,4)if r is not None else "undef")
   elif a.mode=="param":
    if e:s="t="+_fmt_num(a.tx,3)+"  ("+_fmt_num(e[0],3)+", "+_fmt_num(e[1],3)+")"
    else:s="t="+_fmt_num(a.tx,3)+"  undef"
   else:
    if e:s="x="+_fmt_num(e[0],4)+"  y="+_fmt_num(e[1],4)
    else:s="x="+_fmt_num(a.tx,4)+"  y=undef"
   b.append(s)
   if a.tan_on or a.norm_on or a.osc_on:
    m,R,_=a._trace_slope_and_radius();c=[]
    if(a.tan_on or a.norm_on)and m is not None:c.append("m="+_fmt_num(m,4))
    if a.osc_on:c.append("R="+(_fmt_num(R,4)if R is not None else "\u221e"))
    if c:b.append("  ".join(c))
  if a.readout_note:b.append(a.readout_note)
  if not b:return
  h=feui.line_height("sm");d=len(b)*(h+2)+4;f=PLOT_BOT-d-2;feui.fill_rect(4,f,SCREEN_W-8,d,th["card_bg"]);feui.draw_rect(4,f,SCREEN_W-8,d,th["border"]);y=f+2
  for i,j in enumerate(b):g=th["accent"]if(i==len(b)-1 and a.readout_note)else th["fg"];feui.draw_text(8,y,j[:48],g,"sm");y+=h+2
 def _render_menu_overlay(a,th):import fegrx;return fegrx._render_menu_overlay(a,th)
 def _render_prompt_overlay(a,th):import fegrx;return fegrx._render_prompt_overlay(a,th)
 def _render_table(a,th):import fegrx;return fegrx._render_table(a,th)

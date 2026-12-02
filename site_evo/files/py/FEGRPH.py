import gc;import math;import sys;import feui;import fenum;SCREEN_W=320;SCREEN_H=240;HEADER_H=17;SOFTKEY_Y=222;PLOT_TOP=HEADER_H;PLOT_BOT=SOFTKEY_Y-1;PLOT_H=PLOT_BOT-PLOT_TOP
def _is_finite(v):
 if v is None:return False
 try:return not(math.isnan(v)or math.isinf(v))
 except Exception:return False
_fmt_num=feui._fmt_short
def _nice_step(span,pixels,min_px):
 if span<=0 or pixels<=0:return 1.0
 b=span*float(min_px)/float(pixels)
 if b<=0 or not _is_finite(b):return 1.0
 a,k=1.0,0
 while a*10.0<=b and k<40:a*=10.0;k+=1
 k=0
 while a>b and k<40:a/=10.0;k+=1
 r=b/a;c=1.0 if r<=1.0 else(2.0 if r<=2.0 else(5.0 if r<=5.0 else 10.0));return c*a
def _parse_float_expr(s,env=None,angle_mode="rad"):
 if not s:return None
 a=s.strip()
 if not a:return None
 v=fenum.eval_float(a,None,env=env,angle_mode=angle_mode)
 if _is_finite(v):return float(v)
 try:return float(a)
 except Exception:return None
def _compile_expr(expr_str):c=fenum.compile_float(expr_str);return c if c is not None else expr_str
def _a(a):
 s=(a or "").strip()
 if not s:return "func",["x^3 - 3*x"]
 low=s.lower()
 if not any(t in low for t in("plot","graph(","=","y'","dy/dx","theta","\u03b8","[",";",",")):return "func",[s]
 import fegrut;b=fegrut.detect_mode_and_parse(s)
 if getattr(gc,"mem_free",None)is not None:sys.modules.pop("fegrut",None);gc.collect()
 return b
class GraphScreen:
 def __init__(a,app,expr_str="x^3 - 3*x",mode=None,points=None):a.app=app;a.raw_expr=expr_str or "x^3 - 3*x";a.mode="func";a.exprs=[];a.compiled=[];a.vx0,a.vx1,a.vy0,a.vy1=-10.0,10.0,-6.5,6.5;a.t0,a.t1=0.0,2.0*math.pi;a.grid_on,a.trace_on,a.trace_idx,a.tx=True,False,0,0.0;a.labels_on,a.key_points,a.kp_dirty=True,[],True;a.tan_on=a.norm_on=a.osc_on=False;a.area_range=a.minmax_pts=None;a.readout_note=a.status_msg="";a.data_points=points or[];a.field_ics=[(0.0,1.0)];a.field_curves=[];a.deriv_added=False;a.overlay=None;a.menu_sel=a.menu_scroll=a.menu_anchor=0;a.menu_items=[];a.menu_title="";a.table_x0,a.table_step=-4.0,1.0;a.prompt_queue=[];a.prompt_vals={};a.prompt_buf="";a.prompt_cb=None;a.set_expr(a.raw_expr,mode=mode)
 def _theme(a):return a.app.theme
 def _angle(a):return a.app.angle_mode
 def _env(a):return a.app.env
 def _curve_color(b,idx):a=b._theme();c=(a.get("curve1",a["accent"]),a.get("curve2",a["error"]),a.get("curve3",a["ok"]),a.get("accent",(36,92,204)),);return c[idx&3]
 def set_expr(self,expr_str,mode=None):
  self.raw_expr=(expr_str or "x^3 - 3*x").strip();a,parts=_a(self.raw_expr);self.mode=mode if mode else a
  if self.mode=="param" and len(parts)<2:parts=[parts[0]if parts else "3*cos(t)","2*sin(t)"]
  self.exprs=[p.replace("\u03b8","theta")for p in parts if p]or["x"];self.compiled=[_compile_expr(e)for e in self.exprs];self.trace_on=self.tan_on=self.norm_on=self.osc_on=self.deriv_added=False;self.area_range=self.minmax_pts=None;self.readout_note="";self.kp_dirty=True;self.key_points=[];self.trace_idx=0
  if self.mode=="func":self.vx0,self.vx1,self.vy0,self.vy1=-6.0,6.0,-6.0,6.0;self._auto_window_func();self.tx=0.0
  elif self.mode=="implicit":self.vx0,self.vx1=-8.0,8.0;self._square_view();self.tx=0.0
  elif self.mode in("param","polar"):self.t0,self.t1=0.0,2.0*math.pi;self._fit_parametric_or_polar();self.tx=self.t0 if self.mode=="param" else 0.0
  elif self.mode=="field":self.vx0,self.vx1=-5.0,5.0;self._square_view();self.field_ics=[(0.0,1.0)];self._recompute_field_curves();self.tx=0.0
  if self.data_points:self._fit_data_points()
 def set_points(a,xs,ys,fit_expr=None):
  a.data_points=[]
  for i in range(min(len(xs),len(ys))):
   try:a.data_points.append((float(xs[i]),float(ys[i])))
   except Exception:pass
  if fit_expr:a.set_expr(fit_expr,mode="func")
  else:a.mode,a.exprs,a.compiled="func",[],[]
  a._fit_data_points()
 def _fit_data_points(self):
  if not self.data_points:return
  e=[p[0]for p in self.data_points];f=[p[1]for p in self.data_points];a,b,c,d=min(e),max(e),min(f),max(f);g,h=max(1.0,(b-a)*0.2),max(1.0,(d-c)*0.25);self.vx0,self.vx1,self.vy0,self.vy1=a-g,b+g,c-h,d+h
 def _eval_f(a,idx,x):
  if idx<0 or idx>=len(a.compiled):return None
  return fenum.eval_float(a.compiled[idx],{"x":x},env=a._env(),angle_mode=a._angle())
 def _eval_xy(a,idx,x,y):
  if idx<0 or idx>=len(a.compiled):return None
  return fenum.eval_float(a.compiled[idx],{"x":x,"y":y},env=a._env(),angle_mode=a._angle())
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
  b,c=a._env(),a._angle()
  if a.mode=="param" and len(a.compiled)>=2:
   d={"t":t,"x":t};x=fenum.eval_float(a.compiled[0],d,env=b,angle_mode=c);y=fenum.eval_float(a.compiled[1],d,env=b,angle_mode=c)
   if x is not None and y is not None:return(x,y)
  elif a.mode=="polar" and a.compiled:
   r=fenum.eval_float(a.compiled[0],{"theta":t,"t":t,"x":t},env=b,angle_mode=c)
   if r is not None:return(r*math.cos(t),r*math.sin(t))
  return None
 def _eval_polar_r(a,th):
  if not a.compiled:return None
  return fenum.eval_float(a.compiled[0],{"theta":th,"t":th,"x":th},env=a._env(),angle_mode=a._angle())
 def _auto_window_func(a):
  if not a.compiled:return
  b,c,n=[],0,64
  for i in range(n+1):
   y=a._eval_f(0,a.vx0+(a.vx1-a.vx0)*i/float(n))
   if y is not None and abs(y)<1e4:
    b.append(y)
    if-6.0<=y<=6.0:c+=1
  if not b:a.vx0,a.vx1,a.vy0,a.vy1=-10.0,10.0,-10.0,10.0;return
  d,e=min(b),max(b)
  if c*4>=len(b)and(e-d)>=2.5:a.vy0,a.vy1=-6.0,6.0;return
  b.sort();d,e=b[max(0,len(b)//10)],b[min(len(b)-1,len(b)*9//10)]
  if e-d<1e-4:d,e=d-3.0,e+3.0
  f=(e-d)*0.35;a.vy0,a.vy1=d-f,e+f
 def _fit_y(a):
  if not a.compiled:return
  b=c=None
  for e in range(len(a.compiled)):
   for i in range(81):
    y=a._eval_f(e,a.vx0+(a.vx1-a.vx0)*i/80.0)
    if y is not None and abs(y)<1e5:b=y if(b is None or y<b)else b;c=y if(c is None or y>c)else c
  if b is None:a.vy0,a.vy1=-10.0,10.0;return
  if c-b<1e-4:b,c=b-2.0,c+2.0
  d=(c-b)*0.25;a.vy0,a.vy1=b-d,c+d
 def _fit_parametric_or_polar(a):
  c=d=e=f=None
  for i in range(121):
   g=a._eval_param_pt(a.t0+(a.t1-a.t0)*i/120.0)
   if g is None or abs(g[0])>1e4 or abs(g[1])>1e4:continue
   x,y=g;c=x if(c is None or x<c)else c;d=x if(d is None or x>d)else d;e=y if(e is None or y<e)else e;f=y if(f is None or y>f)else f
  if c is None:a.vx0,a.vx1=-5.0,5.0;a._square_view();return
  j,k=0.5*(c+d),0.5*(e+f);w,h=max(2.0,(d-c)*1.35),max(2.0,(f-e)*1.35);b=float(SCREEN_W)/float(PLOT_H)
  if w/h<b:w=h*b
  else:h=w/b
  a.vx0,a.vx1,a.vy0,a.vy1=j-w*0.5,j+w*0.5,k-h*0.5,k+h*0.5
 def _square_view(a):b=0.5*(a.vy0+a.vy1);h=(a.vx1-a.vx0)*float(PLOT_H)/float(SCREEN_W);a.vy0,a.vy1=b-h*0.5,b+h*0.5
 def _px(a,x):return int(round((x-a.vx0)*(SCREEN_W-1)/(a.vx1-a.vx0)))
 def _py(a,y):return int(round(PLOT_TOP+(a.vy1-y)*(PLOT_H-1)/(a.vy1-a.vy0)))
 def _col_x(a,px):return a.vx0+(a.vx1-a.vx0)*float(px)/float(SCREEN_W-1)
 def _bisect(j,fn,a,b,iters=22):
  e,g=fn(a),fn(b)
  if e is None or g is None:return None
  if abs(e)<1e-9:return a
  if abs(g)<1e-9:return b
  if e*g>0:return None
  h,i,d=a,b,e
  for _ in range(iters):
   c=0.5*(h+i);f=fn(c)
   if f is None or abs(f)<1e-9:return c
   if d*f<=0:i=c
   else:h,d=c,f
  return 0.5*(h+i)
 def _slope_func(a,idx,x):h=max(1e-5,(a.vx1-a.vx0)/4000.0);b,c=a._eval_f(idx,x-h),a._eval_f(idx,x+h);return None if(b is None or c is None)else(c-b)/(2.0*h)
 def _curv_func(a,idx,x):
  H=max(1e-4,(a.vx1-a.vx0)/100.0);f=a._eval_f(idx,x);b,c=a._eval_f(idx,x-H),a._eval_f(idx,x+H);d,e=a._eval_f(idx,x-2.0*H),a._eval_f(idx,x+2.0*H)
  if None in(f,b,c,d,e):return None
  return(4.0*(c-2.0*f+b)/(H*H)-(e-2.0*f+d)/(4.0*H*H))/3.0
 def _recompute_field_curves(a):import fegrx;return fegrx._recompute_field_curves(a)
 def detect_key_points(a):
  try:import fegrx;return fegrx.detect_key_points(a)
  except MemoryError:a.key_points,a.kp_dirty=[],False;gc.collect()
 def _trace_pt(self):
  if self.mode=="func":y=self._eval_f(self.trace_idx,self.tx);return None if y is None else(self.tx,y)
  if self.mode in("param","polar"):return self._eval_param_pt(self.tx)
  if self.mode=="field" and self.field_curves:
   a=self.field_curves[self.trace_idx%len(self.field_curves)]
   if a:return min(a,key=lambda p:abs(p[0]-self.tx))
  return None
 def _trace_slope_and_radius(a):import fegrx;return fegrx._trace_slope_and_radius(a)
 def _simpson(c,idx,a,b,n=64):import fegrx;return fegrx._simpson(c,idx,a,b,n)
 def set_area(c,a,b):import fegrx;return fegrx.set_area(c,a,b)
 def compute_interval_minmax(c,a,b):import fegrx;return fegrx.compute_interval_minmax(c,a,b)
 def toggle_trace(a):
  a.trace_on=not a.trace_on
  if a.trace_on:a.tx=a.t0 if a.mode in("param","polar")else 0.5*(a.vx0+a.vx1)
 def toggle_tangent(a):
  a.tan_on=not a.tan_on
  if a.tan_on and not a.trace_on:a.toggle_trace()
 def toggle_normal(a):
  a.norm_on=not a.norm_on
  if a.norm_on and not a.trace_on:a.toggle_trace()
 def toggle_osculating(a):
  a.osc_on=not a.osc_on
  if a.osc_on:
   a._square_view()
   if not a.trace_on:a.toggle_trace()
 def toggle_labels(a):a.labels_on=not a.labels_on
 def _open_zoom_menu(a):import fegrut;return fegrut._open_zoom_menu(a)
 def _open_points_menu(a):import fegrut;return fegrut._open_points_menu(a)
 def _open_more_menu(a):import fegrut;return fegrut._open_more_menu(a)
 def _open_modes_menu(a):import fegrut;return fegrut._open_modes_menu(a)
 def _open_table(a):import fegrut;return fegrut._open_table(a)
 def _start_prompt(a,specs,done_cb):import fegrut;return fegrut._start_prompt(a,specs,done_cb)
 def _exec_zoom(a,idx):import fegrut;return fegrut._exec_zoom(a,idx)
 def _apply_window_prompt(a,vals):import fegrut;return fegrut._apply_window_prompt(a,vals)
 def _exec_points(a,idx):import fegrut;return fegrut._exec_points(a,idx)
 def _apply_field_ic(a,vals):import fegrut;return fegrut._apply_field_ic(a,vals)
 def _apply_area_prompt(a,vals):import fegrut;return fegrut._apply_area_prompt(a,vals)
 def _apply_minmax_prompt(a,vals):import fegrut;return fegrut._apply_minmax_prompt(a,vals)
 def _apply_value_at_prompt(a,vals):import fegrut;return fegrut._apply_value_at_prompt(a,vals)
 def _exec_more(a,idx):import fegrut;return fegrut._exec_more(a,idx)
 def _exec_modes(a,idx):import fegrut;return fegrut._exec_modes(a,idx)
 def _apply_edit_expr(a,vals):import fegrut;return fegrut._apply_edit_expr(a,vals)
 def _zoom_at(a,cx,cy,factor):
  w,h=(a.vx1-a.vx0)*factor,(a.vy1-a.vy0)*factor
  if w<1e-4 or w>1e6 or h<1e-4 or h>1e6:return
  a.vx0,a.vx1=cx+(a.vx0-cx)*factor,cx+(a.vx1-cx)*factor;a.vy0,a.vy1=cy+(a.vy0-cy)*factor,cy+(a.vy1-cy)*factor;a.kp_dirty=True
  if a.mode=="field":a._recompute_field_curves()
 def _follow_trace(a):
  b=a._trace_pt()
  if b is None:return
  x,y=b;w,h=a.vx1-a.vx0,a.vy1-a.vy0
  if x<a.vx0+w*0.08 or x>a.vx1-w*0.08:a.vx0,a.vx1,a.kp_dirty=x-w*0.5,x+w*0.5,True
  if y<a.vy0+h*0.1 or y>a.vy1-h*0.1:a.vy0,a.vy1,a.kp_dirty=y-h*0.5,y+h*0.5,True
 def step_key(self,key):
  self.status_msg=""
  if self.overlay is not None:import fegrut;return fegrut.step_overlay_key(self,key)
  if key in("clear","esc","quit"):return "back"
  if key=="f1":self.toggle_trace();return None
  if key=="f2":self._open_zoom_menu();return None
  if key=="f3":self._open_points_menu();return None
  if key=="f4":self._open_table();return None
  if key=="f5":self._open_more_menu();return None
  if key in("+","-","neg"):
   e,f=0.5*(self.vx0+self.vx1),0.5*(self.vy0+self.vy1)
   if self.trace_on:
    g=self._trace_pt()
    if g:e,f=g
   self._zoom_at(e,f,0.75 if key=="+" else 1.333333);return None
  if self.trace_on:
   if key in("left","right"):
    d=1.0 if key=="right" else-1.0
    if self.mode in("param","polar"):self.tx=max(self.t0,min(self.t1,self.tx+d*(self.t1-self.t0)/48.0))
    else:self.tx+=d*(self.vx1-self.vx0)/40.0
    self.readout_note="";self._follow_trace();return None
   if key in("up","down"):
    if self.mode=="func" and len(self.compiled)>1:self.trace_idx=(self.trace_idx+(1 if key=="down" else-1))%len(self.compiled);self.kp_dirty=True
    elif self.mode=="field" and len(self.field_curves)>1:self.trace_idx=(self.trace_idx+1)%len(self.field_curves)
    return None
   if key=="enter" and self.mode=="func":
    if self.kp_dirty:self.detect_key_points()
    if self.key_points:a=next((kp for kp in self.key_points if kp["x"]>self.tx+1e-4),self.key_points[0]);self.tx=a["x"];self.readout_note=a["kind"]+" "+a["exact"];self._follow_trace()
    return None
  else:
   b,c=(self.vx1-self.vx0)*0.14,(self.vy1-self.vy0)*0.14
   if key=="left":self.vx0-=b;self.vx1-=b;self.kp_dirty=True
   elif key=="right":self.vx0+=b;self.vx1+=b;self.kp_dirty=True
   elif key=="up":self.vy0+=c;self.vy1+=c;self.kp_dirty=True
   elif key=="down":self.vy0-=c;self.vy1-=c;self.kp_dirty=True
   if self.mode=="field" and key in("left","right","up","down"):self._recompute_field_curves()
  return None
 def render(a):
  b=a._theme();feui.clear(b["bg"])
  if a.overlay=="table":import fegrut;fegrut._render_table(a,b);feui.flush();return
  if a.mode=="func" and a.kp_dirty and a.compiled:a.detect_key_points()
  d={"implicit":"CONIC","param":"PARAM","polar":"POLAR","field":"FIELD"};c=d.get(a.mode,"TRACE" if a.trace_on else "PAN");feui.draw_chrome_header(a.status_msg or("GRAPH  "+c),"FlowEvo",b);a._render_grid_axes(b)
  if a.mode=="func" and a.area_range is not None and a.compiled:a._render_area_shade(b)
  if a.mode=="func":a._render_funcs(b)
  else:
   import fegrx
   if a.mode=="implicit":fegrx._render_implicit(a,b)
   elif a.mode in("param","polar"):fegrx._render_param_polar(a,b)
   elif a.mode=="field":fegrx._render_field(a,b)
  if a.data_points:
   for(k,l)in a.data_points:
    g,h=a._px(k),a._py(l)
    if 2<=g<SCREEN_W-2 and PLOT_TOP+2<=h<PLOT_BOT-2:feui.draw_circle(g,h,3,b["fg"],fill=True)
  if a.trace_on:import fegrx;fegrx._render_overlays_on_plot(a,b)
  if a.mode=="func" and a.key_points:import fegrx;fegrx._render_key_points(a,b)
  if a.minmax_pts:
   for(m,n,_)in a.minmax_pts:
    g,h=a._px(m),a._py(n)
    if 0<=g<SCREEN_W and PLOT_TOP<=h<PLOT_BOT:feui.draw_circle(g,h,4,b["error"],fill=True)
  if a.trace_on:
   j=a._trace_pt()
   if j is not None:
    e,f=a._px(j[0]),a._py(j[1])
    if 0<=e<SCREEN_W and PLOT_TOP<=f<=PLOT_BOT:feui.draw_circle(e,f,4,b["accent"],fill=True);feui.draw_circle(e,f,5,b["fg"],fill=False)
  a._render_readout(b);i={"zoom":1,"points":2,"more":4,"modes":4}.get(a.overlay,0);feui.draw_softkeys(["trace" if a.trace_on else "pan","zoom","points","table","more"],i,b)
  if a.overlay in("zoom","points","more","modes"):import fegrut;fegrut._render_menu_overlay(a,b)
  elif a.overlay=="prompt":import fegrut;fegrut._render_prompt_overlay(a,b)
  feui.flush()
 def _render_grid_axes(a,th):
  l=_nice_step(a.vx1-a.vx0,SCREEN_W,52);m=_nice_step(a.vy1-a.vy0,PLOT_H,40);f,n=a._px(0.0),a._py(0.0)
  if a.grid_on:
   c,g=int(math.ceil(a.vx0/l)),int(math.floor(a.vx1/l))
   for k in range(c,min(g+1,c+25)):
    o=a._px(k*l)
    if 0<=o<SCREEN_W:feui.draw_line(o,PLOT_TOP,o,PLOT_BOT,th["grid"])
   c,g=int(math.ceil(a.vy0/m)),int(math.floor(a.vy1/m))
   for k in range(c,min(g+1,c+20)):
    p=a._py(k*m)
    if PLOT_TOP<=p<=PLOT_BOT:feui.draw_line(0,p,SCREEN_W-1,p,th["grid"])
  if 0<=f<SCREEN_W:feui.draw_line(f,PLOT_TOP,f,PLOT_BOT,th["muted"])
  if PLOT_TOP<=n<=PLOT_BOT:feui.draw_line(0,n,SCREEN_W-1,n,th["muted"])
  h=max(PLOT_TOP+2,min(PLOT_BOT-12,n+3));c,g=int(math.ceil(a.vx0/l)),int(math.floor(a.vx1/l));b=-50
  for k in range(c,min(g+1,c+25)):
   if k==0:continue
   d=k*l;e=_fmt_num(d,4);i=feui.text_width(e,"sm");j=a._px(d)-i//2
   if j>b+6 and j>=2 and j+i<=SCREEN_W-2:feui.draw_text(j,h,e,th["muted"],"sm");b=j+i
  c,g=int(math.ceil(a.vy0/m)),int(math.floor(a.vy1/m))
  for k in range(c,min(g+1,c+20)):
   if k==0:continue
   d=k*m;e=_fmt_num(d,4);i=feui.text_width(e,"sm");j=3 if f<6 else(SCREEN_W-i-3 if f>SCREEN_W-6 else(f-i-4 if f-i-4>=2 else f+4));q=a._py(d)-5
   if PLOT_TOP+2<=q<=PLOT_BOT-12:feui.draw_text(j,q,e,th["muted"],"sm")
 def _render_area_shade(d,th):
  a,b,_=d.area_range;j,k=max(0,d._px(a)),min(SCREEN_W-1,d._px(b));e=max(PLOT_TOP,min(PLOT_BOT,d._py(0.0)));f=th["accent_bg"]
  for c in range(j,k+1,2):
   y=d._eval_f(d.trace_idx,d._col_x(c))
   if y is None:continue
   h=max(PLOT_TOP,min(PLOT_BOT,d._py(y)));g,i=min(h,e),max(h,e)
   if i>g:feui.fill_rect(c,g,2,i-g,f)
 def _draw_clipped_seg(c,x1,y1,x2,y2,color):
  if(y1<PLOT_TOP and y2<PLOT_TOP)or(y1>PLOT_BOT and y2>PLOT_BOT):return
  if(x1<0 and x2<0)or(x1>=SCREEN_W and x2>=SCREEN_W):return
  b,a=x2-x1,y2-y1
  if y1<PLOT_TOP and a!=0:x1,y1=int(round(x1+b*float(PLOT_TOP-y1)/float(a))),PLOT_TOP
  elif y1>PLOT_BOT and a!=0:x1,y1=int(round(x1+b*float(PLOT_BOT-y1)/float(a))),PLOT_BOT
  b,a=x2-x1,y2-y1
  if y2<PLOT_TOP and a!=0:x2,y2=int(round(x1+b*float(PLOT_TOP-y1)/float(a))),PLOT_TOP
  elif y2>PLOT_BOT and a!=0:x2,y2=int(round(x1+b*float(PLOT_BOT-y1)/float(a))),PLOT_BOT
  feui.draw_line(max(0,min(SCREEN_W-1,x1)),y1,max(0,min(SCREEN_W-1,x2)),y2,color)
 def _render_funcs(a,th):
  e=a.vy1-a.vy0
  for f in range(len(a.compiled)):
   g=a._curve_color(f);b=c=d=None
   for h in range(0,SCREEN_W,2):
    y=a._eval_f(f,a._col_x(h))
    if y is None:b=c=d=None;continue
    i=a._py(y)
    if b is not None and(abs(y-d)<e*3.5 or y*d>=0):
     a._draw_clipped_seg(b,c,h,i,g)
     if PLOT_TOP<=i+1<=PLOT_BOT and PLOT_TOP<=c+1<=PLOT_BOT:a._draw_clipped_seg(b,c+1,h,i+1,g)
    b,c,d=h,i,y
 def _render_readout(a,th):
  b=[]
  if a.trace_on:
   e=a._trace_pt()
   if a.mode=="polar":r=a._eval_polar_r(a.tx);s="\u03b8="+_fmt_num(a.tx,4)+"  r="+(_fmt_num(r,4)if r is not None else "undef")
   elif a.mode=="param":s="t="+_fmt_num(a.tx,3)+("  ("+_fmt_num(e[0],3)+", "+_fmt_num(e[1],3)+")" if e else "  undef")
   else:s=("x="+_fmt_num(e[0],4)+"  y="+_fmt_num(e[1],4))if e else("x="+_fmt_num(a.tx,4)+"  y=undef")
   b.append(s)
   if a.tan_on or a.norm_on or a.osc_on:
    m,R,_=a._trace_slope_and_radius();c=[]
    if(a.tan_on or a.norm_on)and m is not None:c.append("m="+_fmt_num(m,4))
    if a.osc_on:c.append("R="+(_fmt_num(R,4)if R is not None else "\u221e"))
    if c:b.append("  ".join(c))
  if a.readout_note:b.append(a.readout_note)
  if not b:return
  g=feui.line_height("sm");d=len(b)*(g+2)+4;f=PLOT_BOT-d-2;feui.fill_rect(4,f,SCREEN_W-8,d,th["card_bg"]);feui.draw_rect(4,f,SCREEN_W-8,d,th["border"]);y=f+2
  for i,h in enumerate(b):feui.draw_text(8,y,h[:48],th["accent"]if(i==len(b)-1 and a.readout_note)else th["fg"],"sm");y+=g+2

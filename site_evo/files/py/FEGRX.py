import math;import feui;from fegrph import(SCREEN_W,SCREEN_H,HEADER_H,SOFTKEY_Y,PLOT_TOP,PLOT_BOT,PLOT_H,_is_finite,_fmt_num,_exact_nice_label,_parse_float_expr,_compile_expr,)
def _recompute_field_curves(self):
 self.field_curves=[]
 if self.mode!="field":return
 a=self.vx1-self.vx0;h=a/80.0
 for(i,j)in self.field_ics:
  f=[(i,j)];x,y=i,j
  for _ in range(90):
   b=self._eval_slope_field(x,y)
   if b is None or abs(b)>1e4:break
   c=self._eval_slope_field(x+0.5*h,y+0.5*h*b)
   if c is None:break
   d=self._eval_slope_field(x+0.5*h,y+0.5*h*c)
   if d is None:break
   g=self._eval_slope_field(x+h,y+h*d)
   if g is None:break
   y=y+(h/6.0)*(b+2.0*c+2.0*d+g);x=x+h
   if not _is_finite(y)or abs(y)>1e4 or x>self.vx1+a*0.2:break
   f.append((x,y))
  e=[];x,y=i,j
  for _ in range(90):
   b=self._eval_slope_field(x,y)
   if b is None or abs(b)>1e4:break
   c=self._eval_slope_field(x-0.5*h,y-0.5*h*b)
   if c is None:break
   d=self._eval_slope_field(x-0.5*h,y-0.5*h*c)
   if d is None:break
   g=self._eval_slope_field(x-h,y-h*d)
   if g is None:break
   y=y-(h/6.0)*(b+2.0*c+2.0*d+g);x=x-h
   if not _is_finite(y)or abs(y)>1e4 or x<self.vx0-a*0.2:break
   e.append((x,y))
  e.reverse();self.field_curves.append(e+f)
def detect_key_points(self):
 self.key_points=[];self.kp_dirty=False
 if self.mode!="func" or not self.compiled:return
 idx=self.trace_idx if self.trace_idx<len(self.compiled)else 0;e=self.vx1-self.vx0;n=120;dx=e/float(n);xs=[self.vx0+i*dx for i in range(n+1)];k=[self._eval_f(idx,x)for x in xs];tol_dup=e*0.012
 def add_kp(kind,x,y):
  if not _is_finite(x)or not _is_finite(y):return
  if x<self.vx0-1e-4 or x>self.vx1+1e-4:return
  if abs(y)>1e5:return
  for a in self.key_points:
   if abs(a["x"]-x)<tol_dup and abs(a["y"]-y)<(self.vy1-self.vy0)*0.03:
    if kind not in a["kind"]:a["kind"]=a["kind"]+"/"+kind
    return
  b=_exact_nice_label(x);c=_exact_nice_label(y);self.key_points.append({"kind":kind,"x":x,"y":y,"f":idx,"label":"("+_fmt_num(x,3)+", "+_fmt_num(y,3)+")","exact":"("+b+", "+c+")"})
 b=lambda t:self._eval_f(idx,t)
 for i in range(n):
  f,l=k[i],k[i+1]
  if f is None or l is None:continue
  if abs(f)<1e-7:add_kp("Zero",xs[i],0.0)
  elif f*l<0 and abs(l-f)<(self.vy1-self.vy0)*10.0:
   r=self._bisect(b,xs[i],xs[i+1])
   if r is not None:
    c=b(r)
    if c is not None and abs(c)<(self.vy1-self.vy0)*0.2:add_kp("Zero",r,0.0)
  elif i>0 and k[i-1]is not None:
   if abs(f)<abs(k[i-1])and abs(f)<=abs(l)and abs(f)<(self.vy1-self.vy0)*0.02:
    r=self._bisect(lambda t:self._slope_func(idx,t),xs[i-1],xs[i+1])
    if r is not None:
     c=b(r)
     if c is not None and abs(c)<1e-3:add_kp("Zero",r,0.0)
 u=[self._slope_func(idx,x)for x in xs];g=lambda t:self._slope_func(idx,t)
 for i in range(n):
  m,p=u[i],u[i+1]
  if m is None or p is None:continue
  if m*p<0 and abs(p-m)<1e4:
   r=self._bisect(g,xs[i],xs[i+1])
   if r is not None:
    c=b(r)
    if c is not None:kind="Local max" if m>0 else "Local min";add_kp(kind,r,c)
 o=[]
 for i in range(0,n+1,2):o.append((xs[i],self._curv_func(idx,xs[i])))
 h=lambda t:self._curv_func(idx,t)
 for i in range(len(o)-1):
  w,q=o[i];z,s=o[i+1]
  if q is None or s is None:continue
  if q*s<0 and abs(s-q)<1e4:
   r=self._bisect(h,w,z,iters=18)
   if r is not None:
    c=b(r)
    if c is not None:add_kp("Inflection",r,c)
 if self.vx0<=0.0<=self.vx1:
  v=b(0.0)
  if v is not None:add_kp("y-int",0.0,v)
 if len(self.compiled)>=2:
  a=lambda t:((self._eval_f(0,t)-self._eval_f(1,t))if(self._eval_f(0,t)is not None and self._eval_f(1,t)is not None)else None);d=a(xs[0])
  for i in range(n):
   j=a(xs[i+1])
   if d is not None and j is not None and d*j<0:
    r=self._bisect(a,xs[i],xs[i+1])
    if r is not None:
     c=self._eval_f(0,r)
     if c is not None:add_kp("Intersect",r,c)
   d=j
 self.key_points.sort(key=lambda kp:kp["x"])
 if len(self.key_points)>16:self.key_points=self.key_points[:16]
def _trace_slope_and_radius(self):
 p=self._trace_pt()
 if p is None:return None,None,None
 x,y=p
 if self.mode=="func":
  m=self._slope_func(self.trace_idx,x);d=self._curv_func(self.trace_idx,x)
  if m is None:return None,None,None
  R=None;a=None
  if d is not None and abs(d)>1e-7:s=1.0+m*m;R=(s*math.sqrt(s))/abs(d);f=x-m*s/d;g=y+s/d;a=(f,g)
  return m,R,a
 if self.mode in("param","polar"):
  h=(self.t1-self.t0)/2000.0;H=(self.t1-self.t0)/100.0;i=self._eval_param_pt(self.tx-h);j=self._eval_param_pt(self.tx+h)
  if i is None or j is None:return None,None,None
  c=(j[0]-i[0])/(2.0*h);e=(j[1]-i[1])/(2.0*h);m=None if abs(c)<1e-6 else e/c;k=self._eval_param_pt(self.tx-H);l=self._eval_param_pt(self.tx+H);R=None;a=None
  if k is not None and l is not None:
   n=(l[0]-2.0*x+k[0])/(H*H);o=(l[1]-2.0*y+k[1])/(H*H);s=c*c+e*e;b=c*o-e*n
   if abs(b)>1e-7:R=(s*math.sqrt(s))/abs(b);f=x-e*s/b;g=y+c*s/b;a=(f,g)
  return m,R,a
 if self.mode=="field":m=self._eval_slope_field(x,y);return m,None,None
 return None,None,None
def _simpson(self,idx,a,b,n=64):
 if a==b:return 0.0
 d=1.0
 if b<a:a,b=b,a;d=-1.0
 h=(b-a)/float(n);c=0.0
 for i in range(n+1):
  x=a+i*h;y=self._eval_f(idx,x)
  if y is None:return None
  w=1.0 if(i==0 or i==n)else(4.0 if(i&1)else 2.0);c+=w*y
 return d*c*h/3.0
def set_area(self,a,b):
 if a>b:a,b=b,a
 c=""
 if self.mode=="func" and self.exprs:
  try:
   e="integrate("+self.exprs[self.trace_idx]+", x, "+_fmt_num(a,5)+", "+_fmt_num(b,5)+")";import fecas;d=fecas.eval_cas(e,env=self._env(),simplify=True,angle_mode=self._angle())
   if d.get("ok")and d.get("exact"):
    c=d["exact"]
    if d.get("approx")and d["approx"]!=c:c=c+" \u2248 "+d["approx"]
  except Exception:c=""
  if not c:v=self._simpson(self.trace_idx,a,b);c=_fmt_num(v,5)if v is not None else "?"
 self.area_range=(a,b,c);self.readout_note="Area["+_fmt_num(a,3)+","+_fmt_num(b,3)+"] = "+c
def compute_interval_minmax(self,a,b):
 if a>b:a,b=b,a
 if self.mode!="func" or not self.compiled:return
 idx=self.trace_idx;f=[a,b];n=60;j=(b-a)/float(n);e=self._slope_func(idx,a)
 for i in range(1,n+1):
  x=a+i*j;s=self._slope_func(idx,x)
  if e is not None and s is not None and e*s<=0:
   r=self._bisect(lambda t:self._slope_func(idx,t),x-j,x,iters=16)
   if r is not None:f.append(r)
  e=s
 c=None;d=None
 for h in f:
  g=self._eval_f(idx,h)
  if g is None:continue
  if c is None or g>c[1]:c=(h,g)
  if d is None or g<d[1]:d=(h,g)
 if c and d:self.minmax_pts=[(c[0],c[1],"Max"),(d[0],d[1],"Min")];self.readout_note=("Max("+_fmt_num(c[0],3)+","+_fmt_num(c[1],3)+") " "Min("+_fmt_num(d[0],3)+","+_fmt_num(d[1],3)+")")
def _render_implicit(self,th):
 G=6;nx=(SCREEN_W-1)//G+2;A=(PLOT_H-1)//G+2;pw=(self.vx1-self.vx0)/float(SCREEN_W-1);B=(self.vy1-self.vy0)/float(PLOT_H-1);xs=[self.vx0+i*G*pw for i in range(nx)];b=(0,1,1,0,0);c=(0,0,1,1,0)
 for idx in range(len(self.compiled)):
  h=self._curve_color(idx);y=self.vy1;d=[self._eval_xy(idx,xs[i],y)for i in range(nx)]
  for r in range(A-1):
   g=PLOT_TOP+r*G;y_next=self.vy1-(r+1)*G*B;e=[self._eval_xy(idx,xs[i],y_next)for i in range(nx)]
   for i in range(nx-1):
    n=d[i];o=d[i+1];p=e[i+1];q=e[i]
    if n is None or o is None or p is None or q is None:continue
    u=1 if n>=0 else-1;v=1 if o>=0 else-1;w=1 if p>=0 else-1;x=1 if q>=0 else-1
    if u==v==w==x:continue
    s=(n,o,p,q);z=(u,v,w,x);a=[]
    for k in range(4):
     m=(k+1)&3
     if z[k]!=z[m]:f=s[k]-s[m];t=0.5 if abs(f)<1e-12 else s[k]/f;j=int(round((i+b[k]+(b[m]-b[k])*t)*G));l=int(round(g+(c[k]+(c[m]-c[k])*t)*G));a.append((j,l))
    if len(a)>=2:self._draw_clipped_seg(a[0][0],a[0][1],a[1][0],a[1][1],h)
    if len(a)==4:self._draw_clipped_seg(a[2][0],a[2][1],a[3][0],a[3][1],h)
   d=e
def _render_param_polar(self,th):
 b=self._curve_color(0);n=200;a=None
 for i in range(n+1):
  t=self.t0+(self.t1-self.t0)*i/float(n);c=self._eval_param_pt(t)
  if c is None:a=None;continue
  d,e=self._px(c[0]),self._py(c[1])
  if a is not None:
   if abs(d-a[0])<SCREEN_W and abs(e-a[1])<PLOT_H:self._draw_clipped_seg(a[0],a[1],d,e,b)
  a=(d,e)
def _render_field(self,th):
 h=16;i=11;d=6.0;f=float(SCREEN_W-1)/(self.vx1-self.vx0);g=float(PLOT_H-1)/(self.vy1-self.vy0)
 for r in range(i):
  k=PLOT_TOP+int((r+0.5)*PLOT_H/float(i));y=self.vy1-(k-PLOT_TOP)*(self.vy1-self.vy0)/float(PLOT_H-1)
  for c in range(h):
   l=int((c+0.5)*SCREEN_W/float(h));x=self.vx0+l*(self.vx1-self.vx0)/float(SCREEN_W-1);m=self._eval_slope_field(x,y)
   if m is None:continue
   a=1.0;b=-m*(g/f);j=math.sqrt(a*a+b*b)
   if j<1e-9:continue
   q=int(round(d*a/j));s=int(round(d*b/j));self._draw_clipped_seg(l-q,k-s,l+q,k+s,th["muted"])
 for n,o in enumerate(self.field_curves):
  p=self._curve_color(n);e=None
  for(x,y)in o:
   l,k=self._px(x),self._py(y)
   if e is not None:self._draw_clipped_seg(e[0],e[1],l,k,p)
   e=(l,k)
def _render_key_points(self,th):
 b=[];m=self._curve_color(self.trace_idx)
 for j in self.key_points:
  c=self._px(j["x"]);d=self._py(j["y"])
  if not(2<=c<SCREEN_W-2 and PLOT_TOP+2<=d<=PLOT_BOT-2):continue
  feui.draw_circle(c,d,3,m,fill=True)
 if not self.labels_on:return
 a=PLOT_BOT-(36 if(self.trace_on or self.readout_note)else 10);r=feui.line_height("sm")
 for j in self.key_points:
  c=self._px(j["x"]);d=self._py(j["y"])
  if not(4<=c<SCREEN_W-4 and PLOT_TOP+4<=d<=PLOT_BOT-4):continue
  k=j["label"];s=feui.text_width(k,"sm");e=s+6;g=r+3
  if "min" in j["kind"]:f=[(c-e//2,d+7),(c-e//2,d-g-7),(c+6,d+5),(c-e-6,d+5)]
  else:f=[(c-e//2,d-g-7),(c-e//2,d+7),(c+6,d-g-4),(c-e-6,d-g-4)]
  for(h,i)in f:
   if h<2 or h+e>SCREEN_W-2 or i<PLOT_TOP+2 or i+g>a:continue
   l=False
   for(n,o,p,q)in b:
    if h<p+2 and h+e+2>n and i<q+2 and i+g+2>o:l=True;break
   if not l:feui.fill_rrect(h,i,e,g,3,th["card_bg"]);feui.draw_rrect(h,i,e,g,3,th["border"]);feui.draw_text(h+3,i+2,k,th["fg"],"sm");b.append((h,i,h+e,i+g));break
def _render_overlays_on_plot(self,th):
 if not self.trace_on:return
 k=self._trace_pt()
 if k is None:
  if self.mode=="func":
   c=self._px(self.tx)
   if 0<=c<SCREEN_W:feui.draw_line(c,PLOT_TOP,c,PLOT_BOT,th["accent_bg"])
  return
 x,y=k;m,R,a=self._trace_slope_and_radius()
 if self.tan_on and m is not None:h=y+m*(self.vx0-x);j=y+m*(self.vx1-x);self._draw_clipped_seg(0,self._py(h),SCREEN_W-1,self._py(j),th["curve2"])
 if self.norm_on and m is not None:
  if abs(m)<1e-6:c=self._px(x);feui.draw_line(c,PLOT_TOP,c,PLOT_BOT,th["curve3"])
  else:l=-1.0/m;h=y+l*(self.vx0-x);j=y+l*(self.vx1-x);self._draw_clipped_seg(0,self._py(h),SCREEN_W-1,self._py(j),th["curve3"])
 if self.osc_on and R is not None and a is not None and R<(self.vx1-self.vx0)*5.0:
  o,p=a;d=56;b=None
  for i in range(d+1):
   g=2.0*math.pi*i/float(d);c=self._px(o+R*math.cos(g));n=self._py(p+R*math.sin(g))
   if b is not None:self._draw_clipped_seg(b[0],b[1],c,n,th["muted"])
   b=(c,n)
 e,f=self._px(x),self._py(y)
 if 0<=e<SCREEN_W and PLOT_TOP<=f<=PLOT_BOT:feui.draw_circle(e,f,4,th["accent"],fill=True);feui.draw_circle(e,f,5,th["fg"],fill=False)
def _render_menu_overlay(self,th):
 n=len(self.menu_items);a=8
 if self.menu_sel<self.menu_scroll:self.menu_scroll=self.menu_sel
 elif self.menu_sel>=self.menu_scroll+a:self.menu_scroll=self.menu_sel-a+1
 b=self.menu_items[self.menu_scroll:self.menu_scroll+a];k=18;g=216;l=20+len(b)*k+6;d=self.menu_anchor*64+32-g//2
 if d<4:d=4
 if d+g>SCREEN_W-4:d=SCREEN_W-4-g
 j=SOFTKEY_Y-l-2
 if j<HEADER_H+2:j=HEADER_H+2
 feui.fill_rect(d,j,g,l,th["card_bg"]);feui.draw_rect(d,j,g,l,th["border"]);feui.fill_rect(d+1,j+1,g-2,17,th["accent_bg"]);feui.draw_text(d+6,j+3,self.menu_title,th["accent"],"sm")
 for i,(m,e)in enumerate(b):
  c=self.menu_scroll+i;o=j+20+i*k;q=(c==self.menu_sel)
  if q:feui.fill_rect(d+3,o,g-6,k-1,th["sel_bg"]);p=th["sel_fg"];h=th["sel_fg"]
  else:p=th["fg"];h=th["muted"]
  f=str(c+1)+": " if c<9 else "   ";feui.draw_text(d+6,o+3,(f+m)[:24],p,"sm")
  if e:r=feui.text_width(e,"sm");feui.draw_text(d+g-r-8,o+3,e,h,"sm")
def _render_prompt_overlay(self,th):
 if not self.prompt_queue:return
 _,c,_=self.prompt_queue[0];d=240;f=68;a=(SCREEN_W-d)//2;b=(SCREEN_H-f)//2;feui.fill_rect(a,b,d,f,th["card_bg"]);feui.draw_rect(a,b,d,f,th["accent"]);feui.draw_text(a+10,b+8,c,th["fg"],"md");feui.fill_rect(a+10,b+28,d-20,20,th["bg"]);feui.draw_rect(a+10,b+28,d-20,20,th["border"]);e=self.prompt_buf;feui.draw_text(a+14,b+32,e[-28:],th["fg"],"md");g=a+14+feui.text_width(e[-28:],"md")
 if g<a+d-14:feui.fill_rect(g+1,b+31,2,14,th["accent"])
 feui.draw_text(a+10,b+53,"enter: OK   clear: cancel",th["muted"],"sm")
def _render_table(self,th):
 feui.draw_chrome_header("TABLE OF VALUES","FlowEvo",th);f=HEADER_H+2;d=18
 if self.mode=="param":b=["t","x(t)","y(t)"]
 elif self.mode=="polar":b=["\u03b8","r(\u03b8)","x","y"]
 else:b=["x"]+["y"+str(i+1)for i in range(min(3,max(1,len(self.compiled))))]
 m=len(b);n=SCREEN_W//m;feui.fill_rect(0,f,SCREEN_W,d,th["accent_bg"])
 for c,h in enumerate(b):feui.draw_text(c*n+8,f+3,h,th["accent"],"md")
 feui.draw_line(0,f+d,SCREEN_W-1,f+d,th["border"])
 for r in range(9):
  o=f+d+1+r*d
  if r&1:feui.fill_rect(0,o,SCREEN_W,d,th["card_bg"])
  e=self.table_x0+r*self.table_step;a=[_fmt_num(e,5)]
  if self.mode=="param":
   j=self._eval_param_pt(e)
   if j:a.append(_fmt_num(j[0],5));a.append(_fmt_num(j[1],5))
   else:a.extend(["undef","undef"])
  elif self.mode=="polar":
   g=self._eval_polar_r(e)
   if g is not None:a.append(_fmt_num(g,4));a.append(_fmt_num(g*math.cos(e),4));a.append(_fmt_num(g*math.sin(e),4))
   else:a.extend(["undef","undef","undef"])
  else:
   for i in range(m-1):p=self._eval_f(i,e);a.append(_fmt_num(p,5)if p is not None else "undef")
  for c,k in enumerate(a):l=th["accent"]if c==0 else th["fg"];feui.draw_text(c*n+8,o+3,k[:12],l,"sm")
 feui.draw_text(6,SOFTKEY_Y-14,"\u25b2/\u25bc scroll  \u25c0/\u25b6 step="+_fmt_num(self.table_step,3),th["muted"],"sm");feui.draw_softkeys(["","","","graph","back"],3,th)
def _open_zoom_menu(self):self.overlay="zoom";self.menu_title="Zoom";self.menu_anchor=1;self.menu_sel=0;self.menu_scroll=0;self.menu_items=[("Standard","[-10, 10]"),("Trig","[-2\u03c0, 2\u03c0]"),("Fit curve","auto Y"),("Square","1:1 aspect"),("Zoom in","+"),("Zoom out","-"),("Window...","custom")]
def _open_points_menu(self):
 if self.mode=="func" and self.kp_dirty:self.detect_key_points()
 self.overlay="points";self.menu_title="Key Points & Tools";self.menu_anchor=2;self.menu_sel=0;self.menu_scroll=0;a=[]
 if self.mode=="field":a.append(("Solution thru (x0,y0)","RK4"));a.append(("Clear solutions",""));a.append(("Tangent line","on" if self.tan_on else "off"));a.append(("Normal line","on" if self.norm_on else "off"))
 else:
  a.append(("Tangent line","on" if self.tan_on else "off"));a.append(("Normal line","on" if self.norm_on else "off"));a.append(("Osculating circle","on" if self.osc_on else "off"))
  if self.mode=="func":
   a.append(("Integral area [a,b]","shade"));a.append(("Interval Max/Min","[a,b]"));a.append(("Value at x =","jump"));a.append(("Key point labels","on" if self.labels_on else "off"))
   for b in self.key_points:a.append((b["kind"]+" "+b["exact"],b["label"]))
 self.menu_items=a
def _open_more_menu(self):
 self.overlay="more";self.menu_title="Graph More";self.menu_anchor=4;self.menu_sel=0;self.menu_scroll=0;a=[("Graph mode...",self.mode),("Edit expression...","")]
 if self.mode=="func" and self.exprs:a.append(("Graph f'(x) too","on" if self.deriv_added else ""));a.append(("Analyze f(x)","card"))
 a.append(("Grid","on" if self.grid_on else "off"));a.append(("Clear overlays",""));a.append(("Back to Home","esc"));self.menu_items=a
def _open_modes_menu(self):self.overlay="modes";self.menu_title="Graph Mode";self.menu_anchor=4;self.menu_sel=0;self.menu_scroll=0;self.menu_items=[("Function y = f(x)","y=f(x)"),("Implicit F(x,y)=0","conic"),("Parametric (x(t),y(t))","x(t),y(t)"),("Polar r(\u03b8)","r(\u03b8)"),("Slope field y'=f(x,y)","ODE")]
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
 elif idx==1:self.vx0,self.vx1=-2.0*math.pi,2.0*math.pi;self.vy0,self.vy1=-4.0,4.0
 elif idx==2:
  if self.mode in("param","polar"):self._fit_parametric_or_polar()
  elif self.mode=="func":self._fit_y()
 elif idx==3:self._square_view()
 elif idx==4:self._zoom_at(a,b,0.5)
 elif idx==5:self._zoom_at(a,b,2.0)
 elif idx==6:self._start_prompt([("x0","Window x min",_fmt_num(self.vx0,4)),("x1","Window x max",_fmt_num(self.vx1,4)),("y0","Window y min",_fmt_num(self.vy0,4)),("y1","Window y max",_fmt_num(self.vy1,4))],self._apply_window_prompt);return
 self.kp_dirty=True
 if self.mode=="field":self._recompute_field_curves()
 self.overlay=None
def _apply_window_prompt(self,vals):
 a=_parse_float_expr(vals.get("x0",""),self._env(),self._angle());b=_parse_float_expr(vals.get("x1",""),self._env(),self._angle());c=_parse_float_expr(vals.get("y0",""),self._env(),self._angle());d=_parse_float_expr(vals.get("y1",""),self._env(),self._angle())
 if None not in(a,b,c,d)and a<b and c<d:
  self.vx0,self.vx1,self.vy0,self.vy1=a,b,c,d;self.kp_dirty=True
  if self.mode=="field":self._recompute_field_curves()
def _exec_points(self,idx):
 if self.mode=="field":
  if idx==0:self._start_prompt([("x0","Solution thru x0 =","0"),("y0","Solution thru y0 =","1")],self._apply_field_ic);return
  elif idx==1:self.field_ics=[];self.field_curves=[]
  elif idx==2:self.toggle_tangent()
  elif idx==3:self.toggle_normal()
  self.overlay=None;return
 if idx==0:self.toggle_tangent();self.overlay=None
 elif idx==1:self.toggle_normal();self.overlay=None
 elif idx==2:self.toggle_osculating();self.overlay=None
 elif self.mode=="func":
  if idx==3:self._start_prompt([("a","Integral area from x =","0"),("b","Integral area to x =","2")],self._apply_area_prompt)
  elif idx==4:self._start_prompt([("a","Max/Min from x =","-2"),("b","Max/Min to x =","2")],self._apply_minmax_prompt)
  elif idx==5:self._start_prompt([("x","Jump to value x =","0")],self._apply_value_at_prompt)
  elif idx==6:self.labels_on=not self.labels_on;self.overlay=None
  else:
   a=idx-7
   if 0<=a<len(self.key_points):b=self.key_points[a];self.trace_on=True;self.trace_idx=b["f"];self.tx=b["x"];self.readout_note=b["kind"]+" "+b["exact"];self._follow_trace()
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
  self.trace_on=True;self.tx=x;y=self._eval_f(self.trace_idx,x)
  if y is not None:self.readout_note="f("+_exact_nice_label(x)+") = "+_exact_nice_label(y)
  else:self.readout_note="Undefined at x="+_fmt_num(x,4)
  self._follow_trace()
def _exec_more(self,idx):
 a=self.menu_items[idx][0]
 if a.startswith("Graph mode"):self._open_modes_menu();return None
 if a.startswith("Edit expr"):self._start_prompt([("expr","Expression to graph",self.raw_expr)],self._apply_edit_expr);return None
 if a.startswith("Graph f'"):
  if self.mode=="func" and self.exprs and not self.deriv_added:
   try:
    import fecas;b=fecas.eval_cas("diff("+self.exprs[0]+", x)",env=self._env(),simplify=True,angle_mode=self._angle())
    if b.get("ok")and b.get("exact"):self.exprs.append(b["exact"]);self.compiled.append(_compile_expr(b["exact"]));self.deriv_added=True;self.kp_dirty=True
   except Exception:pass
  self.overlay=None;return None
 if a.startswith("Analyze"):
  self.overlay=None
  if self.exprs:return "analyze:"+self.exprs[0]
  return None
 if a=="Grid":self.grid_on=not self.grid_on;self.overlay=None;return None
 if a=="Clear overlays":self.tan_on=False;self.norm_on=False;self.osc_on=False;self.area_range=None;self.minmax_pts=None;self.readout_note="";self.overlay=None;return None
 if a.startswith("Back"):self.overlay=None;return "back"
 self.overlay=None;return None
def _exec_modes(self,idx):a=[("func","x^3 - 3*x","y = f(x)"),("implicit","x^2/9 + y^2/4 = 1","F(x, y) = 0"),("param","[3*cos(t), 2*sin(t)]","[x(t), y(t)]"),("polar","2*cos(2*theta)","r(theta)"),("field","x - y","y' = f(x, y)")];m,ex,b=a[idx%len(a)];self._start_prompt([("expr",b,ex)],lambda vals,mode_val=m:self.set_expr(vals.get("expr",ex),mode=mode_val))
def _apply_edit_expr(self,vals):
 s=vals.get("expr","").strip()
 if s:self.set_expr(s)

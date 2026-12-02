import gc;import math;import sys;import feui;from fegrph import(SCREEN_W,PLOT_TOP,PLOT_BOT,PLOT_H,_is_finite,_fmt_num,)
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
   c,d=int(p)//a,q//a;return str(c)if d==1 else(str(c)+"/"+str(d))
 for q in(1,2,3,4,6):
  r=val/(math.pi/q);p=round(r)
  if p!=0 and abs(r-p)<1e-4 and abs(p)<=12:g="" if p==1 else("-" if p==-1 else str(int(p)));return(g+"\u03c0")if q==1 else(g+"\u03c0/"+str(q))
 h=val*val;e=round(h)
 if 2<=e<=20 and abs(h-e)<1e-4:
  i=int(round(math.sqrt(e)))
  if i*i!=e:return("-" if val<0 else "")+"\u221a"+str(int(e))
 return _fmt_num(val,4)
def _recompute_field_curves(self):
 self.field_curves=[]
 if self.mode!="field":return
 b=self.vx1-self.vx0;h=b/80.0
 for(j,k)in self.field_ics:
  a=[]
  for d in(1.0,-1.0):
   c=d*h;e=[(j,k)]if d>0 else[];x,y=j,k
   for _ in range(90):
    f=self._eval_slope_field(x,y)
    if f is None or abs(f)>1e4:break
    g=self._eval_slope_field(x+0.5*c,y+0.5*c*f)
    if g is None:break
    i=self._eval_slope_field(x+0.5*c,y+0.5*c*g)
    if i is None:break
    l=self._eval_slope_field(x+c,y+c*i)
    if l is None:break
    y+=(c/6.0)*(f+2.0*g+2.0*i+l);x+=c
    if not _is_finite(y)or abs(y)>1e4 or x>self.vx1+b*0.2 or x<self.vx0-b*0.2:break
    e.append((x,y))
   a.append(e)
  a[1].reverse();self.field_curves.append(a[1]+a[0])
def detect_key_points(self):
 self.key_points=[];self.kp_dirty=False
 if self.mode!="func" or not self.compiled:return
 idx=self.trace_idx if self.trace_idx<len(self.compiled)else 0;f=self.vx1-self.vx0;n=120;dx=f/float(n);xs=[self.vx0+i*dx for i in range(n+1)];l=[self._eval_f(idx,x)for x in xs];tol_dup=f*0.012;yspan=self.vy1-self.vy0
 def add_kp(kind,x,y):
  if not _is_finite(x)or not _is_finite(y)or x<self.vx0-1e-4 or x>self.vx1+1e-4 or abs(y)>1e5:return
  for a in self.key_points:
   if abs(a["x"]-x)<tol_dup and abs(a["y"]-y)<yspan*0.03:
    if kind not in a["kind"]:a["kind"]=a["kind"]+"/"+kind
    return
  self.key_points.append({"kind":kind,"x":x,"y":y,"f":idx,"label":"("+_fmt_num(x,3)+", "+_fmt_num(y,3)+")","exact":"("+_exact_nice_label(x)+", "+_exact_nice_label(y)+")"})
 c=lambda t:self._eval_f(idx,t)
 for i in range(n):
  g,m=l[i],l[i+1]
  if g is None or m is None:continue
  if abs(g)<1e-7:add_kp("Zero",xs[i],0.0)
  elif g*m<0 and abs(m-g)<yspan*10.0:
   r=self._bisect(c,xs[i],xs[i+1])
   if r is not None:
    d=c(r)
    if d is not None and abs(d)<yspan*0.2:add_kp("Zero",r,0.0)
  elif i>0 and l[i-1]is not None:
   if abs(g)<abs(l[i-1])and abs(g)<=abs(m)and abs(g)<yspan*0.02:
    r=self._bisect(lambda t:self._slope_func(idx,t),xs[i-1],xs[i+1])
    if r is not None:
     d=c(r)
     if d is not None and abs(d)<1e-3:add_kp("Zero",r,0.0)
 v=[self._slope_func(idx,x)for x in xs];h=lambda t:self._slope_func(idx,t)
 for i in range(n):
  o,p=v[i],v[i+1]
  if o is not None and p is not None and o*p<0 and abs(p-o)<1e4:
   r=self._bisect(h,xs[i],xs[i+1])
   if r is not None:
    d=c(r)
    if d is not None:add_kp("Local max" if o>0 else "Local min",r,d)
 q=[(xs[i],self._curv_func(idx,xs[i]))for i in range(0,n+1,2)];j=lambda t:self._curv_func(idx,t)
 for i in range(len(q)-1):
  z,s=q[i];A,u=q[i+1]
  if s is not None and u is not None and s*u<0 and abs(u-s)<1e4:
   r=self._bisect(j,z,A,iters=18)
   if r is not None:
    d=c(r)
    if d is not None:add_kp("Inflection",r,d)
 if self.vx0<=0.0<=self.vx1:
  w=c(0.0)
  if w is not None:add_kp("y-int",0.0,w)
 if len(self.compiled)>=2:
  def diff_fn(t):a,b=self._eval_f(0,t),self._eval_f(1,t);return(a-b)if(a is not None and b is not None)else None
  e=diff_fn(xs[0])
  for i in range(n):
   k=diff_fn(xs[i+1])
   if e is not None and k is not None and e*k<0:
    r=self._bisect(diff_fn,xs[i],xs[i+1])
    if r is not None:
     d=self._eval_f(0,r)
     if d is not None:add_kp("Intersect",r,d)
   e=k
 self.key_points.sort(key=lambda kp:kp["x"])
 if len(self.key_points)>16:self.key_points=self.key_points[:16]
def _trace_slope_and_radius(self):
 n=self._trace_pt()
 if n is None:return None,None,None
 x,y=n
 if self.mode=="func":
  m=self._slope_func(self.trace_idx,x);d=self._curv_func(self.trace_idx,x)
  if m is None:return None,None,None
  R=a=None
  if d is not None and abs(d)>1e-7:s=1.0+m*m;R=(s*math.sqrt(s))/abs(d);a=(x-m*s/d,y+s/d)
  return m,R,a
 if self.mode in("param","polar"):
  h=(self.t1-self.t0)/2000.0;H=(self.t1-self.t0)/100.0;f,g=self._eval_param_pt(self.tx-h),self._eval_param_pt(self.tx+h)
  if f is None or g is None:return None,None,None
  c,e=(g[0]-f[0])/(2.0*h),(g[1]-f[1])/(2.0*h);m=None if abs(c)<1e-6 else e/c;i,j=self._eval_param_pt(self.tx-H),self._eval_param_pt(self.tx+H);R=a=None
  if i is not None and j is not None:
   k,l=(j[0]-2.0*x+i[0])/(H*H),(j[1]-2.0*y+i[1])/(H*H);s,b=c*c+e*e,c*l-e*k
   if abs(b)>1e-7:R=(s*math.sqrt(s))/abs(b);a=(x-e*s/b,y+c*s/b)
  return m,R,a
 if self.mode=="field":return self._eval_slope_field(x,y),None,None
 return None,None,None
def _simpson(self,idx,a,b,n=64):
 if a==b:return 0.0
 d=1.0
 if b<a:a,b,d=b,a,-1.0
 h,c=(b-a)/float(n),0.0
 for i in range(n+1):
  y=self._eval_f(idx,a+i*h)
  if y is None:return None
  c+=(1.0 if(i==0 or i==n)else(4.0 if(i&1)else 2.0))*y
 return d*c*h/3.0
def set_area(self,a,b):
 if a>b:a,b=b,a
 c=""
 if self.mode=="func" and self.exprs:
  try:
   e="integrate("+self.exprs[self.trace_idx]+", x, "+_fmt_num(a,5)+", "+_fmt_num(b,5)+")";import fecas;d=fecas.eval_cas(e,env=self._env(),simplify=True,angle_mode=self._angle(),want_forms=False)
   if d.get("ok")and d.get("exact"):
    c=d["exact"]
    if d.get("approx")and d["approx"]!=c:c=c+" \u2248 "+d["approx"]
   if getattr(gc,"mem_free",None)is not None:
    for m in("fecas","fesimp","fealg","fecalc","felim","fefmt","feparse","febase","fecore"):sys.modules.pop(m,None)
    gc.collect()
  except Exception:c=""
  if not c:v=_simpson(self,self.trace_idx,a,b);c=_fmt_num(v,5)if v is not None else "?"
 self.area_range=(a,b,c);self.readout_note="Area["+_fmt_num(a,3)+","+_fmt_num(b,3)+"] = "+c
def compute_interval_minmax(self,a,b):
 if a>b:a,b=b,a
 if self.mode!="func" or not self.compiled:return
 idx,f,n=self.trace_idx,[a,b],60;j=(b-a)/float(n);e=self._slope_func(idx,a)
 for i in range(1,n+1):
  x=a+i*j;s=self._slope_func(idx,x)
  if e is not None and s is not None and e*s<=0:
   r=self._bisect(lambda t:self._slope_func(idx,t),x-j,x,iters=16)
   if r is not None:f.append(r)
  e=s
 c=d=None
 for h in f:
  g=self._eval_f(idx,h)
  if g is None:continue
  if c is None or g>c[1]:c=(h,g)
  if d is None or g<d[1]:d=(h,g)
 if c and d:self.minmax_pts=[(c[0],c[1],"Max"),(d[0],d[1],"Min")];self.readout_note=("Max("+_fmt_num(c[0],3)+","+_fmt_num(c[1],3)+') Min('+_fmt_num(d[0],3)+","+_fmt_num(d[1],3)+")")
def _render_implicit(self,th):
 G=6;nx,m=(SCREEN_W-1)//G+2,(PLOT_H-1)//G+2;pw,n=(self.vx1-self.vx0)/float(SCREEN_W-1),(self.vy1-self.vy0)/float(PLOT_H-1);xs=[self.vx0+i*G*pw for i in range(nx)];b,c=(0,1,1,0,0),(0,0,1,1,0)
 for idx in range(len(self.compiled)):
  j=self._curve_color(idx);d=[self._eval_xy(idx,xs[i],self.vy1)for i in range(nx)]
  for r in range(m-1):
   g=PLOT_TOP+r*G;y_next=self.vy1-(r+1)*G*n;e=[self._eval_xy(idx,xs[i],y_next)for i in range(nx)]
   for i in range(nx-1):
    vs=(d[i],d[i+1],e[i+1],e[i])
    if None in vs:continue
    h=tuple(1 if v>=0 else-1 for v in vs)
    if h[0]==h[1]==h[2]==h[3]:continue
    a=[]
    for k in range(4):
     l=(k+1)&3
     if h[k]!=h[l]:f=vs[k]-vs[l];t=0.5 if abs(f)<1e-12 else vs[k]/f;a.append((int(round((i+b[k]+(b[l]-b[k])*t)*G)),int(round(g+(c[k]+(c[l]-c[k])*t)*G)),))
    if len(a)>=2:self._draw_clipped_seg(a[0][0],a[0][1],a[1][0],a[1][1],j)
    if len(a)==4:self._draw_clipped_seg(a[2][0],a[2][1],a[3][0],a[3][1],j)
   d=e
def _render_param_polar(self,th):
 b,n,a=self._curve_color(0),200,None
 for i in range(n+1):
  c=self._eval_param_pt(self.t0+(self.t1-self.t0)*i/float(n))
  if c is None:a=None;continue
  d,e=self._px(c[0]),self._py(c[1])
  if a is not None and abs(d-a[0])<SCREEN_W and abs(e-a[1])<PLOT_H:self._draw_clipped_seg(a[0],a[1],d,e,b)
  a=(d,e)
def _render_field(self,th):
 e,f,b=16,11,6.0;g=(float(PLOT_H-1)/(self.vy1-self.vy0))/(float(SCREEN_W-1)/(self.vx1-self.vx0))
 for r in range(f):
  h=PLOT_TOP+int((r+0.5)*PLOT_H/float(f));y=self.vy1-(h-PLOT_TOP)*(self.vy1-self.vy0)/float(PLOT_H-1)
  for c in range(e):
   i=int((c+0.5)*SCREEN_W/float(e));x=self.vx0+i*(self.vx1-self.vx0)/float(SCREEN_W-1);m=self._eval_slope_field(x,y)
   if m is None:continue
   a=-m*g;j=math.sqrt(1.0+a*a);o,p=int(round(b/j)),int(round(b*a/j));self._draw_clipped_seg(i-o,h-p,i+o,h+p,th["muted"])
 for k,l in enumerate(self.field_curves):
  n,d=self._curve_color(k),None
  for(x,y)in l:
   i,h=self._px(x),self._py(y)
   if d is not None:self._draw_clipped_seg(d[0],d[1],i,h,n)
   d=(i,h)
def _render_key_points(self,th):
 placed=[];g=self._curve_color(self.trace_idx)
 for e in self.key_points:
  b,c=self._px(e["x"]),self._py(e["y"])
  if 2<=b<SCREEN_W-2 and PLOT_TOP+2<=c<=PLOT_BOT-2:feui.draw_circle(b,c,3,g,fill=True)
 if not self.labels_on:return
 a=PLOT_BOT-(36 if(self.trace_on or self.readout_note)else 10);bh=feui.line_height("sm")+3
 for e in self.key_points:
  b,c=self._px(e["x"]),self._py(e["y"])
  if not(4<=b<SCREEN_W-4 and PLOT_TOP+4<=c<=PLOT_BOT-4):continue
  f=e["label"];bw=feui.text_width(f,"sm")+6
  if "min" in e["kind"]:d=((b-bw//2,c+7),(b-bw//2,c-bh-7),(b+6,c+5),(b-bw-6,c+5))
  else:d=((b-bw//2,c-bh-7),(b-bw//2,c+7),(b+6,c-bh-4),(b-bw-6,c-bh-4))
  for(bx,by)in d:
   if bx<2 or bx+bw>SCREEN_W-2 or by<PLOT_TOP+2 or by+bh>a:continue
   if not any(bx<ax1+2 and bx+bw+2>ax0 and by<ay1+2 and by+bh+2>ay0 for(ax0,ay0,ax1,ay1)in placed):feui.fill_rrect(bx,by,bw,bh,3,th["card_bg"]);feui.draw_rrect(bx,by,bw,bh,3,th["border"]);feui.draw_text(bx+3,by+2,f,th["fg"],"sm");placed.append((bx,by,bx+bw,by+bh));break
def _render_overlays_on_plot(self,th):
 if not self.trace_on:return
 g=self._trace_pt()
 if g is None:
  if self.mode=="func":
   e=self._px(self.tx)
   if 0<=e<SCREEN_W:feui.draw_line(e,PLOT_TOP,e,PLOT_BOT,th["accent_bg"])
  return
 x,y=g;m,R,a=_trace_slope_and_radius(self)
 if self.tan_on and m is not None:self._draw_clipped_seg(0,self._py(y+m*(self.vx0-x)),SCREEN_W-1,self._py(y+m*(self.vx1-x)),th["curve2"])
 if self.norm_on and m is not None:
  if abs(m)<1e-6:feui.draw_line(self._px(x),PLOT_TOP,self._px(x),PLOT_BOT,th["curve3"])
  else:h=-1.0/m;self._draw_clipped_seg(0,self._py(y+h*(self.vx0-x)),SCREEN_W-1,self._py(y+h*(self.vx1-x)),th["curve3"])
 if self.osc_on and R is not None and a is not None and R<(self.vx1-self.vx0)*5.0:
  k,l=a;b=None
  for i in range(57):
   f=2.0*math.pi*i/56.0;e,j=self._px(k+R*math.cos(f)),self._py(l+R*math.sin(f))
   if b is not None:self._draw_clipped_seg(b[0],b[1],e,j,th["muted"])
   b=(e,j)
 c,d=self._px(x),self._py(y)
 if 0<=c<SCREEN_W and PLOT_TOP<=d<=PLOT_BOT:feui.draw_circle(c,d,4,th["accent"],fill=True);feui.draw_circle(c,d,5,th["fg"],fill=False)

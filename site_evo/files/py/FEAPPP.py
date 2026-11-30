import math;import sys;import feui;W=320;H=240;HDR_H=16;SK_Y=222
def _get_fepkst():
 if "fepkst" in sys.modules:return sys.modules["fepkst"]
 try:import fepkst;return fepkst
 except Exception:return None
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
def _k2ch(k):
 if len(k)==1 and 32<=ord(k)<127:return k
 return{"neg":"-","var_x":"x","lparen":"(","rparen":")","comma":","}.get(k,"")
def _draw_pack_missing(hdr,feature,th):
 feui.draw_chrome_header(hdr,"Pack Missing",th);feui.fill_rrect(16,58,W-32,98,7,th["card_bg"]);feui.draw_rrect(16,58,W-32,98,7,th["border"]);feui.draw_text(28,70,"Pack not installed",th["error"],"md",bold=True);y=92
 for a in feui.wrap_text(feature+" requires the Stats, Probability & Analyze pack (FEPKST).",W-56,"sm"):feui.draw_text(28,y,a,th["fg"],"sm");y+=13
 feui.draw_text(28,136,"Install FEPKST via FlowEvo Installer",th["muted"],"sm");feui.draw_softkeys(["","","","","back"],-1,th)
class StatsScreen:
 FITS=(("lin","Linear"),("quad","Quadratic"),("exp","Exponential"),("pow","Power"),("ln","Logarithmic"))
 def __init__(a,app):a.app=app;a.view="data";a.sr=a.sc=a.scroll=a.ov_col=a.fit_sel=a.ed_sel=0;a.editing=False;a.buf="";a.err="";a.ov=a.fit=None
 def _commit(a):
  if not a.editing:return True
  c,a.editing,a.buf=a.buf.strip(),False,""
  if not c:return True
  import feparse;v=feparse.eval_num_ast(c,{},env=a.app.env,angle_mode=a.app.angle_mode)
  if v is None or math.isnan(v)or math.isinf(v):a.err="Not a number";return False
  b=a.app.stats_x if a.sc==0 else a.app.stats_y
  while len(b)<a.sr:b.append(0.0)
  if a.sr==len(b):b.append(float(v))
  else:b[a.sr]=float(v)
  a.app.save_session();return True
 def _open_ov(a,col):
  b=a.app.stats_x if col==0 else a.app.stats_y
  if not b:a.err="No data (press F5 -> demo)";return
  c=_get_fepkst();r=c.five_num_summary(b)if c else None
  if not r or not r.get("ok"):a.err="Invalid data";return
  a.ov_col,a.ov,a.view=col,r,"onevar"
 def _open_fit(a,idx):
  n=min(len(a.app.stats_x),len(a.app.stats_y))
  if n<2:a.err,a.view="Need >=2 (x,y) pairs","data";return
  b=_get_fepkst();r=None if not b else b.fit_regression(a.app.stats_x[:n],a.app.stats_y[:n],kind=a.FITS[idx%5][0])
  if not r or not r.get("ok"):a.err,a.view=(r.get("error")if r else "Fit failed"),"data";return
  a.fit,a.view=r,"fit"
 def step_key(a,key):
  a.err=""
  if _get_fepkst()is None:return("back",None)if key in("clear","esc","quit","enter","f5")else None
  if a.view=="onevar":
   if key in("clear","esc","quit","enter","f5"):a.view="data"
   elif key in("f1","f2"):a._open_ov(0 if key=="f1" else 1)
   return None
  if a.view=="fit_menu":
   if key in("clear","esc","f5"):a.view="data"
   elif key=="up":a.fit_sel=(a.fit_sel-1)%5
   elif key=="down":a.fit_sel=(a.fit_sel+1)%5
   elif key in("1","2","3","4","5"):a._open_fit(int(key)-1)
   elif key=="enter":a._open_fit(a.fit_sel)
   return None
  if a.view=="fit":
   if key in("clear","esc","quit","f5"):a.view="data"
   elif key=="f1":n=min(len(a.app.stats_x),len(a.app.stats_y));return("graph_fit",(a.app.stats_x[:n],a.app.stats_y[:n],a.fit.get("expr_str","")))
   elif key=="f3":a.view="fit_menu"
   return None
  if a.view=="edit_menu":
   if key in("clear","esc","f5"):a.view="data"
   elif key=="up":a.ed_sel=(a.ed_sel-1)%4
   elif key=="down":a.ed_sel=(a.ed_sel+1)%4
   elif key in("1","2","3","4"):a.ed_sel=int(key)-1;key="enter"
   if key=="enter":
    if a.ed_sel==0:a.app.stats_x=[1.0,2.0,3.0,4.0,5.0,6.0,7.0,8.0];a.app.stats_y=[52.0,58.0,61.0,65.0,69.0,74.0,79.0,85.0]
    elif a.ed_sel==1:a.app.stats_x=[]
    elif a.ed_sel==2:a.app.stats_y=[]
    else:a.app.stats_x,a.app.stats_y=[],[]
    a.sr=0;a.app.save_session();a.view="data"
   return None
  if key in("esc","quit"):return("back",None)
  if key=="clear":
   if a.editing:a.editing,a.buf=False,"";return None
   return("back",None)
  if key in("f1","f2"):a._commit();a._open_ov(0 if key=="f1" else 1);return None
  if key=="f3":a._commit();a.view="fit_menu";return None
  if key=="f4":
   a._commit();n=min(len(a.app.stats_x),len(a.app.stats_y))
   if n<1:a.err="Need >=1 (x,y) pair";return None
   return("graph_fit",(a.app.stats_x[:n],a.app.stats_y[:n],None))
  if key=="f5":a._commit();a.ed_sel,a.view=0,"edit_menu";return None
  d=max(len(a.app.stats_x),len(a.app.stats_y))
  if key=="up" and a._commit()and a.sr>0:a.sr-=1
  elif key=="down" and a._commit()and a.sr<d:a.sr+=1
  elif key=="left" and a._commit():a.sc=0
  elif key=="right" and a._commit():a.sc=1
  elif key=="enter":
   if a.editing:
    if a._commit():a.sr=min(max(len(a.app.stats_x),len(a.app.stats_y)),a.sr+1)
   else:b=a.app.stats_x if a.sc==0 else a.app.stats_y;a.editing,a.buf=True,(_fmt_short(b[a.sr],6)if a.sr<len(b)else "")
  elif key in("del","backspace"):
   if a.editing:a.buf=a.buf[:-1]
   else:
    b=a.app.stats_x if a.sc==0 else a.app.stats_y
    if a.sr<len(b):b.pop(a.sr);a.app.save_session()
  else:
   c=_k2ch(key)
   if c and c in "0123456789.-+/":
    if not a.editing:a.editing,a.buf=True,""
    if len(a.buf)<16:a.buf+=c
  return None
 def render(self):
  a=self.app.theme;feui.clear(a["bg"])
  if _get_fepkst()is None:_draw_pack_missing("STATISTICS","Statistics",a);feui.flush();return
  if self.view=="onevar":self._draw_ov(a)
  elif self.view=="fit":self._draw_fit(a)
  else:
   self._draw_data(a)
   if self.view=="fit_menu":feui.draw_popup_menu(80,96,[lbl for _,lbl in self.FITS],self.fit_sel,a,title="Fit Curve")
   elif self.view=="edit_menu":feui.draw_popup_menu(140,114,["Load example data","Clear X (L1)","Clear Y (L2)","Clear All"],self.ed_sel,a,title="Edit Data")
  feui.flush()
 def _draw_data(a,th):
  feui.draw_chrome_header("STATISTICS  DATA","FlowEvo",th);e,j,f,c=HDR_H+1,20,18,8;feui.fill_rect(0,e,W,j,th["accent_bg"]);feui.draw_text(8,e+5,"#",th["muted"],"sm");feui.draw_text(44,e+4,"x  L1",th["accent"],"md",bold=True);feui.draw_text(184,e+4,"y  L2",th["accent"],"md",bold=True);l=max(len(a.app.stats_x),len(a.app.stats_y))
  if a.sr<a.scroll:a.scroll=a.sr
  elif a.sr>=a.scroll+c:a.scroll=a.sr-c+1
  for r in range(c):
   i,d=a.scroll+r,e+j+r*f
   if r&1:feui.fill_rect(0,d,W,f,th["card_bg"])
   if i>l:continue
   if i<l:feui.draw_text(8,d+4,str(i+1),th["muted"],"sm")
   for k in(0,1):
    g,b=(a.app.stats_x,36)if k==0 else(a.app.stats_y,178);h=(i==a.sr and k==a.sc)
    if h:
     feui.fill_rrect(b,d+1,136,f-2,4,th["accent_bg"]if a.editing else th["sel_bg"])
     if a.editing:feui.draw_rrect(b,d+1,136,f-2,4,th["accent"])
    if h and a.editing:feui.draw_text(b+126,d+4,a.buf,th["fg"],"sm",align="right");feui.fill_rect(b+128,d+3,2,f-6,th["accent"])
    elif i<len(g):feui.draw_text(b+128,d+4,_fmt_short(g[i],6),th["sel_fg"]if h else th["fg"],"sm",align="right")
    elif i==l:feui.draw_text(b+128,d+4,"+",th["sel_fg"]if h else th["muted"],"sm",align="right")
  m=e+j+c*f+4
  if a.err:feui.draw_text(8,m,a.err,th["error"],"sm")
  else:feui.draw_text(8,m,str(min(len(a.app.stats_x),len(a.app.stats_y)))+" pairs  type+enter  F5:demo",th["muted"],"sm")
  feui.draw_softkeys(["x stats","y stats","fit","plot","edit"],-1,th)
 def _draw_ov(a,th):
  o=a.ov;feui.draw_chrome_header("STATS  "+("y" if a.ov_col else "x"),"FlowEvo",th);feui.draw_text(12,HDR_H+5,("y L2" if a.ov_col else "x L1")+"  "+str(o["n"])+" values",th["accent"],"md",bold=True);f,l,e,m,g=o["min"],o["Q1"],o["med"],o["Q3"],o["max"];lo,hi=(f-1.0,g+1.0)if f==g else(f,g);c=68;h=lambda v:24+int(round((v-lo)*(W-48)/(hi-lo)));A,B,M,C,Z=h(f),h(l),h(e),h(m),h(g);feui.fill_rect(A,c-1,max(1,B-A),2,th["fg"]);feui.fill_rect(C,c-1,max(1,Z-C),2,th["fg"]);feui.fill_rect(A,c-8,2,16,th["fg"]);feui.fill_rect(Z-1,c-8,2,16,th["fg"]);feui.fill_rrect(B,c-14,max(4,C-B+1),28,4,th["accent_bg"]);feui.draw_rrect(B,c-14,max(4,C-B+1),28,4,th["accent"]);feui.fill_rect(M-1,c-14,3,28,th["accent"]);b=-50
  for j,n,d in((A,f,False),(B,l,False),(M,e,True),(C,m,False),(Z,g,False)):
   s=_fmt_short(n,4);p=feui.text_width(s,"sm");q=max(4,min(W-p-4,j-p//2))
   if q>=b+5:feui.draw_text(q,c+20,s,th["accent"]if d else th["muted"],"sm",bold=d);b=q+p
  L=(("n",str(o["n"])),("mean",_fmt_short(o["mean"],5)),("sum",_fmt_short(o["sum"],5)),("sample SD",_fmt_short(o["sx"],5)),("pop SD",_fmt_short(o["sigma_x"],5)));R=(("min",_fmt_short(f,5)),("Q1",_fmt_short(l,5)),("median",_fmt_short(e,5)),("Q3",_fmt_short(m,5)),("max",_fmt_short(g,5)))
  for i in range(5):k=122+i*17;feui.draw_text(14,k,L[i][0],th["muted"],"sm");feui.draw_text(146,k,L[i][1],th["fg"],"sm",align="right");feui.draw_text(172,k,R[i][0],th["muted"],"sm");feui.draw_text(306,k,R[i][1],th["fg"],"sm",align="right")
  feui.draw_softkeys(["x","y","","","back"],a.ov_col,th)
 def _draw_fit(a,th):
  r=a.fit;feui.draw_chrome_header("FIT  "+str(r.get("name","")).upper(),"FlowEvo",th);feui.draw_text(12,HDR_H+5,r.get("name","")+"  y = "+r.get("form",""),th["accent"],"md",bold=True);_draw_spec2d_top(_safe_spec2d(r.get("eq","")),12,HDR_H+26,W-24,th["fg"],th,"md","center",42);b=112
  if r.get("r")is not None:feui.draw_text(14,b,"r = "+_fmt_short(r["r"],5),th["fg"],"md");b+=20
  if r.get("r2")is not None:feui.draw_text(14,b,"r\u00b2 = "+_fmt_short(r["r2"],5),th["accent"],"md",bold=True);b+=20
  feui.draw_text(14,b,str(r.get("n",0))+" points",th["muted"],"sm");bx,by,bw,bh=152,102,156,106;feui.fill_rrect(bx,by,bw,bh,6,th["card_bg"]);feui.draw_rrect(bx,by,bw,bh,6,th["border"]);n=min(len(a.app.stats_x),len(a.app.stats_y));g,h=a.app.stats_x[:n],a.app.stats_y[:n]
  if g and h:
   x0,x1=min(g),max(g);y0,y1=min(h),max(h);l,m=max(1e-3,(x1-x0)*0.15),max(1e-3,(y1-y0)*0.18);x0,x1,y0,y1=x0-l,x1+l,y0-m,y1+m;d=lambda v:bx+6+int(round((v-x0)*(bw-12)/(x1-x0)));e=lambda v:max(by+3,min(by+bh-3,by+bh-6-int(round((v-y0)*(bh-12)/(y1-y0)))));o=r.get("fn")
   if o:
    c=None
    for k in range(48):
     p=x0+(x1-x0)*k/47.0
     try:f=o(p)
     except Exception:f=None
     if f is not None and not math.isnan(f)and not math.isinf(f):
      j=(d(p),e(f))
      if c:feui.draw_line(c[0],c[1],j[0],j[1],th["accent"])
      c=j
     else:c=None
   for i in range(n):feui.draw_circle(d(g[i]),e(h[i]),2,th["fg"],fill=True)
  feui.draw_softkeys(["graph","","model","","back"],-1,th)
class ProbScreen:
 DISTS=(("normal","Normal"),("t","Student-t"),("chi2","Chi-square"),("binomial","Binomial"),("poisson","Poisson"));TESTS=(("ttest","1-Sample t-Test"),("tint","1-Sample t-Int"),("gof","Chi-Sq GOF"))
 def __init__(a,app):
  a.app=app;a.di=a.mi=a.fsel=a.psel=0;a.tid=a.pop=a.res=None;a.editing,a.buf=False,"";a.P={"normal":{"mu":0.0,"sigma":1.0,"a":-1.0,"b":1.0,"p":0.95},"t":{"df":10.0,"a":-2.0,"b":2.0,"p":0.95},"chi2":{"df":5.0,"a":1.0,"b":9.0,"p":0.95},"binomial":{"n":10.0,"p":0.5,"a":3.0,"b":7.0},"poisson":{"lam":4.0,"a":2.0,"b":6.0},"ttest":{"mu0":5.0,"xbar":6.0,"s":1.5,"n":16.0},"tint":{"xbar":6.0,"s":1.5,"n":16.0,"conf":0.95},"gof":{"obs":[18.0,22.0,20.0],"exp":[20.0,20.0,20.0]}}
  if _get_fepkst()is not None:a._calc()
 def _fields(a):
  if a.tid=="ttest":return(("mu0","\u03bc0"),("xbar","xbar"),("s","s"),("n","n"))
  if a.tid=="tint":return(("xbar","xbar"),("s","s"),("n","n"),("conf","C"))
  if a.tid=="gof":return()
  d=a.DISTS[a.di][0];b={"normal":[("mu","\u03bc"),("sigma","\u03c3")],"t":[("df","df")],"chi2":[("df","df")],"binomial":[("n","n"),("p","p")],"poisson":[("lam","\u03bb")]}[d]
  if a.mi==3 and d in("normal","t","chi2"):return tuple(b+[("p","area")])
  if a.mi==0:return tuple(b+[("a","lo"),("b","hi")])
  return tuple(b+([("b","x")]if a.mi==1 else[("a","x")]))
 def _calc(a):
  try:
   if a.tid in("ttest","tint"):a.res=_get_fepkst().dist_calc("t",a.tid,dict(a.P[a.tid]))
   elif a.tid=="gof":a.res=_get_fepkst().dist_calc("chi2","gof",dict(a.P["gof"]))
   else:
    d=a.DISTS[a.di][0];p=dict(a.P[d])
    if a.mi==3 and d in("normal","t","chi2"):a.res=_get_fepkst().dist_calc(d,"inv",p)
    else:
     if a.mi==1:p["a"]=-1e9 if d in("normal","t")else 0.0
     elif a.mi==2:p["b"]=1e9
     a.res=_get_fepkst().dist_calc(d,"cdf",p)
  except Exception as e:a.res={"ok":False,"error":str(e)}
 def _commit(a):
  if not a.editing:return
  a.editing=False;b=a._fields()
  if 0<=a.fsel<len(b):
   import feparse;v=feparse.eval_num_ast(a.buf,{},env=a.app.env,angle_mode=a.app.angle_mode)
   if v is not None and not math.isnan(v)and not math.isinf(v):a.P[a.tid or a.DISTS[a.di][0]][b[a.fsel][0]]=float(v)
  a.buf="";a._calc()
 def step_key(a,key):
  if _get_fepkst()is None:return("back",None)if key in("clear","esc","quit","enter","f5")else None
  if a.pop:
   b=a.DISTS if a.pop=="dist" else a.TESTS
   if key in("clear","esc","f5"):a.pop=None
   elif key=="up":a.psel=(a.psel-1)%len(b)
   elif key=="down":a.psel=(a.psel+1)%len(b)
   elif key in("1","2","3","4","5")and int(key)<=len(b):a.psel,key=int(key)-1,"enter"
   if key=="enter":
    if a.pop=="dist":
     a.tid,a.di=None,a.psel
     if a.DISTS[a.di][0]in("binomial","poisson")and a.mi==3:a.mi=0
    else:a.tid=a.TESTS[a.psel][0]
    a.fsel,a.pop=0,None;a._calc()
   return None
  if key in("esc","quit","f5"):return("back",None)
  if key=="clear":
   if a.editing:a.editing,a.buf=False,"";return None
   return("back",None)
  if key=="f1":a._commit();a.pop,a.psel="dist",a.di
  elif key=="f2" and not a.tid:a._commit();a.mi,a.fsel=(a.mi+1)%3,0;a._calc()
  elif key=="f3" and not a.tid and a.DISTS[a.di][0]in("normal","t","chi2"):a._commit();a.mi,a.fsel=(0 if a.mi==3 else 3),0;a._calc()
  elif key=="f4":a._commit();a.pop,a.psel="tests",0
  else:
   c=a._fields()
   if key in("left","up")and c:a._commit();a.fsel=(a.fsel-1)%len(c)
   elif key in("right","down")and c:a._commit();a.fsel=(a.fsel+1)%len(c)
   elif key=="enter":
    if a.editing:a._commit()
    elif c:d=a.tid or a.DISTS[a.di][0];a.editing,a.buf=True,_fmt_short(a.P[d][c[a.fsel][0]],5)
   elif key in("del","backspace")and a.editing:a.buf=a.buf[:-1]
   else:
    e=_k2ch(key)
    if e and e in "0123456789.-" and c:
     if not a.editing:a.editing,a.buf=True,""
     if len(a.buf)<12:a.buf+=e
  return None
 def render(self):
  c=self.app.theme;feui.clear(c["bg"])
  if _get_fepkst()is None:_draw_pack_missing("PROBABILITY","Probability",c);feui.flush();return
  feui.draw_chrome_header("PROBABILITY","FlowEvo",c);e=self._fields();a=self.tid or self.DISTS[self.di][0];d=dict(self.TESTS).get(self.tid)if self.tid else self.DISTS[self.di][1];x=10;feui.draw_text(x,HDR_H+6,d,c["accent"],"md",bold=True);x+=feui.text_width(d,"md",bold=True)+8;g=len(e)if self.tid else(2 if a in("normal","binomial")else 1)
  for i in range(min(g,len(e))):x=self._chip(i,e[i],a,x,HDR_H+3,c)
  self._plot(c);x=10
  for i in range(g,len(e)):x=self._chip(i,e[i],a,x,156,c)
  if self.res and self.res.get("ok"):
   f=self.res.get("result_str","")
   if self.tid:b=f
   elif self.mi==3:b="x = "+f
   elif self.mi==0:b="P("+_fmt_short(self.P[a]["a"],3)+"\u2264X\u2264"+_fmt_short(self.P[a]["b"],3)+")="+f
   elif self.mi==1:b="P(X\u2264"+_fmt_short(self.P[a]["b"],3)+")="+f
   else:b="P(X\u2265"+_fmt_short(self.P[a]["a"],3)+")="+f
   feui.draw_text(W//2,184,b,c["fg"],"md",bold=True,align="center",max_w=W-16);det=self.res.get("details")or[]
   if self.tid and det:feui.draw_text(W//2,202,"  ".join(k+"="+v for k,v in det[:3]),c["muted"],"sm",align="center",max_w=W-16)
  elif self.res:feui.draw_text(12,186,str(self.res.get("error","Error")),c["error"],"sm",max_w=W-24)
  h="" if self.tid else("a\u2264X\u2264b","X\u2264x","X\u2265x","inv")[self.mi];j="" if(self.tid or a in("binomial","poisson"))else("area" if self.mi==3 else "inverse");feui.draw_softkeys(["dist",h,j,"tests","back"],-1,c)
  if self.pop=="dist":feui.draw_popup_menu(8,100,[n for _,n in self.DISTS],self.psel,c,title="Distribution")
  elif self.pop=="tests":feui.draw_popup_menu(140,120,[n for _,n in self.TESTS],self.psel,c,title="Tests & Int.")
  feui.flush()
 def _chip(a,i,fd,bkt,x,y,th):
  k,b=fd;c=(i==a.fsel);feui.draw_text(x,y+4,b,th["muted"],"sm");x+=feui.text_width(b,"sm")+3;e=a.buf if(c and a.editing)else _fmt_short(a.P[bkt][k],4);d=max(26,feui.text_width(e,"sm")+10);feui.fill_rrect(x,y,d,17,4,th["accent_bg"]if c else th.get("tile_bg",th["card_bg"]))
  if c:feui.draw_rrect(x,y,d,17,4,th["accent"])
  feui.draw_text(x+d//2,y+4,e,th["accent"]if c else th["fg"],"sm",bold=c,align="center");return x+d+7
 def _plot(a,th):
  pl,pr,pt,pb=16,W-16,46,134;cv=(a.res.get("curve")or[])if(a.res and a.res.get("ok"))else[]
  if not cv:feui.draw_line(pl,pb,pr,pb,th["fg"]);return
  xlo,xhi=a.res.get("x_range")or(cv[0][0],cv[-1][0])
  if xhi<=xlo:xhi=xlo+1.0
  ym=max(p[1]for p in cv)or 1.0;f=lambda v:pl+int(round((v-xlo)*(pr-pl)/(xhi-xlo)));g=lambda v:pb-int(round((v/ym)*(pb-pt)))
  if a.res.get("discrete"):
   m=max(3,(pr-pl)//max(1,len(cv)+1)-2)
   for n,o,q in cv:h=max(1,pb-g(o));feui.fill_rect(f(n)-m//2,pb-h,m,h,th["accent"]if q else th["border"])
  else:
   for i in range(len(cv)-1):
    b,c,j=f(cv[i][0]),g(cv[i][1]),cv[i][2];d,e,k=f(cv[i+1][0]),g(cv[i+1][1]),cv[i+1][2]
    if j or k:
     l=(c+e)//2
     if pb>l:feui.fill_rect(b,l,max(1,d-b),pb-l,th["accent_bg"])
   for i in range(len(cv)-1):b,c,d,e=f(cv[i][0]),g(cv[i][1]),f(cv[i+1][0]),g(cv[i+1][1]);feui.draw_line(b,c,d,e,th["accent"]);feui.draw_line(b,max(pt,c-1),d,max(pt,e-1),th["accent"])
  feui.draw_line(pl-4,pb,pr+4,pb,th["fg"])
  for v in(xlo,0.5*(xlo+xhi),xhi):feui.draw_text(f(v),pb+4,_fmt_short(v,3),th["muted"],"sm",align="center")

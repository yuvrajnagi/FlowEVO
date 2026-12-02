import math;SCREEN_W=320;SCREEN_H=240
class PlotlibBackend:
 def __init__(a,tp):a.tp=tp;a._col=None;a._init_window()
 def _init_window(a):
  b=a.tp
  try:b.window(0,SCREEN_W-1,0,SCREEN_H-1)
  except Exception:pass
  try:b.axes('off')
  except Exception:pass
  try:b.pen('thin','solid')
  except Exception:pass
 def use_buffer(a):a._init_window()
 def set_color(a,r,g,b):
  c=(int(r),int(g),int(b))
  if c!=a._col:a.tp.color(c[0],c[1],c[2]);a._col=c
 def clear_bg(a,rgb):
  a._col=None
  try:a.tp.cls()
  except Exception:pass
  a._init_window();c=(int(rgb[0]),int(rgb[1]),int(rgb[2]))
  if c!=(255,255,255):a.set_color(c[0],c[1],c[2]);a.fill_rect(0,0,SCREEN_W,SCREEN_H)
 def draw_line(a,x1,y1,x2,y2):a.tp.line(int(x1),239-int(y1),int(x2),239-int(y2),'')
 def fill_rect(c,x,y,w,h):
  a,b,w,h=int(x),int(y),int(w),int(h)
  if w<=0 or h<=0:return
  e,f,d=a+w-1,b+h-1,c.tp.line
  if h==1:d(a,239-b,e,239-b,'')
  elif w==1:d(a,239-b,a,239-f,'')
  elif h<=w:
   for g in range(b,b+h):d(a,239-g,e,239-g,'')
  else:
   j,k=239-b,239-f
   for i in range(a,a+w):d(i,j,i,k,'')
 def draw_rect(a,x,y,w,h):
  b,g,w,h=int(x),int(y),int(w),int(h)
  if w<=0 or h<=0:return
  c,d,e,f=b+w-1,239-g,239-(g+h-1),a.tp.line;f(b,d,c,d,'')
  if h>1:f(b,e,c,e,'')
  if h>2:
   f(b,d-1,b,e+1,'')
   if w>1:f(c,d-1,c,e+1,'')
 def fill_circle(a,cx,cy,r):
  cx,cy,r=int(cx),int(cy),int(r)
  if r<=0:a.draw_line(cx,cy,cx,cy);return
  e,f=r*r,a.tp.line
  for b in range(-r,r+1):c=int(math.sqrt(max(0,e-b*b)));d=239-(cy+b);f(cx-c,d,cx+c,d,'')
 def draw_circle(a,cx,cy,r):
  cx,cy,r=int(cx),int(cy),int(r)
  if r<=0:a.draw_line(cx,cy,cx,cy);return
  b=12 if r<=5 else 24;c,e,f,j=(2.0*math.pi)/b,cx+r,cy,a.tp.line
  for i in range(1,b+1):d=i*c;g,h=int(cx+r*math.cos(d)+0.5),int(cy+r*math.sin(d)+0.5);j(e,239-f,g,239-h,'');e,f=g,h
 def draw_text(a,x,y,text):
  b=max(1,min(14,int(y)//17+1));c='left' if x<106 else('center' if x<214 else 'right')
  try:a.tp.text_at(b,str(text),c)
  except Exception:pass
 def paint_buffer(a):
  try:a.tp.show_plot()
  except Exception:pass
_a=PlotlibBackend

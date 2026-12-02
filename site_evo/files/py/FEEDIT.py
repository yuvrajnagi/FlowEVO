import gc;import sys;_i=' int defint integrate deriv diff limit lim sum logb log ln sqrt nthroot abs frac pow mat2 factor expand simplify solve csolve partfrac quo rem taylor series riemann analyze desolve sin cos tan arcsin arccos arctan asin acos atan csc sec cot sinh cosh tanh exp grad dot cross complete_square '
def _d():
 if getattr(gc,'mem_free',None)is not None and 'feedp' in sys.modules:del sys.modules['feedp'];gc.collect()
def _get_hint(key,prefix=False):import feedp;r=feedp._get_hint(key,prefix);_d();return r
def lookup_hint(text):import feedp;r=feedp.lookup_hint(text);_d();return r
def _get_func_tpl(name):import feedp;r=feedp._get_func_tpl(name);_d();return r
_WORD_TOKENS=('pi','oo','theta','Ans','inf');_f=('+','-','*','/','=','<','>','<=','>=','!=','->','=>',':=',',',';')
def _is_alpha(ch):return len(ch)==1 and(('a'<=ch<='z')or('A'<=ch<='Z'))
def _is_digit(ch):return len(ch)==1 and('0'<=ch<='9')
def _a(s):
 if not s:return True
 if s[0]=='-' and len(s)>1:return False
 d=0
 for i in range(len(s)):
  c=s[i]
  if c in '([{':d+=1
  elif c in ')]}':d-=1
  elif d==0 and c in '+-*/=<> ,;':return False
 return True
def _b(s):
 if not s:return True
 if not _a(s):return False
 d=0
 for c in s:
  if c in '([{':d+=1
  elif c in ')]}':d-=1
  elif d==0 and c=='^':return False
 return True
def _c(a,b):
 if not a or not b:return False
 if a in _WORD_TOKENS:
  c=b[0]
  if _is_alpha(c)or _is_digit(c):return True
 return False
class Slot:
 __slots__=('label','items','parent','slot_idx','default_val')
 def __init__(a,label='',items=None,parent=None,slot_idx=0,default_val=''):
  a.label=label;a.items=list(items)if items else[];a.parent=parent;a.slot_idx=slot_idx;a.default_val=default_val
  for b in a.items:
   if isinstance(b,Node):b.parent_slot=a
 def is_empty(a):return len(a.items)==0
 def is_blank_or_default(a):
  if not a.items:return True
  if a.default_val and a.to_expr_str()==a.default_val:return True
  return False
 def to_expr_str(c):
  b=[];a=None
  for d in c.items:
   if isinstance(d,Node):
    s=d.to_expr_str()
    if a and _c(a,s):b.append('*')
    b.append(s);a=None
   else:
    if a and _c(a,d):b.append('*')
    b.append(d);a=d
  return ''.join(b)
 def to_2d_spec(a,active_slot,caret_pos,show_caret):
  c=(a is active_slot);b=[];n=len(a.items);i=0
  while i<=n:
   if c and show_caret and i==caret_pos:b.append(('caret',))
   if i==n:break
   d=a.items[i]
   if isinstance(d,Node):b.append(d.to_2d_spec(active_slot,caret_pos,show_caret));i+=1
   elif isinstance(d,str)and _is_digit(d):
    j=i;e=[]
    while j<n and isinstance(a.items[j],str):
     if c and show_caret and j==caret_pos and j>i:break
     g=a.items[j]
     if _is_digit(g)or g=='.':e.append(g);j+=1
     else:break
    b.append(('num',''.join(e)));i=j
   elif isinstance(d,str)and d in _f:b.append(('op',d));i+=1
   elif isinstance(d,str)and d in('(',')','[',']','{','}'):b.append(('op',d));i+=1
   elif isinstance(d,str)and d in _WORD_TOKENS:b.append(('sym',d));i+=1
   elif isinstance(d,str)and _is_alpha(d):
    j=i;e=[]
    while j<n and isinstance(a.items[j],str)and _is_alpha(a.items[j]):
     if c and show_caret and j==caret_pos and j>i:break
     e.append(a.items[j]);j+=1
    f=''.join(e)
    if len(f)>=2 and(' '+f.lower()+' ')in _i:b.append(('sym',f));i=j
    else:b.append(('sym',d));i+=1
   else:b.append(('sym',str(d)));i+=1
  if len(b)==1:return b[0]
  return('row',b)
class Node:
 __slots__=('kind','slots','meta','parent_slot')
 def __init__(a,kind,slots,meta=None,parent_slot=None):
  a.kind=kind;a.slots=slots;a.meta=meta if meta is not None else{};a.parent_slot=parent_slot
  for b in range(len(slots)):slots[b].parent=a;slots[b].slot_idx=b
 def all_blank_or_default(a):
  for s in a.slots:
   if not s.is_blank_or_default():return False
  return True
 def _slot_box(c,idx,active_slot,caret_pos,show_caret):
  d=c.slots[idx];a=d.to_2d_spec(active_slot,caret_pos,show_caret);b=(d is active_slot)and show_caret
  if d.is_empty():return('box',d.label,a,b)
  return a
 def to_expr_str(self):
  k=self.kind;a=[s.to_expr_str()for s in self.slots]
  if k=='frac':n=a[0]if _a(a[0])else '('+a[0]+')';d=a[1]if _a(a[1])else '('+a[1]+')';return n+'/'+d
  if k=='pow':b=a[0]if _b(a[0])else '('+a[0]+')';e=a[1]if _a(a[1])else '('+a[1]+')';return b+'^'+e
  if k=='sub':j=a[1]if _a(a[1])else '('+a[1]+')';return a[0]+'_'+j
  if k=='sqrt':return 'sqrt('+a[0]+')'
  if k=='nthroot':c=a[0]or '2';f=a[1];r=f if _b(f)else '('+f+')';i=c if _a(c)else '('+c+')';return r+'^(1/'+i+')'
  if k=='abs':return 'abs('+a[0]+')'
  if k=='int':v=a[1]or 'x';return 'integrate('+a[0]+','+v+')'
  if k=='defint':v=a[3]or 'x';return 'integrate('+a[2]+','+v+','+a[0]+','+a[1]+')'
  if k=='deriv':
   v=a[0]or 'x';g=self.meta.get('order',1)
   if g and g>1:return 'diff('+a[1]+','+v+','+str(g)+')'
   return 'diff('+a[1]+','+v+')'
  if k=='limit':
   v=a[0]or 'x';h=a[1]
   if len(h)>=2 and h[-1]in('+','-')and h[:-1]not in('','+','-'):return 'limit('+a[2]+','+v+','+h[:-1]+',"'+h[-1]+'")'
   return 'limit('+a[2]+','+v+','+h+')'
  if k=='sum':v=a[0]or 'n';return 'sum('+a[3]+','+v+','+a[1]+','+a[2]+')'
  if k=='logb':return 'log('+a[1]+','+a[0]+')'
  if k=='mat2':return '[['+a[0]+','+a[1]+'],['+a[2]+','+a[3]+']]'
  if k=='call':l=self.meta.get('name','f');return l+'('+','.join(a)+')'
  return ''.join(a)
 def to_2d_spec(self,active_slot,caret_pos,show_caret):
  k=self.kind;b=lambda idx:self._slot_box(idx,active_slot,caret_pos,show_caret)
  if k=='frac':return('frac',b(0),b(1))
  if k=='pow':return('pow',b(0),b(1))
  if k=='sub':return('sub',b(0),b(1))
  if k=='sqrt':return('sqrt',b(0),None)
  if k=='nthroot':return('sqrt',b(1),b(0))
  if k=='abs':return('abs',b(0))
  if k=='int':return('int',b(0),b(1),None,None)
  if k=='defint':return('int',b(2),b(3),b(0),b(1))
  if k=='deriv':return('deriv',b(1),b(0),self.meta.get('order',1))
  if k=='limit':return('lim',b(2),b(0),b(1),None)
  if k=='sum':return('sum',b(3),b(0),b(1),b(2))
  if k=='logb':return('logb',b(0),b(1))
  if k=='mat2':return('mat',[[b(0),b(1)],[b(2),b(3)]])
  if k=='call':
   d=self.meta.get('name','f');a=[]
   for i in range(len(self.slots)):
    if i>0:a.append(('op',','))
    a.append(b(i))
   c=a[0]if len(a)==1 else('row',a);return('row',[('sym',d),('paren',c)])
  return('row',[b(i)for i in range(len(self.slots))])
def _make_template_node(kind):import feedp;r=feedp._make_template_node(kind);_d();return r
def _g(a,b):import feedp;feedp.parse_into_slot(a,b);_d()
def _pop_preceding_term(slot,pos):
 if pos<=0:return[],0
 i=pos-1
 while i>=0:
  f=slot.items[i]
  if isinstance(f,Node):i-=1;continue
  if f in(')',']','}'):
   g='(' if f==')' else('[' if f==']' else '{');b=1;j=i-1
   while j>=0 and b>0:
    if slot.items[j]==f:b+=1
    elif slot.items[j]==g:b-=1
    j-=1
   if b==0:i=j;continue
   break
  if f in _f or f in('(','[','{'):break
  i-=1
 d=i+1
 if d>=pos:return[],0
 a=slot.items[d:pos];e=pos-d;del slot.items[d:pos]
 if len(a)>=2 and a[0]=='(' and a[-1]==')':
  b=0;c=True
  for k in range(len(a)-1):
   if a[k]=='(':b+=1
   elif a[k]==')':
    b-=1
    if b==0:c=False;break
  if c:a=a[1:-1]
 return a,e
def _pop_preceding_atom(slot,pos):
 if pos<=0:return[],0
 a=slot.items[pos-1]
 if isinstance(a,Node):return[slot.items.pop(pos-1)],1
 if a in(')',']','}'):
  f='(' if a==')' else('[' if a==']' else '{');c=1;j=pos-2
  while j>=0 and c>0:
   if slot.items[j]==a:c+=1
   elif slot.items[j]==f:c-=1
   j-=1
  if c==0:d=j+1;e=slot.items[d:pos];b=pos-d;del slot.items[d:pos];return e,b
 if a in _WORD_TOKENS:return[slot.items.pop(pos-1)],1
 if isinstance(a,str)and(_is_digit(a)or a=='.'):
  j=pos-1
  while j>0 and isinstance(slot.items[j-1],str)and(_is_digit(slot.items[j-1])or slot.items[j-1]=='.'):j-=1
  e=slot.items[j:pos];b=pos-j;del slot.items[j:pos];return e,b
 if isinstance(a,str)and _is_alpha(a):return[slot.items.pop(pos-1)],1
 return[],0
class MathEditor:
 def __init__(a):a.root=Slot('');a.slot=a.root;a.pos=0;a._entry_idx=-1;a._second=False
 @property
 def second_active(a):return a._second
 def reset(a):a.root=Slot('');a.slot=a.root;a.pos=0;a._entry_idx=-1;a._second=False
 def is_empty(a):return a.root.is_empty()
 def set_from_str(a,s):
  a.reset()
  if s:_g(a.root,str(s))
  a.slot=a.root;a.pos=len(a.root.items)
 def to_expr_str(a):return a.root.to_expr_str()
 def get_text(a):return a.to_expr_str()
 def to_2d_spec(a,show_caret=True):return a.root.to_2d_spec(a.slot,a.pos,show_caret)
 def _insert_item(a,item):
  if isinstance(item,Node):item.parent_slot=a.slot
  a.slot.items.insert(a.pos,item);a.pos+=1
 def insert_text(a,s):
  a._entry_idx=-1;s=str(s)
  if not s:return
  if s in _WORD_TOKENS or s in _f or s in("'","''"):a._insert_item(s)
  elif s.endswith('()')and _get_func_tpl(s[:-2])is not None:a.insert_template(s[:-2],wrap_existing=False)
  else:
   for b in s:a._insert_item(b)
 def insert_template(a,kind,wrap_existing=True):
  a._entry_idx=-1
  if kind=='frac':
   d,g=_pop_preceding_term(a.slot,a.pos)if wrap_existing else([],0);a.pos-=g
   if a.pos<0:a.pos=0
   c=Node('frac',[Slot('num',d),Slot('den')],parent_slot=a.slot);a.slot.items.insert(a.pos,c)
   if d:a.slot=c.slots[1];a.pos=0
   else:a.slot=c.slots[0];a.pos=0
   return
  if kind=='pow':
   d,g=_pop_preceding_atom(a.slot,a.pos)if wrap_existing else([],0);a.pos-=g
   if a.pos<0:a.pos=0
   c=Node('pow',[Slot('base',d),Slot('exp')],parent_slot=a.slot);a.slot.items.insert(a.pos,c)
   if d:a.slot=c.slots[1];a.pos=0
   else:a.slot=c.slots[0];a.pos=0
   return
  c,f=_make_template_node(kind)
  if wrap_existing and a.slot is a.root and not a.root.is_empty():
   b={'sqrt':0,'nthroot':1,'abs':0,'int':0,'defint':2,'deriv':1,'limit':2,'sum':3,'logb':1,'call':0}.get(c.kind)
   if b is not None:
    e=a.root.items;a.root.items=[];c.slots[b].items=e
    for h in e:
     if isinstance(h,Node):h.parent_slot=c.slots[b]
    c.parent_slot=a.root;a.root.items.append(c)
    if c.kind=='defint':a.slot,a.pos=c.slots[0],0
    elif c.kind=='sum':a.slot,a.pos=c.slots[1],0
    elif c.kind=='limit':a.slot,a.pos=c.slots[1],0
    elif c.kind=='logb':a.slot,a.pos=c.slots[0],0
    elif c.kind=='nthroot':a.slot,a.pos=c.slots[0],0
    else:a.slot,a.pos=a.root,len(a.root.items)
    return
  c.parent_slot=a.slot;a.slot.items.insert(a.pos,c);a.slot=c.slots[f];a.pos=len(a.slot.items)
 def wrap_with_func(a,fn_name,fallback_ans=False):
  a._entry_idx=-1;e=str(fn_name).lower();b={'integrate':'int','int':'int','defint':'defint','diff':'deriv','deriv':'deriv','limit':'limit','lim':'limit','sum':'sum','sqrt':'sqrt','abs':'abs','logb':'logb'}
  if e in b:
   if a.is_empty():
    if fallback_ans:a._insert_item('Ans');a.insert_template(b[e],wrap_existing=True)
    else:a.insert_template(b[e],wrap_existing=False)
   else:a.insert_template(b[e],wrap_existing=True)
   return
  d,_=_make_template_node(e if _get_func_tpl(e)is not None else fn_name)
  if not a.is_empty():
   c=a.root.items;a.root.items=[];d.slots[0].items=c
   for f in c:
    if isinstance(f,Node):f.parent_slot=d.slots[0]
   d.parent_slot=a.root;a.root.items.append(d)
   if len(d.slots)>1 and d.slots[1].is_empty():a.slot,a.pos=d.slots[1],0
   else:a.slot,a.pos=a.root,len(a.root.items)
  elif fallback_ans:
   d.slots[0].items=['Ans'];d.parent_slot=a.root;a.root.items.append(d)
   if len(d.slots)>1 and d.slots[1].is_empty():a.slot,a.pos=d.slots[1],0
   else:a.slot,a.pos=a.root,len(a.root.items)
  else:d.parent_slot=a.slot;a.slot.items.insert(a.pos,d);a.slot,a.pos=d.slots[0],0
 def _move_right(a):
  if a.pos<len(a.slot.items):
   d=a.slot.items[a.pos]
   if isinstance(d,Node):a.slot=d.slots[0];a.pos=0
   else:a.pos+=1
   return True
  b=a.slot.parent
  if b is None:return False
  if a.slot.slot_idx+1<len(b.slots):a.slot=b.slots[a.slot.slot_idx+1];a.pos=0;return True
  e=b.parent_slot;c=e.items.index(b);a.slot=e;a.pos=c+1;return True
 def _move_left(a):
  if a.pos>0:
   d=a.slot.items[a.pos-1]
   if isinstance(d,Node):a.slot=d.slots[-1];a.pos=len(a.slot.items)
   else:a.pos-=1
   return True
  b=a.slot.parent
  if b is None:return False
  if a.slot.slot_idx>0:a.slot=b.slots[a.slot.slot_idx-1];a.pos=len(a.slot.items);return True
  e=b.parent_slot;c=e.items.index(b);a.slot=e;a.pos=c;return True
 def _move_vertical(c,direction):
  d=c.slot
  while d is not None and d.parent is not None:
   e=d.parent;b=d.slot_idx;k=e.kind;a=None
   if k=='frac':
    if direction=='down' and b==0:a=1
    elif direction=='up' and b==1:a=0
   elif k=='pow':
    if direction=='down' and b==1:a=0
    elif direction=='up' and b==0:a=1
   elif k=='sub':
    if direction=='up' and b==1:a=0
    elif direction=='down' and b==0:a=1
   elif k=='defint':
    if direction=='up' and b==0:a=1
    elif direction=='down' and b==1:a=0
   elif k=='sum':
    if direction=='up' and b in(0,1):a=2
    elif direction=='down' and b==2:a=1
   elif k=='limit':
    if direction=='down' and b==2:a=1
    elif direction=='up' and b in(0,1):a=2
   elif k=='logb':
    if direction=='up' and b==0:a=1
    elif direction=='down' and b==1:a=0
   elif k=='mat2':
    if direction=='down' and b in(0,1):a=b+2
    elif direction=='up' and b in(2,3):a=b-2
   if a is not None:c.slot=e.slots[a];c.pos=len(c.slot.items);return True
   d=e.parent_slot
  return False
 def _unwrap_node(b,nd,keep_slot_idx):
  d=nd.parent_slot;c=d.items.index(nd);a=list(nd.slots[keep_slot_idx].items)if keep_slot_idx is not None else[]
  for e in a:
   if isinstance(e,Node):e.parent_slot=d
  d.items[c:c+1]=a;b.slot=d;b.pos=c+len(a)
 def _backspace(a):
  if a.pos>0:
   c=a.slot.items[a.pos-1]
   if isinstance(c,Node):
    if c.all_blank_or_default():del a.slot.items[a.pos-1];a.pos-=1
    else:a.slot=c.slots[-1];a.pos=len(a.slot.items)
    return
   if(c=='(' and a.pos<len(a.slot.items)and a.slot.items[a.pos]==')'):del a.slot.items[a.pos-1:a.pos+1];a.pos-=1;return
   del a.slot.items[a.pos-1];a.pos-=1;return
  b=a.slot.parent
  if b is None:return
  d=a.slot.slot_idx;k=b.kind
  if b.all_blank_or_default():a._unwrap_node(b,None);return
  if k=='frac':
   if d==1:
    if b.slots[1].is_empty():a._unwrap_node(b,0)
    else:a.slot=b.slots[0];a.pos=len(a.slot.items)
   else:
    if b.slots[1].is_empty():a._unwrap_node(b,0);a.pos=max(0,a.pos-len(b.slots[0].items))
    else:e=b.parent_slot;a.pos=e.items.index(b);a.slot=e
   return
  if k=='pow':
   if d==1 and b.slots[1].is_empty():a._unwrap_node(b,0)
   else:a._move_left()
   return
  if k in('sqrt','abs','call')and d==0:a._unwrap_node(b,0);return
  if k in('int','deriv')and d==(0 if k=='int' else 1):a._unwrap_node(b,d);return
  a._move_left()
 def handle_key(a,key_token,last_ans_str=None,history_inputs=None):
  if not key_token:return None
  k=str(key_token)
  if k=='2nd':a._second=not a._second;return None
  if a._second:
   a._second=False;b={'neg':'ans','enter':'entry','sq':'sqrt','mode':'quit','^':'pi','sin':'arcsin','cos':'arccos','tan':'arctan','ln':'exp'}
   if k in b:k=b[k]
   elif k=='log':a._insert_item('1');a._insert_item('0');a.insert_template('pow',wrap_existing=True);return None
  if k=='entry':
   if history_inputs:
    f=len(history_inputs)
    if a._entry_idx<0:a._entry_idx=f-1
    else:a._entry_idx=(a._entry_idx-1)%f
    c=a._entry_idx;a.set_from_str(history_inputs[c]);a._entry_idx=c
   return None
  a._entry_idx=-1
  if k=='clear':
   if a.is_empty():return 'clear_ans'
   a.reset();return None
  if k=='enter':
   if a.is_empty():return 'enter_empty'
   return 'eval'
  if k=='del':a._backspace();return None
  if k=='left':a._move_left();return None
  if k=='right':
   if a.is_empty():return 'action_row'
   a._move_right();return None
  if k=='up':
   if a._move_vertical('up'):return None
   return 'open_history'
  if k=='down':
   if a._move_vertical('down'):return None
   return 'open_search'
  if a.is_empty()and last_ans_str and k in('+','-','*','/','^','sq'):a._insert_item('Ans')
  if k=='neg':a._insert_item('-');return None
  if k=='ans':a._insert_item('Ans');return None
  if k=='sto':a._insert_item('->');return None
  if k=='var_x':a._insert_item('x');return None
  if k=='/':a.insert_template('frac',wrap_existing=True);return None
  if k=='^':a.insert_template('pow',wrap_existing=True);return None
  if k=='sq':
   d,g=_pop_preceding_atom(a.slot,a.pos);a.pos-=g
   if a.pos<0:a.pos=0
   e=Node('pow',[Slot('base',d),Slot('exp',['2'])],parent_slot=a.slot);a.slot.items.insert(a.pos,e)
   if d:a.pos+=1
   else:a.slot=e.slots[0];a.pos=0
   return None
  if k=='sqrt':a.insert_template('sqrt',wrap_existing=False);return None
  if k in('sin','cos','tan','ln','log','arcsin','arccos','arctan','csc','sec','cot','exp'):a.insert_template(k,wrap_existing=False);return None
  if k=='lparen' or k=='(':a.slot.items.insert(a.pos,'(');a.slot.items.insert(a.pos+1,')');a.pos+=1;return None
  if k=='rparen' or k==')':
   if a.pos<len(a.slot.items)and a.slot.items[a.pos]==')':a.pos+=1
   else:
    if a.pos==len(a.slot.items)and a.slot.parent is not None:a._move_right()
    else:a._insert_item(')')
   return None
  if k=='comma' or k==',':
   e=a.slot.parent
   if e is not None and e.kind=='call' and a.slot.slot_idx+1<len(e.slots):a.slot=e.slots[a.slot.slot_idx+1];a.pos=0;return None
   a._insert_item(',');return None
  if k in _WORD_TOKENS:a._insert_item(k);return None
  if len(k)==1 and(_is_digit(k)or _is_alpha(k)or k in '.+-*=<>[]{}!_\' '):a._insert_item(k);return None
  return None
 def active_hint(a):
  b=a.slot
  while b is not None and b.parent is not None:
   d=b.parent
   if d.kind=='call':
    h=_get_hint(d.meta.get('name','').lower())
    if h is not None:return h
   else:
    h=_get_hint(d.kind)
    if h is not None:return h
   b=d.parent_slot
  if a.pos>0:
   c=[];j=a.pos-1
   while j>=0 and isinstance(a.slot.items[j],str)and _is_alpha(a.slot.items[j]):c.append(a.slot.items[j]);j-=1
   if c:
    h=_get_hint(''.join(reversed(c)).lower())
    if h is not None:return h
  return None

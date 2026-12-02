#calcplex.com
BI="can't solve exactly"
BH='factor'
Ao='num'
An='sqrt'
Am='acos'
Al=enumerate
Ab='u-'
Aa='name'
AZ='asin'
AY=list
AX=print
AL='exp'
AK='tan'
AJ='atan'
AC='abs'
A8='-'
A7='ln'
w='sin'
q='('
p=tuple
o=ValueError
k='cos'
j=range
c='fn'
a=max
R='v'
Q=False
N='+'
M=True
J=str
G=None
F='^'
D='*'
B='q'
A=len
try:import ti_draw as AD,ti_system as BJ;Ap=M
except ImportError:
	import sys
	if sys.implementation.name=='tipython':AX('This program needs ti_draw,');AX('which your calculator is');AX('missing. 2-minute fix:');AX('calcplex.com/ti-draw-fix');raise SystemExit
	Ap=Q
import math as Bq
A9='syntax error'
Aq='division by zero'
C=B,0,1
E=B,1,1
W=B,-1,1
x=B,2,1
l=B,1,2
AM=R,'pi'
Ar=R,'e'
BK=F,x,l
Ac=F,(B,3,1),l
BL=D,l,BK
BM=D,l,Ac
BN=D,(B,1,3),Ac
As={(0,1):C,(1,6):l,(1,4):BL,(1,3):BM,(1,2):E}
At={(0,1):C,(1,6):BN,(1,4):E,(1,3):Ac}
Au={B:A for(A,B)in As.items()}
BO={B:A for(A,B)in At.items()}
Av=AZ,Am,AJ,An,w,k,AK,AL,AC,A7,'pi'
BP=Av[:-1]
def y(a,b):
	if a<0:a=-a
	if b<0:b=-b
	while b:a,b=b,a%b
	return a
def f(p,d=1):
	if d==0:raise o(Aq)
	if d<0:p=-p;d=-d
	if p==0:return C
	A=p if p>0 else-p;D=d
	while D:A,D=D,A%D
	if A>1:p=p//A;d=d//A
	return B,p,d
def r(a,b):
	A=a[1]*b[2]+b[1]*a[2];E=a[2]*b[2]
	if A==0:return C
	D=A if A>0 else-A;F=E
	while F:D,F=F,D%F
	if D>1:A=A//D;E=E//D
	return B,A,E
def d(a,b):
	A=a[1]*b[1];E=a[2]*b[2]
	if A==0:return C
	D=A if A>0 else-A;F=E
	while F:D,F=F,D%F
	if D>1:A=A//D;E=E//D
	return B,A,E
def s(a):return B,-a[1],a[2]
def AA(a):return a[0]==B and a[2]==1
def m(e):
	A=e[0]
	if A==B or A==R:return()
	if A==F:return e[1],e[2]
	if A==c:return e[2],
	return e[1:]
def AN(out,n):
	A=[];B=0
	while B<n:A.append(out.pop());B+=1
	A.reverse();return A
def Aw(e):
	C=0
	for A in e[1:]if e[0]==D else(e,):
		if A==(R,'x'):C+=1
		elif A[0]==F and A[1]==(R,'x')and A[2][0]==B and A[2][2]==1:C+=A[2][1]
	return C
def BQ(e):return-Aw(e),J(e)
def Ax(e):
	C=e[1]if e[0]==F else e
	if e[0]==B:A=0
	elif C[0]==R:A=1
	elif C[0]==c:A=2
	else:A=3
	return A,-Aw(e),J(e)
def AE(c,base):
	A=base
	if c==E:return A
	if A[0]==D:return(D,c)+A[1:]
	return D,c,A
def Ay(a,d,n):
	if abs(n)*A(J(a)+J(d))>4000:return
	if n<0:a,d,n=d,a,-n
	return f(a**n,d**n)
def O(b,e):
	while M:
		if e==C:return E
		if e==E:return b
		if b==E:return E
		if b==C:
			if e[0]==B and e[1]<0:raise o(Aq)
			return C
		if b[0]==B and AA(e):
			G=Ay(b[1],b[2],e[1])
			if G:return G
		if b[0]==B and e[0]==B and e[2]>1 and b[1]>0:
			H,K=e[1],e[2];T,R=(b[2],b[1])if H<0 else(b[1],b[2]);H=abs(H)
			if(H+K)*A(J(T)+J(R))>4000:return F,b,e
			N=T*R**(K-1);U=1;I=2
			while I**K<=N:
				while N%I**K==0:N//=I**K;U*=I
				I+=1
			V,G=divmod(H,K);S=f(U**H*N**V,R**H)
			if N==1 or G==0:return S
			G=F,(B,N,1),(B,G,K);return G if S==E else(D,S,G)
		if b[0]==F and b[2][0]==B and e[0]==B:
			H=b[2];b=b[1]
			if H[2]==1 and H[1]%2==0 and e[2]!=1:b=c,AC,b
			e=d(H,e);continue
		if b[0]==c and b[1]==AC and e[0]==B and e[2]==1 and e[1]%2==0:b=b[2];continue
		if b[0]==D and AA(e):
			K=e[1];O=E;L=[]
			for I in b[1:]:
				P,Q=(I[1],d(I[2],e))if I[0]==F and I[2][0]==B else(I,e)
				if P[0]==B and AA(Q):
					G=Ay(P[1],P[2],Q[1])
					if G:O=d(O,G);continue
				if Q==C:continue
				L.append(P if Q==E else(F,P,Q))
			if O==C:return C
			L.sort(key=Ax)
			if not L:return O
			if O==E:return L[0]if A(L)==1 else(D,)+p(L)
			return(D,O)+p(L)
		return F,b,e
def L(args):
	S=[];N=[];P=A(args)-1
	while P>=0:N.append(args[P]);P-=1
	while N:
		G=N.pop()
		if G[0]==D:
			Q=A(G)-1
			while Q>=1:N.append(G[Q]);Q-=1
		else:S.append(G)
	H=E;M={};T=[]
	for G in S:
		if G[0]==B:
			H=d(H,G)
			if H==C:return C
			continue
		if G[0]==F and G[2][0]==B:I,K=G[1],G[2]
		else:I,K=G,E
		if I in M:M[I]=r(M[I],K)
		else:M[I]=K;T.append(I)
	if H==C:return C
	J=[]
	for I in T:
		K=M[I]
		if K==C:continue
		L=O(I,K)
		if L==E:continue
		if L[0]==B:H=d(H,L);continue
		if L[0]==D:
			for R in L[1:]:
				if R[0]==B:H=d(H,R)
				else:J.append(R)
			continue
		J.append(L)
	if H==C:return C
	J.sort(key=Ax)
	if not J:return H
	if H==E:
		if A(J)==1:return J[0]
		return(D,)+p(J)
	return(D,H)+p(J)
def P(args):
	S=[];M=[];O=A(args)-1
	while O>=0:M.append(args[O]);O-=1
	while M:
		H=M.pop()
		if H[0]==N:
			P=A(H)-1
			while P>=1:M.append(H[P]);P-=1
		else:S.append(H)
	L=C;J={};Q=[]
	for H in S:
		if H[0]==B:L=r(L,H);continue
		if H[0]==D and H[1][0]==B:R=H[2:];I=H[1];G=R[0]if A(R)==1 else(D,)+R
		else:I,G=E,H
		if G in J:J[G]=r(J[G],I)
		else:J[G]=I;Q.append(G)
	for G in Q:
		if G[0]==F and G[2]==x and G[1][0]==c and G[1][1]==w:
			T=F,(c,k,G[1][2]),x;I=J[G]
			if I!=C and J.get(T)==I:J[G]=C;J[T]=C;L=r(L,I)
	K=[]
	for G in Q:
		I=J[G]
		if I==C:continue
		K.append(AE(I,G))
	K.sort(key=BQ)
	if L!=C:K.append(L)
	if not K:return C
	if A(K)==1:return K[0]
	return(N,)+p(K)
def Ad(v):
	if v[0]==B:return B,-v[1],v[2]
	if v[0]==D and v[1][0]==B:A=v[1];return(D,(B,-A[1],A[2]))+v[2:]
	return D,W,v
def Az(p,d):
	p%=2*d;B=Q
	if p>=d:B=M;p-=d
	if 2*p>d:p=d-p
	C=y(p,d);A=As.get((p//C,d//C))
	if A is not G and B:A=Ad(A)
	return A
def t(name,a):
	I=name
	if I==An:return O(a,l)
	T=Q
	if I in(w,AK,AZ,AJ,k,AC):
		P,R=AH(a)
		if P:a=R;T=I not in(k,AC)
	H=G
	if a[0]==B:
		if I==A7 and a==E:H=C
		elif I==AL and a==C:H=E
		elif(I==w or I==AK)and a==C:H=C
		elif I==k and a==C:H=E
		elif I==AC:H=a
	if H is G and I in(w,k,AK):
		M=G
		if a==AM:M=1,1
		elif a[0]==D and A(a)==3 and a[1][0]==B and a[2]==AM:M=a[1][1],a[1][2]
		if M:
			J,K=M
			if I==w:H=Az(J,K)
			elif I==k:H=Az(J*2+K,K*2)
			else:
				J%=K;U=2*J>K
				if U:J=K-J
				V=y(J,K);H=At.get((J//V,K//V))
				if H is not G and U:H=Ad(H)
	if H is G and I in(AZ,AJ):
		L=(BO if I==AJ else Au).get(a)
		if L:H=C if L[0]==0 else AE(f(L[0],L[1]),AM)
	if H is G and I==Am:
		P,R=AH(a);L=Au.get(R)
		if L:
			N,S=L
			if P:N=-N
			if S==2*N:H=C
			else:H=AE(f(S-2*N,2*S),AM)
	if H is G and I==A7:
		if a==Ar:H=E
		elif a[0]==F and a[1]==Ar:H=a[2]
		elif a[0]==c and a[1]==AL:H=a[2]
	if H is G and I==AL and a[0]==c and a[1]==A7:H=a[2]
	if H is G:H=c,I,a
	return Ad(H)if T else H
def z(e):
	I=[(e,0)];C=[]
	while I:
		E,M=I.pop()
		if M==0:
			G=E[0]
			if G==B or G==R:C.append(E);continue
			K=m(E);I.append((E,1));J=A(K)-1
			while J>=0:I.append((K[J],0));J-=1
		else:
			G=E[0];H=AN(C,A(m(E)))
			if G==N:C.append(P(H))
			elif G==D:C.append(L(H))
			elif G==F:C.append(O(H[0],H[1]))
			else:C.append(t(E[1],H[0]))
	return C[0]
def Ae(e):
	if e[0]==N:return AY(e[1:])
	return[e]
def A0(e):
	Q=[(e,0)];C=[]
	while Q:
		G,X=Q.pop()
		if X==0:
			I=G[0]
			if I==B or I==R:C.append(G);continue
			V=m(G);Q.append((G,1));T=A(V)-1
			while T>=0:Q.append((V[T],0));T-=1
		else:
			I=G[0];J=AN(C,A(m(G)))
			if I==N:C.append(P(J))
			elif I==D:
				H=[E]
				for Y in J:
					Z=Ae(Y);K=[]
					for U in H:
						for M in Z:K.append(L([U,M]))
					H=K
				C.append(P(H))
			elif I==F:
				M,S=J[0],J[1]
				if AA(S)and 0<=S[1]<=24 and M[0]==N:
					H=[E];W=0
					while W<S[1]:
						a=Ae(M);K=[]
						for U in H:
							for b in a:K.append(L([U,b]))
						H=Ae(P(K));W+=1
					C.append(P(H))
				else:C.append(O(M,S))
			else:C.append(t(G[1],J[0]))
	return C[0]
def BR(e,var):
	X=[(e,0)];I=[]
	while X:
		J,i=X.pop()
		if i==0:
			T=J[0]
			if T==B:I.append((J,C));continue
			if T==R:I.append((J,E if J[1]==var else C));continue
			c=m(J);X.append((J,1));S=A(c)-1
			while S>=0:X.append((c[S],0));S-=1
		else:
			T=J[0];K=AN(I,A(m(J)))
			if T==N:
				U=[];d=[]
				for(Z,G)in K:U.append(Z);d.append(G)
				I.append((P(U),P(d)))
			elif T==D:
				U=[]
				for(Z,G)in K:U.append(Z)
				f=[]
				for S in j(A(K)):
					if K[S][1]==C:continue
					g=[K[S][1]]
					for h in j(A(K)):
						if h!=S:g.append(U[h])
					f.append(L(g))
				I.append((L(U),P(f)))
			elif T==F:
				V,a=K[0];Y,b=K[1];Q=O(V,Y)
				if b==C:n=O(V,P([Y,W]));I.append((Q,L([Y,n,a])))
				elif a==C:I.append((Q,L([Q,t(A7,V),b])))
				else:p=L([b,t(A7,V)]);q=L([Y,a,O(V,W)]);I.append((Q,L([Q,P([p,q])])))
			else:
				H=J[1];M,r=K[0];Q=t(H,M)
				if H==w:G=t(k,M)
				elif H==k:G=L([W,t(w,M)])
				elif H==AK:G=O(t(k,M),(B,-2,1))
				elif H==A7:G=O(M,W)
				elif H==AL:G=Q
				elif H==AZ:G=O(P([E,L([W,O(M,x)])]),(B,-1,2))
				elif H==Am:G=L([W,O(P([E,L([W,O(M,x)])]),(B,-1,2))])
				elif H==AJ:G=O(P([E,O(M,x)]),W)
				elif H==An:G=L([l,O(M,(B,-1,2))])
				else:raise o('cannot differentiate '+H)
				I.append((Q,L([G,r])))
	return I[0][1]
def A_(A,B):
	C={}
	for E in A:
		for F in B:D=E+F;G=d(A[E],B[F]);C[D]=r(C[D],G)if D in C else G
	return C
def B0(e,var):
	O=[(e,0)];I=[]
	while O:
		K,X=O.pop()
		if X==0:
			L=K[0]
			if L==B:I.append({0:K});continue
			if L==R:I.append({1:E}if K[1]==var else G);continue
			V=m(K);O.append((K,1));T=A(V)-1
			while T>=0:O.append((V[T],0));T-=1
		else:
			L=K[0];P=AN(I,A(m(K)))
			if G in P:I.append(G);continue
			if L==N:
				H={}
				for M in P:
					for J in M:H[J]=r(H[J],M[J])if J in H else M[J]
				I.append(H)
			elif L==D:
				H={0:E}
				for M in P:H=A_(H,M)
				I.append(H)
			elif L==F:
				Y=P[0];U=K[2]
				if not(AA(U)and 0<=U[1]<=24):I.append(G);continue
				H={0:E};W=0
				while W<U[1]:H=A_(H,Y);W+=1
				I.append(H)
			else:I.append(G)
	Q=I[0]
	if Q is G:return
	S={}
	for J in Q:
		if Q[J]!=C:S[J]=Q[J]
	if not S:S={0:C}
	return S
def B1(co):
	B=co;J=a(B.keys());E=1
	for H in B:E=E*B[H][2]//y(E,B[H][2])
	D=[]
	for F in j(J+1):I=B[F]if F in B else C;D.append(I[1]*(E//I[2]))
	G=0
	for K in D:G=y(G,K)
	if G>1:
		for F in j(A(D)):D[F]=D[F]//G
	return D,f(G,E)
def B2(n):
	if n<0:n=-n
	if n==0:return[1]
	B=[];A=1
	while A*A<=n and A<=4096:
		if n%A==0:
			B.append(A)
			if A!=n//A:B.append(n//A)
		A+=1
	B.sort();return B
def BS(ints):
	C=ints;B=0
	while B<A(C)-1 and C[B]==0:B+=1
	return B,C[B:]if B>0 else C
def B3(ints):
	B=ints;H=[];I=0
	while A(B)>2 and I<40:
		I+=1;E=Q
		for N in B2(B[0]):
			for F in B2(B[A(B)-1]):
				for O in(1,-1):
					G=O*N
					if y(G,F)!=1:continue
					J=[0]*(A(B)-1);D=AY(B);C=A(D)-1;K=M
					while C>=1:
						if D[C]%F!=0:K=Q;break
						L=D[C]//F;J[C-1]=L;D[C-1]+=L*G;C-=1
					if K and D[0]==0:H.append((F,G));B=J;E=M;break
				if E:break
			if E:break
		if not E:break
	return H,B
def B4(t):
	G,C=E,{}
	for A in t[1:]if t[0]==D else(t,):
		if A[0]==B:G=A
		elif A[0]==F and A[2][0]==B:C[A[1]]=A[2]
		else:C[A]=E
	return G,C
def Af(e,var):
	O=var;D=A0(z(e));Q=[]
	if D[0]==N:
		C,K=B4(D[1])
		if C[1]<0:C=s(C)
		for T in D[2:]:
			U,b=B4(T);C=f(y(C[1],U[1]),C[2]*U[2]//y(C[2],U[2]));c={}
			for H in b:
				if H in K:V,W=K[H],b[H];c[H]=V if V[1]*W[2]<=W[1]*V[2]else W
			K=c
		if K or C!=E:
			d=[(B,C[2],C[1])]
			if C!=E:Q.append(C)
			for H in sorted(K,key=J):X=K[H];Q.append(H if X==E else(F,H,X));d.append((F,H,s(X)))
			g=[]
			for T in D[1:]:g.append(L([T]+d))
			D=P(g)
	Y=B0(D,O)
	if Y is G or a(Y.keys())<1:return L(Q+[D])if Q else D
	l,h=B1(Y);m,S=B3(l);I=Q
	if h!=E:I.append(h)
	for(i,n)in m:o=(R,O)if i==1 else AE((B,i,1),(R,O));I.append(P([o,(B,-n,1)]))
	Z=[]
	for M in j(A(S)):
		if S[M]:p=(R,O)if M==1 else(F,(R,O),(B,M,1));Z.append((B,S[M],1)if M==0 else AE((B,S[M],1),p))
	if Z:
		k=P(Z)
		if k!=E:I.append(k)
	if not I:return D
	if A(I)==1:return I[0]
	return L(I)
def BT(t):
	C={};E=[]
	for A in t[1:]if t[0]==D else(t,):
		if A[0]==F and A[2][0]==B and A[2][1]<0:C[J(A[1])]=[A[1],s(A[2])]
		else:E.append(A)
	return E,C
def B5(e):
	M=e
	for V in j(3):
		if e[0]==D and A(J(e))<2000 and any(A[0]==N for A in e[1:]):e=A0(e)
		if e[0]==N and A(e)<=9:
			B={};P=[]
			for T in e[1:]:
				O,K=BT(T);P.append((O,K))
				for(H,G)in K.items():
					if H not in B or B[H][1][1]*G[1][2]<G[1][1]*B[H][1][2]:B[H]=G
			if B:
				L=[]
				for(O,K)in P:
					I=AY(O)
					for(H,G)in B.items():
						Q=K.get(H);R=r(G[1],s(Q[1]))if Q else G[1]
						if R!=C:I.append((F,G[0],R))
					L.append(I[0]if A(I)==1 else(D,)+p(I)if I else E)
				U=A0(z(L[0]if A(L)==1 else(N,)+p(L)));S=z((D,U)+p((F,A[0],s(A[1]))for A in B.values()))
				if A(J(S))<A(J(e)):e=S
		if A(J(e))<A(J(M)):M=e
		else:break
	return M
def AO(e):
	D={};E=[e]
	while E:
		C=E.pop()
		if C[0]==R:
			if C[1]!='pi'and C[1]!='e':D[C[1]]=1
		elif C[0]!=B:
			for F in m(C):E.append(F)
	if'x'in D or A(D)!=1:return'x'
	for F in D:return F
def B6(a,b,c):
	D=r(d(b,b),d((B,-4,1),d(a,c)))
	if D[1]<0:return[]
	E=O(D,l);F=O(d(x,a),W);A=L([P([s(b),E]),F]);C=L([P([s(b),L([W,E])]),F])
	if A==C:return[A]
	return[C,A]if a[1]>0 else[A,C]
def BU(e,var):
	R=A0(z(e));D=B0(R,var)
	if D is G:return G,M
	I=a(D.keys())
	if I==0:return'all'if D[0]==C else[],M
	if I==1:L=D[1];N=D.get(0,C);return[f(-N[1]*L[2],N[2]*L[1])],M
	if I==2:
		E=[]
		for H in B6(D[2],D.get(1,C),D.get(0,C)):E.append(A0(H))
		return E,M
	J,W=B1(D);S,J=BS(J);E=[]
	if S>0:E.append(C)
	T,F=B3(J)
	for(U,V)in T:E.append(f(V,U))
	O=M
	if A(F)==2:E.append(f(-F[0],F[1]))
	elif A(F)==3:
		for H in B6((B,F[2],1),(B,F[1],1),(B,F[0],1)):E.append(A0(H))
	elif A(F)>3:O=Q
	P={};K=[]
	for H in E:
		if H not in P:P[H]=1;K.append(H)
	K.sort(key=lambda v:v[1]/v[2]if v[0]==B else 9e9);return K,O
def BV(a):
	if a[2]==1:return J(a[1])
	return'%d/%d'%(a[1],a[2])
def BW(src):
	C=src;F=[];B=0;J=A(C)
	while B<J:
		D=C[B]
		if D==' ':B+=1;continue
		if D in'0123456789.':
			E=B;K=Q
			while E<J and(C[E]in'0123456789'or C[E]=='.'and not K):
				if C[E]=='.':K=M
				E+=1
			F.append((Ao,C[B:E]));B=E;continue
		if'a'<=D<='z'or'A'<=D<='Z':
			H=G
			for I in Av:
				if C[B:B+A(I)].lower()==I:H=I;break
			if H:F.append((Aa,H));B+=A(H)
			else:F.append((Aa,D.lower()));B+=1
			continue
		if D in'+-*/^()':F.append(('op',D));B+=1;continue
		raise o(A9)
	return F
def BX(txt):
	B=txt
	if'.'in B:D=B.index('.');C=B[D+1:];E=B[:D];F=A(C);G=int(E+C if E+C else'0');return f(G,10**F)
	return f(int(B))
AP={N:1,A8:1,D:2,'/':2,Ab:3,F:4}
BY=F,Ab
def AF(out,op):
	C=op;A=out
	if C==Ab:B=A.pop();A.append((D,W,B));return
	if C[0]=='f':B=A.pop();A.append((c,C[1:],B));return
	E=A.pop();B=A.pop()
	if C==N:A.append((N,B,E))
	elif C==A8:A.append((N,B,(D,W,E)))
	elif C==D:A.append((D,B,E))
	elif C=='/':A.append((D,B,(F,E,W)))
	else:A.append((F,B,E))
def BZ(src):
	I=BW(src)
	if not I:raise o(A9)
	C=[];B=[];F=M;E=0
	while E<A(I):
		J,G=I[E]
		if not F and(J!='op'or G==q):
			while B and B[-1]!=q and AP.get(B[-1],5)>=AP[D]:AF(C,B.pop())
			B.append(D)
		if J==Ao or J==Aa:
			O=J==Aa and G in BP and E+1<A(I)and I[E+1]==('op',q)
			if O:B.append('f'+G);F=M
			else:
				if J==Ao:C.append(BX(G))
				else:C.append((R,G))
				F=Q
			E+=1;continue
		H=G
		if H==q:B.append(q);F=M;E+=1;continue
		if H==')':
			while B and B[-1]!=q:AF(C,B.pop())
			if not B:raise o(A9)
			B.pop()
			if B and B[-1][0]=='f'and A(B[-1])>1:AF(C,B.pop())
			F=Q;E+=1;continue
		if H==A8 and F:B.append(Ab);E+=1;continue
		if F:raise o(A9)
		K=AP[H]
		while B and B[-1]!=q:
			P=B[-1];L=AP.get(P,5)
			if L>K or L==K and H not in BY:AF(C,B.pop())
			else:break
		B.append(H);F=M;E+=1
	while B:
		N=B.pop()
		if N==q:raise o(A9)
		AF(C,N)
	if A(C)!=1:raise o(A9)
	return C[0]
AB=10
Ba=12
def H(s):return AB*A(s),Ba,0,[('t',0,0,s)]
def AG(ops,dx,dy):
	B=[]
	for A in ops:
		C=A[0]
		if C=='t':B.append(('t',A[1]+dx,A[2]+dy,A[3]))
		elif C=='r':B.append(('r',A[1]+dx,A[2]+dy,A[3],A[4]))
		else:B.append(('l',A[1]+dx,A[2]+dy,A[3]+dx,A[4]+dy))
	return B
def g(boxes):
	B=0;C=0;D=0;E=[]
	for A in boxes:
		for F in AG(A[3],B,0):E.append(F)
		B+=A[0];C=a(C,A[1]);D=a(D,A[2])
	return B,C,D,E
def A1(nb,db):
	B=db;A=nb;C=a(A[0],B[0])+8;E=-5;D=[];G=E-3-A[2]
	for F in AG(A[3],(C-A[0])//2,G):D.append(F)
	H=E+3+B[1]
	for F in AG(B[3],(C-B[0])//2,H):D.append(F)
	D.append(('r',0,E-1,C,2));return C,A[1]-G,H+B[2],D
def Bb(bb,eb):
	A=bb;B=4-A[1];C=AY(A[3])
	for D in AG(eb[3],A[0],B):C.append(D)
	E=a(A[1],eb[1]-B);F=a(A[2],B+eb[2]);return A[0]+eb[0],E,F,C
def Bc(rb):
	A=rb;B=9;C=-(A[1]+5);D=[]
	for E in AG(A[3],B,0):D.append(E)
	D.extend((('l',0,-4,3,0),('l',3,0,B-3,C),('l',B-3,C,B+A[0]+3,C)));return B+A[0]+4,-C,A[2],D
def AQ(b):return g([H(q),b,H(')')])
def AH(e):
	if e[0]==B and e[1]<0:return M,(B,-e[1],e[2])
	if e[0]==D and e[1][0]==B and e[1][1]<0:
		F=B,-e[1][1],e[1][2];C=e[2:]
		if F==E:return M,C[0]if A(C)==1 else(D,)+C
		return M,(D,F)+C
	return Q,e
def Ag(e):
	W='1';X=[(e,0)];O=[]
	while X:
		C,t=X.pop();P=C[0]
		if t==0:
			if P==B:
				if C[2]==1:O.append((H(J(C[1])),4 if C[1]>=0 else 0,Q))
				else:
					k=C[1]if C[1]>0 else-C[1];m=A1(H(J(k)),H(J(C[2])))
					if C[1]<0:m=g([H(A8),m])
					O.append((m,4,Q))
				continue
			if P==R:O.append((H(C[1]),4,Q));continue
			X.append((C,1))
			if P==N:
				G=A(C)-1
				while G>=1:X.append((AH(C[G])[1],0));G-=1
				continue
			Y=(C[1],C[2])if P==F else(C[2],)if P==c else C[1:];G=A(Y)-1
			while G>=0:X.append((Y[G],0));G-=1
			continue
		k=2 if P==F else 1 if P==c else A(C)-1;K=[];G=0
		while G<k:K.append(O.pop());G+=1
		K.reverse()
		if P==c:
			n=K[0][0]
			if K[0][2]:n=A1(H(W),n)
			O.append((g([H(C[1]),AQ(n)]),4,Q))
		elif P==F:
			d=C[2];T=d[0]==B and d[1]<0;f=s(d)if T else d;V=K[0][0]
			if K[0][2]:V=A1(H(W),V)
			if f==l:O.append((Bc(V),4,T));continue
			if f==E:O.append((V,K[0][1],T));continue
			u=V if K[0][1]>=3 and not K[0][2]else AQ(V)
			if f[0]==B:h=H(BV(f))
			else:
				h=K[1][0]
				if K[1][2]:h=A1(H(W),h)
			O.append((Bb(u,h),3,T))
		elif P==D:
			U=[];Z=[];a=Q;Y=C[1:]
			for G in j(A(Y)):
				I,S,o=K[G];L=Y[G]
				if o:Z.append((I,S));continue
				if L[0]==B:
					if L[2]==1 and L[1]==-1:a=M;continue
					if L[2]!=1:
						if L[1]==-1:a=M
						elif L[1]!=1:U.insert(0,(H(J(L[1])),4))
						Z.append((H(J(L[2])),4));continue
					if L[1]<0:a=M;U.insert(0,(H(J(-L[1])),4))
					else:U.insert(0,(H(J(L[1])),4))
					continue
				if S==3 and L[1][0]==B and U:I=g([H(D),I])
				U.append((I,S))
			p=[]
			for(I,S)in U:
				if S<2 and(A(U)>1 or not Z):I=AQ(I)
				p.append(I)
			q=[]
			for(I,S)in Z:
				if S<2 and A(Z)>1:I=AQ(I)
				q.append(I)
			b=g(p)if p else H(W)
			if q:b=A1(b,g(q))
			if a:b=g([H(A8),b])
			O.append((b,0 if a else 2,Q))
		else:
			i=[]
			for G in j(1,A(C)):
				T=AH(C[G])[0]
				if G==1:
					if T:i.append(H(A8))
				else:i.append(H(' - 'if T else' + '))
				r=K[G-1][0]
				if K[G-1][2]:r=A1(H(W),r)
				i.append(r)
			O.append((g(i),1,Q))
	I,S,o=O[0]
	if o:return A1(H(W),I)
	return I
def Bd(ops):
	E=[];F=[]
	for B in ops:(E if B[0]=='t'else F).append(B)
	E.sort(key=lambda o:(o[2],o[1]));C=[]
	for B in E:
		if C:
			D=C[A(C)-1]
			if D[2]==B[2]and D[1]+AB*A(D[3])==B[1]:C[A(C)-1]='t',D[1],D[2],D[3]+B[3];continue
		C.append(B)
	for B in F:C.append(B)
	return C
if Ap:
	K,B7=AD.get_screen_dim();Z=AD.draw_text;h=AD.fill_rect
	def T(c):AD.set_color(c[0],c[1],c[2])
	Ah=14,17,23;B8=46,51,58;AR=235,238,242;B9=135,142,152;AS=77,154,235;Be=255,120,110;Ai=255,200,60;BA=dict(zip((102,103,32,51,85,75,65,55,63,64,104,61,52,53,54,81),'0 . x ^ + - * / ( ) - ^2 sin( cos( tan( ln('.split()))
	for A2 in j(9):BA[92-10*(A2//3)+A2%3]=J(A2+1)
	Bf=dict(zip((65,55,61,81,52,53,54),'e pi sqrt( exp( asin( acos( atan('.split()));BB={}
	for(A2,Bg)in Al(b')*+34567=>?@AGHIJKQRSTU[\\]'):BB[Bg]=chr(97+A2)
	Bh=dict(zip((11,12,13,14,15),'simp expand factor ddx solve'.split()));Bi='SIMP EXPD FACT d/dx SOLV'.split();Bj='SOLV: solve expr = 0\nALPHA+key = letters a-z\nCLEAR = clear/quit'.split('\n');X='';U=0;I=0;V=G;A3=0;b=0;n=['VARS = help'];AI=B9;A4='READY'
	def Bk():
		T(Ah);h(-1,-1,K+2,B7+2);T(B8);h(-1,-1,K+2,21);h(-1,190,K+2,20);h(-1,56,K+2,2);T(AR);Z(6,22,'CALC');T(AS);Z(46,22,'PLEX');T(AR);Z(96,22,'CAS');T(AS)
		for(A,B)in Al(Bi):Z(63*A+12,211,B)
	def Y():
		T(B8);h(140,3,K-140+1,15)
		if I:T(Ai);Z(146,22,'2nd'if I==1 else'A')
		B=V and AT(0)[1]>K-8;T(Ai if B else AR);C='2ND+ARROWS'if B else A4;Z(K-10*A(C)-6,22,C)
	def u():T(Ah);h(-1,30,K+2,24);T(AR);A=a(U-29,0);Z(6,48,'>'+X[A:A+30]);B=U-A+1;T(AS);h(6+10*B,44,9,3)
	def Bl(res):
		D=res;J=Ag(D)
		if J[0]<=K-10 or D[0]!=N:return[J]
		F=[];B=[];G=0
		for L in j(1,A(D)):
			M,O=AH(D[L]);I=Ag(O);E=A8 if M else N if L>1 else'';C=H(' '+E+' 'if E else'')
			if B and G+C[0]+I[0]>K-10:
				F.append(g(B));B=[];G=0
				if E:C=H(E+' ')
			if C[0]:B.append(C)
			B.append(I);G+=C[0]+I[0]
		if B:F.append(g(B))
		return F
	def Bm(ex):global V,n,AI,A4;V=G;A='! '+J(ex);n=[A[:31],A[31:62]];AI=Be;A4='ERROR'
	def AT(i):
		C=0;B=0
		for A in V[i:]:
			C+=A[1]+A[2]+10
			if A[0]>B:B=A[0]
		return C,B
	def v():
		T(Ah);h(-1,58,K+2,132);T(AI)
		if V:
			S,U=AT(0);d=U>K-8
			if S<=130:C=58+(132-S)//2;J=0
			else:C=62;J=A3
			H=J
			while H<A(V):
				D=V[H]
				if H>J and C+D[1]+D[2]>186:break
				L=C+D[1];I=4-b if d else(K-D[0])//2
				for B in Bd(D[3]):
					if B[0]=='t':
						W=L+B[2]+6;G=I+B[1];E=B[3]
						if G<0:X=(9-G)//AB;E=E[X:];G+=AB*X
						if G+AB*A(E)>K:E=E[:(K-G)//AB]
						if E and 76<=W<=195:Z(G,W,E)
					elif B[0]=='r':
						Q=L+B[2];Y=a(I+B[1],0);c=min(I+B[1]+B[3],K)-Y
						if c>=2 and Q>=58 and Q+B[4]<=189:h(Y,Q,c,B[4])
					else:
						M=I+B[1];N=I+B[3];O=L+B[2];P=L+B[4]
						if min(O,P)>=58 and a(O,P)<=189:
							if O==P:M=a(M,0);N=min(N,K-1)
							if 0<=M<N<K:AD.draw_line(M,O,N,P)
				C+=D[1]+D[2]+10;H+=1
			T(Ai)
			if J>0:Z(K-16,76,F)
			if H<A(V):Z(K-16,195,R)
			if b:Z(2,130,'<')
			if U-b>K-8:Z(K-12,130,'>')
			return
		C=76
		for e in n[:7]:Z(6,C,e[:31]);C+=19
	Bk();Y();u();v();Aj='0';BC=M
	while BC:
		S=BJ.get_key(0)
		if S==0 or S==Aj:Aj=S;continue
		Aj=S
		if S==21:I=0 if I==1 else 1;Y();continue
		if S==31:I=0 if I==2 else 2;Y();continue
		if S==45:
			if not X:BC=Q;continue
			X='';U=I=A3=b=0;V=G;n=[];A4='READY';Y();u();v();continue
		if S==44:V=G;n=Bj;AI=B9;A4='HELP';I=0;Y();v();continue
		if S==23:
			if U>0:X=X[:U-1]+X[U:];U-=1;u()
			continue
		if S==24:
			if I==1 and b:b=a(b-90,0);I=0;Y();v()
			elif I:
				if I==1:U=0
				I=0;Y();u()
			elif U>0:U-=1;u()
			continue
		if S==26:
			if I==1 and V:
				BD=AT(0)[1]-K+8
				if b<BD:b=min(b+90,BD);I=0;Y();v();continue
			if I:
				if I==1:U=A(X)
				I=0;Y();u()
			elif U<A(X):U+=1;u()
			continue
		if I and S in(34,25):I=0;Y()
		if S==34:
			if V and AT(A3)[0]>130:A3+=1;v()
			continue
		if S==25:
			if A3>0:A3-=1;v()
			continue
		Bn=(BA,Bf,BB)[I];Ak=Bn.get(S)
		if Ak is not G:
			if I:I=0;Y()
			if A(X)<120:X=X[:U]+Ak+X[U:];U+=A(Ak);u()
			continue
		if I:I=0;Y()
		A5=Bh.get(S,'simp'if S==105 else G)
		if not(A5 and X.strip()):continue
		A4='...';Y()
		try:
			A6=z(BZ(X));e=V=G;A3=b=0;n=[]
			if A5=='simp':e=B5(A6)
			elif A5=='expand':e=A0(A6)
			elif A5==BH:e=Af(A6,AO(A6))
			elif A5=='ddx':e=B5(z(BR(A6,'x')))
			else:
				BE=AO(A6);AU,BF=BU(A6,BE)
				if AU=='all':n=['always true']
				elif AU is G:n=[BI]
				elif not AU:n=['no real solution']if BF else[BI]
				else:
					AV=[H(BE+' = ')]
					for(A2,Bo)in Al(AU):
						if A2:AV.append(H(',  '))
						AV.append(Ag(Bo))
					if not BF:AV.append(H(', ...'))
					V=[g(AV)]
			if e is not G and A5!=BH and e[0]==D:
				AW=[]
				for i in e[1:]:
					if i[0]==N:AW.append(Af(i,AO(i)))
					elif i[0]==F and i[1][0]==N and AA(i[2]):AW.append((F,Af(i[1],AO(i[1])),i[2]))
					else:AW.append(i)
				BG=z((D,)+p(AW))
				if A(J(BG))<A(J(e)):e=BG
			if e is not G:V=Bl(e)
			AI=AS;A4=A5.upper()
		except Exception as Bp:Bm(Bp)
		Y();v()
	T((0,0,0));h(-1,-1,K+2,B7+2)
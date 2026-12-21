"""Depth band of every area: 1 = 0-5 ft, 2 = 5-10, 3 = 10-15 ... from the printed numbers and the lines between areas."""
from seg import *; import pickle
from levels import _ends
from skimage.morphology import skeletonize
K_=7
def build(l,p,frame=None,land=(),wat=(),extra=(),cuts=(),t2=.60,t5=.70,t15=.66,wall=None):
    N=north(l,p); dark=(N['g']<150).astype(np.uint8); ln=nolabels(dark); H,W_=dark.shape
    pre=cv2.dilate(N['lake'].astype(np.uint8),np.ones((61,61),np.uint8))>0
    labs=[(v,x,y,a) for s,v,x,y,a in pickle.load(open(f'{O}{l}{p}_lab.pkl','rb')) if s>=(t15 if v==15 else t2 if v>=10 else t5) and 0<=int(y)<H and 0<=int(x)<W_ and pre[int(y),int(x)]]
    drop=[e for e in extra if e[0]==0]; labs=[q for q in labs if all(math.hypot(q[1]-e[1],q[2]-e[2])>16 for e in extra)]+[(e[0],e[1],e[2],0) for e in extra if e[0]>0]
    # line ends near each number
    E=_ends(ln); nc,cc,cst,_=cv2.connectedComponentsWithStats(ln,connectivity=8); E=[e for e in E if math.hypot(cst[cc[e[0],e[1]],2],cst[cc[e[0],e[1]],3])>14]; P=np.array([(e[1],e[0]) for e in E],float)
    sk=skeletonize(ln>0).astype(np.uint8); nb=cv2.filter2D(sk,-1,np.ones((3,3),np.float32),borderType=cv2.BORDER_CONSTANT)-sk
    jn=cv2.dilate(((sk==1)&(nb>=3)).astype(np.uint8),np.ones((5,5),np.uint8)); seg=(sk&(1-jn)).astype(np.uint8); ns,sc=cv2.connectedComponents(seg,connectivity=8)
    thin=cv2.distanceTransform(ln,cv2.DIST_L2,3); val=np.zeros((H,W_),np.uint8); br=np.zeros((H,W_),np.uint8); info=[]
    for v,x,y,a in labs:
        hw=13 if v>=10 else 7; c,s=math.cos(math.radians(a)),-math.sin(math.radians(a)); dx=P[:,0]-x; dy=P[:,1]-y; u=dx*c+dy*s; w=-dx*s+dy*c
        ex=np.hypot(np.maximum(abs(u)-hw,0),np.maximum(abs(w)-9,0)); o=np.argsort(ex)[:4]; o=[i for i in o if ex[i]<20]; pts=[]
        for i in o[:2]: pts.append((int(P[i,0]),int(P[i,1])))
        if len(pts)<2: # the line runs into the number itself: take the ink that touches it
            m=np.zeros((H,W_),np.uint8); cv2.ellipse(m,(int(x),int(y)),(hw+9,15),a*-1,0,360,1,-1); yy,xx=np.nonzero(m&seg)
            for q in sorted(zip(xx,yy),key=lambda q:-abs((q[0]-x)*c+(q[1]-y)*s)):
                if all(math.hypot(q[0]-r[0],q[1]-r[1])>14 for r in pts): pts.append((int(q[0]),int(q[1])))
                if len(pts)==2: break
        for q in pts:
            cv2.line(br,(int(x),int(y)),q,v,2); yy,xx=np.mgrid[max(0,q[1]-4):q[1]+5,max(0,q[0]-4):q[0]+5]; r=sc[max(0,q[1]-4):q[1]+5,max(0,q[0]-4):q[0]+5]; r=r[r>0]
            if len(r): val[sc==np.bincount(r).argmax()]=v
        info.append((v,x,y,len(pts)))
    for q in cuts: cv2.line(br,(int(q[0]),int(q[1])),(int(q[2]),int(q[3])),q[4] if len(q)>4 else 250,2)
    real=(dark|(br>0)).astype(np.uint8); L2=(ln|(br>0)).astype(np.uint8)
    d2=pair_ends(L2,R=74,ang=62,minlen=45); d2=pair_ends(d2,R=74,ang=80,minlen=60); d2=(d2|real).astype(np.uint8); d2=link_gaps(d2,R=8)
    if wall is not None: d2=(d2|wall).astype(np.uint8)
    n,lab,st,_=cv2.connectedComponentsWithStats((d2==0).astype(np.uint8),connectivity=4); N.update(dark=dark,d2=d2,lab=lab,n=n,st=st,labs=info,br=br)
    water(N,land,wat,edge=frame or ())
    V=cv2.dilate(val,np.ones((5,5),np.uint8)); V[br>0]=br[br>0]; V[V==250]=0
    # contacts between areas
    lk=((d2>0)&(real==0)); w=N['wat']; lw=np.where(w,lab,0); tk=cv2.distanceTransform(dark,cv2.DIST_L2,3)
    EDG={}
    for g in (4,7,10):
        for dy_,dx_ in((0,g),(g,0)):
            A=lw[:H-dy_ or None,:W_-dx_ or None]; B_=lw[dy_:,dx_:]; m=(A>0)&(B_>0)&(A!=B_); yy,xx=np.nonzero(m); my=yy+dy_//2; mx=xx+dx_//2
            # the strip between must be one line, not two
            a=A[m]; b=B_[m]; k=lk[my,mx]; vv=V[my,mx]; ok=np.ones(len(a),bool)
            for t in range(1,g):
                q=lab[yy+(t if dy_ else 0),xx+(t if dx_ else 0)]; ok&=(q==0)|(q==a)|(q==b)
            for i in np.nonzero(ok)[0]:
                e=EDG.setdefault((min(a[i],b[i]),max(a[i],b[i])),[0,0,{}]); 
                if k[i]: e[0]+=1
                else:
                    e[1]+=1
                    if vv[i]: e[2][int(vv[i])]=e[2].get(int(vv[i]),0)+1
    nl=np.zeros(n); land_=(~w)&(~N['void'])
    near=cv2.dilate((land_&(lab>0)).astype(np.uint8),np.ones((13,13),np.uint8))>0; nl=np.bincount(lw.ravel(),(near&w).ravel(),n)
    ar=np.bincount(lw.ravel(),minlength=n).astype(float); N.update(E=EDG,shore=nl,ar=ar); return N
def bp(N,fix={},it=250):
    ids=[i for i in range(1,N['n']) if N['ar'][i]>=6]; ix={r:k for k,r in enumerate(ids)}; m=len(ids); U=np.zeros((m,K_)); b=np.arange(1,K_+1)
    for r,k in ix.items():
        s=min(1,N['shore'][r]/max(30,2*math.sqrt(N['ar'][r]))); U[k]+=s*np.array([0,.4,.9,1.4,1.9,2.3,2.7])*(1.2 if N['ar'][r]<6000 else .5); U[k]+=np.array([0,0,0,.05,.4,1.2,2.5])*.5
        if r in fix: U[k]=np.where(b==fix[r],0,500)
    I=[];J=[];C=[]
    d=abs(b[:,None]-b[None,:]); real=np.array([1.,0,.8,1.6,2.5,3.5,4.5])[d]; real[0,0]=.1; art=np.array([0,1.,1.6,2.2,3,4,5])[d]
    for (a,c),(nk,nr,v) in N['E'].items():
        if a not in ix or c not in ix or nk+nr<3: continue
        t=nk+nr; W0=min(6,t/12)*(.12+.88*min(1,math.sqrt(min(N['ar'][a],N['ar'][c])/2500))); M=W0*(real*(nr/t)+art*(nk/t))
        for vv,cn in v.items():
            j=vv//5; bad=~(((b[:,None]==j)&(b[None,:]==j+1))|((b[:,None]==j+1)&(b[None,:]==j))); M=M+bad*min(40,cn/1.5)
        I.append(ix[a]);J.append(ix[c]);C.append(M)
    I=np.array(I);J=np.array(J);C=np.array(C); S=np.r_[I,J];T=np.r_[J,I]; CC=np.concatenate([C,C.transpose(0,2,1)]); ne=len(I); rev=np.r_[np.arange(ne,2*ne),np.arange(ne)]; msg=np.zeros((2*ne,K_))
    for _ in range(it):
        B_=U.copy(); np.add.at(B_,T,msg); h=B_[S]-msg[rev]; new=(h[:,:,None]+CC).min(1); new-=new.min(1,keepdims=True); msg=.5*msg+.5*new
    B_=U.copy(); np.add.at(B_,T,msg); X=B_.argmin(1); conf=np.sort(B_,1); conf=conf[:,1]-conf[:,0]
    # greedy clean-up on the true cost
    adj=[[] for _ in range(m)]
    for s,t,c in zip(S,T,CC): adj[t].append((s,c))
    for _ in range(30):
        ch=0
        for k in np.random.default_rng(_).permutation(m):
            c=U[k].copy()
            for s,M in adj[k]: c+=M[X[s]]
            z=c.argmin()
            if z!=X[k] and c[z]<c[X[k]]-1e-6: X[k]=z; ch+=1
        if not ch: break
    band=np.zeros(N['n'],int); cf=np.zeros(N['n']); 
    for r,k in ix.items(): band[r]=X[k]+1; cf[r]=conf[k]
    # number check: does each printed number sit between the right two bands?
    viol=[(a,c,v,band[a],band[c]) for (a,c),(nk,nr,v) in N['E'].items() for vv,cn in v.items() if cn>8 and {band[a],band[c]}!={vv//5,vv//5+1}]
    N['band']=band; N['cf']=cf; N['viol']=viol; return N
def show(N,fn,box=None,z=1.0,ids=True,minid=400):
    b=N['band']; view(N,b,fn,box,z,ids,minid); v=cv2.imread(fn); x0,y0=(box or (0,0))[:2]
    for val,x,y,k in N['labs']:
        q=(int((x-x0)*z)-16,int((y-y0)*z)-14); cv2.rectangle(v,(q[0]-1,q[1]-9),(q[0]+16,q[1]+2),(255,255,255),-1); cv2.putText(v,str(val),q,0,.38,(0,130,0) if k==2 else (0,0,255),1,cv2.LINE_AA)
    cv2.imwrite(fn,v)
def boxof(N,pad=15):
    ys,xs=np.where(N['wat']); return (max(0,xs.min()-pad),max(0,ys.min()-pad),xs.max()+pad,ys.max()+pad)
def stat(N):
    ac=(N['px']*math.cos(math.radians(45.6)))**2/4046.86; a=N['ar']; b=N['band']; t=a[b>0].sum(); return 'water %.0f ac, bands %s, number conflicts %d/%d'%(N['wat'].sum()*ac,[round(100*a[b==k].sum()/t) for k in range(1,K_+1)],len(N['viol']),sum(len(e[2])>0 for e in N['E'].values()))
def run(a,png=True,zmax=1.2,wide=1900):
    from spec import SPEC
    sp=SPEC.get(a,{}); l,p=a[:-1],int(a[-1]); bx=sp.get('box'); z0=sp.get('z',1)
    T=(lambda q:(bx[0]+q[0]/z0,bx[1]+q[1]/z0)) if bx else (lambda q:q)
    ct=[T(c[:2])+T(c[2:4])+tuple(c[4:]) for c in sp.get('cuts',[])]; ex=[(e[0],)+T(e[1:]) for e in sp.get('labels',[])]
    fr=[[T(q) for q in P] for P in sp.get('void',[])]
    from skimage.segmentation import watershed
    wall=None
    for ps in range(5):
        N=build(l,p,frame=fr,land=[T(q) for q in sp.get('land',[])],wat=[T(q) for q in sp.get('wat',[])],extra=ex,cuts=ct,t15=sp.get('t15',.66),wall=wall)
        seeds={}; lab=N['lab']
        for b,pts in sp.get('fix',{}).items():
            for q in pts:
                x,y=T(q); x=int(x); y=int(y); r=int(lab[y,x])
                if r==0:
                    w=lab[y-8:y+9,x-8:x+9]; ww=w[w>0]; r=int(np.bincount(ww).argmax()) if len(ww) else 0
                    if r: yy,xx=np.where(w==r); k=np.hypot(yy-8,xx-8).argmin(); x+=int(xx[k])-8; y+=int(yy[k])-8
                if r==0 or not N['wat'][y,x]:
                    if ps==0: print('  ',a,'anchor off water',b,(round(q[0]),round(q[1])))
                    continue
                seeds.setdefault(r,[]).append((b,x,y))
        bad={r:L for r,L in seeds.items() if len({b for b,_,_ in L})>1}
        if not bad: break
        if wall is None: wall=np.zeros(lab.shape,np.uint8)
        for r,L in bad.items():
            ys,xs=np.where(lab==r); y0,y1,x0,x1=max(ys.min()-1,0),ys.max()+2,max(xs.min()-1,0),xs.max()+2; m=lab[y0:y1,x0:x1]==r
            d=cv2.distanceTransform(np.pad(m,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]; mk=np.zeros(m.shape,np.int32)
            for b,x,y in L: mk[y-y0,x-x0]=b
            W=watershed(-d,mk,mask=m); wl=np.zeros(m.shape,np.uint8)
            h=(W[:,1:]!=W[:,:-1])&(W[:,1:]>0)&(W[:,:-1]>0); wl[:,1:]|=h; h=(W[1:]!=W[:-1])&(W[1:]>0)&(W[:-1]>0); wl[1:]|=h
            wall[y0:y1,x0:x1]|=cv2.dilate(wl,np.ones((2,2),np.uint8)); yy,xx=np.where(wl>0)
            if len(yy): print('  ',a,'pass',ps,'split area',r,'wall px',len(yy),'near img (%d,%d)'%((xx.mean()+x0-bx[0])*z0,(yy.mean()+y0-bx[1])*z0) if bx else '')
    fix={r:L[0][0] for r,L in seeds.items()}
    bp(N,fix); print(a,stat(N))
    if png:
        b=bx or boxof(N); z=sp.get('z') or min(zmax,wide/max(b[2]-b[0],b[3]-b[1])); print("   box=(%d,%d,%d,%d), z=%.4f"%(*b,z)); show(N,f'/tmp/b_{a}.png',b,z)
    return N
if __name__=='__main__':
    for a in sys.argv[1:]: run(a)

import sys; sys.path.insert(0,'/home/claude/rt'); from rt import *
from skimage.segmentation import watershed
import scipy.ndimage as nd
def nolabels(dark): # printed letters and numbers, so line ends can be joined across them
    n,c,st,_=cv2.connectedComponentsWithStats(dark,connectivity=8); dg=np.maximum(st[:,2],st[:,3]); sm=(dg<34); sm[0]=False; return (dark&~sm[c]).astype(np.uint8)
def segment(l,p,cuts=(),pair=74):
    N=north(l,p); g=N['g']; dark=(g<150).astype(np.uint8)
    ln=nolabels(dark); d2=pair_ends(ln,R=pair,ang=62,minlen=45); d2=pair_ends(d2,R=pair,ang=80,minlen=60); d2=(d2|dark).astype(np.uint8); d2=link_gaps(d2,R=9)
    for a in cuts: cv2.line(d2,tuple(map(int,a[:2])),tuple(map(int,a[2:])),1,2)
    n,lab,st,_=cv2.connectedComponentsWithStats((d2==0).astype(np.uint8),connectivity=4)
    N.update(dark=dark,d2=d2,n=n,lab=lab,st=st); return N
def water(N,land=(),wat=(),E=30,edge=()):
    """land / water from the thick shoreline, seeded by the GPS outline well away from its edge"""
    lab,n,st=N['lab'],N['n'],N['st']; k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*E+1,)*2)
    lk=N['lake']; core=cv2.erode(lk.astype(np.uint8),k)>0; far=cv2.dilate((lk|N['other']).astype(np.uint8),k)==0
    a=st[:,4].astype(float); fl=np.bincount(lab.ravel(),lk.ravel(),n)/a; fc=np.bincount(lab.ravel(),core.ravel(),n); ff=np.bincount(lab.ravel(),far.ravel(),n)/a
    mk=np.zeros(n,np.int32); mk[(fc>0)&(fl>.6)]=2; mk[(ff>.25)&(fl<.3)]=1; mk[0]=0
    for pts,v in((land,1),(wat,2)):
        for x,y in pts:
            r=lab[int(y),int(x)]
            if r==0: print('  marker on ink',v,x,y)
            else: mk[r]=v
    elev=(cv2.distanceTransform(N['dark'],cv2.DIST_L2,5)*10).astype(np.int32); m=mk[lab]; m[~N['ins']]=3
    for q in edge: # outside the drawn map area
        poly=np.zeros_like(N['dark']); cv2.fillPoly(poly,[np.array(q,np.int32)],1); m[poly>0]=3
    ws=watershed(elev,m); N['wat']=(ws==2); N['void']=(ws==3); N['mk']=mk; return N
PAL=np.array([[255,255,255],[190,225,255],[255,225,160],[245,170,80],[205,95,30],[130,35,20],[150,0,150],[60,60,60]],np.uint8)
def view(N,band=None,fn='/tmp/v.png',box=None,z=1.0,ids=True,minid=350):
    lab,st,n=N['lab'],N['st'],N['n']
    if band is None:
        rng=np.random.default_rng(3); col=rng.integers(120,250,(n,3)).astype(np.uint8); v=col[lab]; v[~N['wat']]=255
    else: v=PAL[band[lab]]; v[~N['wat']]=255; v[N['wat']&(band[lab]==0)&(lab>0)]=(120,255,120)
    v[N['d2']>0]=(170,170,170); v[N['dark']>0]=0; v[N['void']]=(200,200,200)
    x0,y0,x1,y1=box or (0,0,v.shape[1],v.shape[0]); v=v[y0:y1,x0:x1]; v=cv2.resize(v,None,fx=z,fy=z,interpolation=cv2.INTER_AREA if z<1 else cv2.INTER_CUBIC)
    if ids:
        ob=nd.find_objects(lab)
        for i in range(1,n):
            if st[i,4]<minid or ob[i-1] is None: continue
            sl=ob[i-1]
            if sl[1].stop<x0 or sl[1].start>x1 or sl[0].stop<y0 or sl[0].start>y1: continue
            m=np.zeros_like(N['dark'][sl]); m=(lab[sl]==i)&N['wat'][sl]
            if m.sum()<minid*.6: continue
            yy,xx=np.mgrid[sl]; m&=(xx>=x0+4)&(xx<x1-14)&(yy>=y0+8)&(yy<y1-4)
            if not m.any(): continue
            d=cv2.distanceTransform(cv2.copyMakeBorder(m.astype(np.uint8),1,1,1,1,cv2.BORDER_CONSTANT),cv2.DIST_L2,3); y,x=np.unravel_index(d.argmax(),d.shape); q=(int((x-1+sl[1].start-x0)*z)-10,int((y-1+sl[0].start-y0)*z)+5)
            cv2.putText(v,str(i),q,0,.45,(255,255,255),3); cv2.putText(v,str(i),q,0,.45,(0,0,220),1,cv2.LINE_AA)
    cv2.imwrite(fn,v); return v.shape
if __name__=='__main__':
    for l in sys.argv[1:]:
        for p in range(NP[l]):
            N=water(segment(l,p)); ys,xs=np.where(N['wat']); b=(max(0,xs.min()-20),max(0,ys.min()-20),xs.max()+20,ys.max()+20); print(l,p,N['g'].shape,'box',b,'water ac %.0f'%(N['wat'].sum()*(N['px']*.7)**2/4046.86)); sz=max(b[2]-b[0],b[3]-b[1]); view(N,fn=f'/tmp/s_{l}{p}.png',box=b,z=min(1.3,1900/sz))

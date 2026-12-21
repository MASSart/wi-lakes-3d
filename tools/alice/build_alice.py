import numpy as np,cv2,json,sys,math,collections
sys.path.insert(0,'/home/claude/work/pipe'); import lines as LN, build as B
z=np.load('ranked.npz'); V=z['V']; y0,y1,x0,x1=z['box']; water=z['water']
labels=json.load(open('labels.json'))
IM=np.load('iconmask.npy')[y0:y1,x0:x1]
labels=[(v,x,y) for v,x,y in labels if not IM[min(int(y),IM.shape[0]-1),min(int(x),IM.shape[1]-1)]]
n,comp=cv2.connectedComponents((V>0).astype(np.uint8),connectivity=8)
cntv=np.zeros(n); 
for k in range(1,n):
    pass
# per-component counted value
idx=comp.ravel(); vv=V.ravel(); sel=idx>0
cval=np.zeros(n); np.maximum.at(cval,idx[sel],vv[sel])
lab_for=collections.defaultdict(list); spots=[]
dist,near=cv2.distanceTransformWithLabels((comp==0).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
ys,xs=np.where(comp>0); lutc=np.zeros(near.max()+1,np.int32); lutc[near[ys,xs]]=comp[ys,xs]
for v,x,y in labels:
    xi,yi=int(x),int(y)
    if not(0<=yi<V.shape[0] and 0<=xi<V.shape[1]) or not water[yi,xi]: continue
    if dist[yi,xi]<=22: lab_for[lutc[near[yi,xi]]].append(v)
fixed=np.zeros(n); keep=np.zeros(n,bool)
for c,vs in lab_for.items(): fixed[c]=np.median(vs); keep[c]=True
for c in range(1,n):
    if not keep[c] and 0<cval[c]<=5: fixed[c]=cval[c]; keep[c]=True
print('labeled comps',len(lab_for),'kept',int(keep.sum()),'spots',len(spots))
F=np.where(keep[comp],fixed[comp],np.nan).astype(np.float32)
spots.append((int(860-x0),int(1728-y0),32))
for x,y,v in spots: cv2.circle(F,(x,y),3,float(v),-1)
np.savez_compressed('F.npz',F=F)
# world grid
f=json.load(open('gfit.json')); r=complex(*f['r']); t=complex(*f['t'])
hy=json.load(open('/home/claude/work/hydro/1555900.json')); bx0,by0,bx1,by1=hy['bbox']; pad=40; bx0-=pad;by0-=pad;bx1+=pad;by1+=pad
px=3.0; Wd=int(math.ceil((bx1-bx0)/px)); Hd=int(math.ceil((by1-by0)/px))
lake=B.raster_poly(hy['lake'],bx0,by1,px,Wd,Hd)>0
jj,ii=np.meshgrid(np.arange(Wd),np.arange(Hd)); X=bx0+(jj+.5)*px; Y=by1-(ii+.5)*px
zz=(X+1j*Y-t)/r; u=(zz.real-x0).astype(np.float32); vq=(-zz.imag-y0).astype(np.float32)
Fz=np.nan_to_num(F,nan=0).astype(np.float32); Fv=np.isfinite(F).astype(np.float32)
S=cv2.boxFilter(Fz,-1,(2,2),normalize=False); N=cv2.boxFilter(Fv,-1,(2,2),normalize=False)
s=cv2.remap(S,u,vq,cv2.INTER_NEAREST,borderValue=0); nn=cv2.remap(N,u,vq,cv2.INTER_NEAREST,borderValue=0)
CN=(cv2.imread('cnt.png',0)>0).astype(np.uint8)[y0:y1,x0:x1]
inv=1-CN; nh,lh,sh,_=cv2.connectedComponentsWithStats(inv,connectivity=4)
for k in range(1,nh):
    xx,yy,ww,hh,aa=sh[k]
    if aa<60000 and xx>0 and yy>0 and xx+ww<CN.shape[1] and yy+hh<CN.shape[0]: CN[lh==k]=1
cov=cv2.remap(CN,u,vq,cv2.INTER_NEAREST,borderValue=0)>0
cov=cv2.dilate(cov.astype(np.uint8),np.ones((5,5),np.uint8))>0
fx=lake&(nn>0.5); D0=np.where(fx,s/np.maximum(nn,1e-6),0.0)
D=LN.laplace(D0,lake,fx)
D=np.where(lake,np.clip(D,0.3,32),np.nan)
unk=lake&~cov
cfg=json.load(open('/home/claude/work/cfg/alice.json')) if False else dict(id='alice',name='Lake Alice',county='Lincoln',wbic=1555900,dnrAcres=1438.0,maxD=32.0,year=None,hydroType='DRAINAGE',flowage=True,
   dams3857=[])
import landmarks as LM
cfg['dams3857']=[[d['x'],d['y']] for d in LM.dams(hy['lake'])]
meta,D2,img,c=B.finish_grid(cfg,D,lake,unk,hy,bx0,by1,px,'/home/claude/work/out')
print('model acres',round(meta['modelAcres']),'max',round(meta['modelMaxFt'],1),'unsurveyed',meta['unsurveyedAcres'])
json.dump(cfg,open('/home/claude/work/cfg/alice.json','w'),indent=1)
import run2; run2.render('alice',cfg,D2,img,c)

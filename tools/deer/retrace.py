"""Deer Lake retrace (Dec 21 2026). The first tracing gave several depth lines the wrong value in the south half, which turned the
trough there into a ridge. This numbers every printed line by hand, lines the sheet up with the GPS shoreline, bends it gently to fit,
and fills in between the lines. Usage: deer_retrace.py <DNR sheet png (3365x2502)> <deer.png in> <deer.png out>"""
import sys,cv2,numpy as np
from scipy import ndimage as nd, sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
from skimage.morphology import skeletonize
from skimage.measure import find_contours
src,inp,outp=sys.argv[1:4]
a=cv2.imread(src,0); assert a.shape==(2502,3365); ink=(a<128).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(ink,connectivity=8)
g=cv2.imread(inp,0); w=g<255; H,W=g.shape; SC=4.032 # steps per foot in deer.png (deer.json grid.scale)
LV={10:[501,605,1182,1178],15:[522,619,1157],20:[535,630,1108],25:[543,642,1070,670],30:[570,656,1098,697],35:[624,664,1037],40:[732,754],45:[762],50:[805],55:[813,836],60:[863,894]}
line={k:np.isin(l,v) for k,v in LV.items()}
# 45 and 50 ft touch at the printed "50": cut there
m=l==759; m[1270:1312,2236:2254]=0; q,k=cv2.connectedComponentsWithStats(m.astype(np.uint8),connectivity=8)[1:3]
big=[i for i in np.argsort(-k[:,4]) if i and k[i,4]>300]; print('45/50 pieces',[(i,k[i].tolist()) for i in big]); big=sorted(big[:2],key=lambda i:k[i,0]); line[45]|=q==big[0]; line[50]|=q==big[1]
# 5 and 3 ft lines run into the shoreline and lettering: find the water between lines instead, after closing the gaps at printed numbers
wall=ink.copy(); wall[line[10]]=1
for x0,y0,x1,y1 in [(1019,546,996,567),(1044,562,1026,589),(1006,525,985,551),(1568,1544,1611,1557),(2467,1453,2455,1486),(1642,1603,1667,1608),(2502,1464,2496,1502),(1604,1615,1625,1627),(2522,1410,2530,1431),(2542,1341,2543,1374)]:
    cv2.line(wall,(x0,y0),(x1,y1),1,2)
free=nd.label(wall==0)[0]
def ring(inner): # free areas touching the outside of this mask
    near=nd.binary_dilation(inner,iterations=5); ids=np.bincount(free[near&(wall==0)],minlength=free.max()+1); ids[0]=0; return ids
def fill(m): return nd.binary_closing(np.pad(m,20),iterations=14)[20:-20,20:-20]
A=free==free[1633,1983]; print('5-10 ft area px',A.sum(),'box',[ (s.start,s.stop) for s in nd.find_objects(A.astype(int))[0]]) # between 5 and 10 ft
A=fill(A); big10=nd.binary_fill_holes(A); ids=ring(big10); print('next out',[(i,int((free==i).sum())) for i in np.argsort(-ids)[:6]])
B=np.zeros_like(A)
for i in np.argsort(-ids)[:6]:
    s=(free==i).sum()
    if ids[i]>200 and s<60000: B|=free==i
big5=nd.binary_fill_holes(fill(B|big10)); print('3 ft area',big5.sum(),'5 ft area',big10.sum())
edge=lambda m:m&~nd.binary_erosion(m)
line[5]=edge(big10); line[3]=edge(big5)
pt=lambda m:np.argwhere(m)[:,::-1].astype(float); h=lambda p:np.c_[p,np.ones(len(p))]
P={k:pt(skeletonize(v) if k>5 else v) for k,v in line.items()}
# line up: affine fit of the sheet's shoreline to the GPS shoreline
T=np.array([[.172647326,.220492367],[-.209498409,.170236413],[148.682105,-222.001764]]); G=np.vstack(find_contours(w.astype(float),.5))[:,::-1]; S=pt(skeletonize(l==11))
for it in range(40):
    D,i=cKDTree(h(S)@T).query(G); ok=D<max(4,9*.95**it); T=np.linalg.lstsq(h(S[i[ok]]),G[ok],rcond=None)[0]
D,i=cKDTree(h(S)@T).query(G); ok=D<9; print('shore median gap (cells)',np.median(D),'within 9:',ok.mean())
# bend: smooth nudge toward the GPS shore, fading out in mid-lake
src_=(h(S)@T)[i[ok]]; dv=G[ok]-src_; tr=cKDTree(src_)
def bend(p):
    o=np.empty_like(p)
    for s in range(0,len(p),2000):
        q=p[s:s+2000]; d2=((q[:,None]-src_[None,::3])**2).sum(-1); k=np.exp(-d2/(2*14**2)); o[s:s+2000]=q+(k@dv[::3])/(k.sum(1)[:,None]+6)
    return o
Z=2; HH,WW=H*Z,W*Z; val=np.zeros((HH,WW)); cnt=np.zeros((HH,WW)); wz=np.kron(w,np.ones((Z,Z)))>0
for k,p in P.items():
    q=((bend(h(p)@T)+.5)*Z).astype(int); u=np.unique(q[(q>=0).all(1)&(q[:,0]<WW)&(q[:,1]<HH)],axis=0); val[u[:,1],u[:,0]]+=k; cnt[u[:,1],u[:,0]]+=1
q=((bend(h(np.array([[2202.,1322.]]))@T)+.5)*Z).astype(int)[0]; print('62 ft spot at',q/Z); val[q[1],q[0]]=62; cnt[q[1],q[0]]=1
fix=(cnt>0)|~wz; v0=np.where(cnt>0,val/np.maximum(cnt,1),0.)
idx=-np.ones((HH,WW),int); U=~fix; idx[U]=np.arange(U.sum()); ys,xs=np.where(U); r=np.arange(len(ys)); b=np.zeros(len(ys)); I=[r];J=[r];X=[np.full(len(ys),4.)]
for dy,dx in((0,1),(0,-1),(1,0),(-1,0)):
    y=np.clip(ys+dy,0,HH-1);x=np.clip(xs+dx,0,WW-1);u=idx[y,x]; f=u<0; b[f]+=v0[y[f],x[f]]; I.append(r[~f]);J.append(u[~f]);X.append(-np.ones((~f).sum()))
z=v0.copy(); z[U]=spsolve(sp.csr_matrix((np.concatenate(X),(np.concatenate(I),np.concatenate(J)))),b)
d=z.reshape(H,Z,W,Z).mean((1,3)); e=np.where(w,1.,0.); s=nd.gaussian_filter(d*e,.8)/np.maximum(nd.gaussian_filter(e,.8),1e-3); s=np.where(d>60.5,d,s); s=np.where(s<3,3*np.sqrt(np.maximum(s,0)/3),s); s=np.maximum(s,.4) # wet everywhere inside the shoreline
o=np.where(w,np.clip(np.round(s*SC),1,254),255).astype(np.uint8); cv2.imwrite(outp,o); D=o/SC
px=(150.9*4046.86/w.sum())**.5
print('mean before %.1f after %.1f (DNR 3593 ac-ft / 155.8 ac = 23.1)'%((g[w]/SC).mean(),D[w].mean()),'max',D[w].max(),'over 20 ft: before %.0f%% after %.0f%% (DNR 53%%)'%((g[w]/SC>20).mean()*100,(D[w]>20).mean()*100),'under 3: %.0f%% (DNR 3%%)'%((D[w]<3).mean()*100))

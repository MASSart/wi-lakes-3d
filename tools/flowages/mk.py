import sys,json,math,cv2,numpy as np
sys.path[:0]=['/home/claude/wi-lakes-3d/tools']
from levels import raster_poly
from rt import NP,WB
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter,map_coordinates
R='/home/claude/wi-lakes-3d/'; W='/home/claude/work'; SS=3
def grid(l):
    m=json.load(open(f'{R}{l}.json')); G=m['grid']; return m,G['px'],G['x0'],G['y0'],G['w'],G['h']
def merge(l,warp=True):
    m,px,x0,y1,Wd,H=grid(l); wb=WB[l]; hy=json.load(open(f'{W}/hydro/{wb}.json'))
    lakeS=raster_poly(hy['lake'],x0,y1,px/SS,Wd*SS,H*SS)>0
    old=cv2.imread(f'{R}{l}.png',0)<255; big=cv2.resize(old.astype(np.uint8),(Wd*SS,H*SS),interpolation=0)>0
    print(l,'grid lake %d, polygon agrees %.3f'%(old.sum(),(lakeS==big).mean())); lakeS|=big&False
    gm=lakeS&(cv2.erode(lakeS.astype(np.uint8),np.ones((3,3),np.uint8))==0); yy,xx=np.where(gm); GX=x0+(xx+.5)*px/SS; GY=y1-(yy+.5)*px/SS
    sd=cv2.GaussianBlur(lakeS.astype(np.float32),(0,0),4); gy_,gx_=np.gradient(sd); gn=np.c_[gx_[yy,xx],gy_[yy,xx]]; gn/=np.linalg.norm(gn,axis=1,keepdims=True)+1e-9
    L=np.zeros(lakeS.shape,np.uint8); BE=np.zeros(lakeS.shape,np.float32); SL=np.full(lakeS.shape,1e4,np.float32)
    jS,iS=np.meshgrid(np.arange(Wd*SS),np.arange(H*SS)); XS=x0+(jS+.5)*px/SS; YS=y1-(iS+.5)*px/SS
    for p in range(NP[l]):
        z=np.load(f'out_{l}{p}.npz'); B=z['R']; wat=z['wat']; void=z['void']; B=B.copy(); B[cv2.dilate(void.astype(np.uint8),np.ones((9,9),np.uint8))>0]=0; sx,sy,sp=float(z['x0']),float(z['y1']),float(z['px']); H2,W2=B.shape
        to=lambda X,Y:((X-sx)/sp-.5,(sy-Y)/sp-.5)
        # shoreline of the sheet: water edge that sits on heavy ink, or real land behind
        ink=cv2.erode(z['dark'],np.ones((2,2),np.uint8)); ink=cv2.dilate(ink,np.ones((7,7),np.uint8))>0
        edge=(cv2.dilate(wat.astype(np.uint8),np.ones((3,3),np.uint8))>0)&~wat&ink&~(cv2.dilate(void.astype(np.uint8),np.ones((9,9),np.uint8))>0)
        ey,ex=np.where(edge); s2=cv2.GaussianBlur(wat.astype(np.float32),(0,0),4); hy_,hx_=np.gradient(s2); en=np.c_[hx_[ey,ex],hy_[ey,ex]]; en/=np.linalg.norm(en,axis=1,keepdims=True)+1e-9
        T=cKDTree(np.c_[ex,ey]); u,v=to(GX,GY); near=cv2.dilate(wat.astype(np.uint8),np.ones((121,121),np.uint8))>0
        ok=(u>5)&(v>5)&(u<W2-5)&(v<H2-5); ok[ok]&=near[v[ok].astype(int),u[ok].astype(int)]&~void[v[ok].astype(int),u[ok].astype(int)]
        A=np.c_[u,v][ok]; An=gn[ok]; st_=8; cx=np.arange(0,W2+st_,st_);cy=np.arange(0,H2+st_,st_); F=np.zeros((len(cy),len(cx),2))
        samp=lambda F,q:np.c_[map_coordinates(F[...,0],[q[:,1]/st_,q[:,0]/st_],order=1,mode='nearest'),map_coordinates(F[...,1],[q[:,1]/st_,q[:,0]/st_],order=1,mode='nearest')]
        ft=sp*math.cos(math.radians(45.5))*3.281; k=1/ft   # px per foot
        sched=[(900,260),(900,220),(550,200),(550,160),(350,140),(350,120),(200,90),(200,80),(120,60),(120,50),(75,40),(75,35)] if warp else []
        for sg,mx in sched:
            sg*=k;mx*=k; cur=A+samp(F,A); d,idx=T.query(cur,k=12); nb=np.c_[ex,ey]
            cos=(en[idx]*An[:,None,:]).sum(2); cost=d+np.where(cos>.5,0,1e4); j=cost.argmin(1); best=cost[np.arange(len(A)),j]; good=best<mx
            r=nb[idx[np.arange(len(A)),j]]-cur; num=np.zeros(F.shape);den=np.zeros(F.shape[:2]); q=A[good]; iy=np.clip((q[:,1]/st_).round().astype(int),0,len(cy)-1);ix=np.clip((q[:,0]/st_).round().astype(int),0,len(cx)-1)
            np.add.at(num,(iy,ix),r[good]);np.add.at(den,(iy,ix),1); s=sg/st_; dn=gaussian_filter(den,s,truncate=4); f2=np.stack([gaussian_filter(num[...,c],s,truncate=4) for c in(0,1)],-1)/(dn+1e-7)[...,None]
            F+=f2*np.clip(dn/(dn.max()*1e-3+1e-9),0,1)[...,None]
        d0=T.query(A)[0]*ft; d=T.query(A+samp(F,A))[0]*ft; print('  sheet',p,'shore gap ft median/90%%: before %.0f/%.0f after %.0f/%.0f'%(np.median(d0),np.percentile(d0,90),np.median(d),np.percentile(d,90)))
        u,v=to(XS,YS); q=np.c_[u.ravel(),v.ravel()]; q=q+samp(F,q); u=q[:,0].reshape(XS.shape).astype(np.float32); v=q[:,1].reshape(XS.shape).astype(np.float32)
        b=cv2.remap(B,u,v,cv2.INTER_NEAREST,borderValue=0); de=cv2.remap(cv2.distanceTransform((B>0).astype(np.uint8),cv2.DIST_L2,5),u,v,cv2.INTER_LINEAR,borderValue=0)
        t=(b>0)&(de>BE); L[t]=b[t]; BE[t]=de[t]
        ds=np.ones(B.shape,np.uint8); ds[edge]=0; dd=cv2.remap(np.minimum(cv2.distanceTransform(ds,cv2.DIST_L2,5),5000),u,v,cv2.INTER_LINEAR,borderValue=5000)*sp/(px/SS)
        SL=np.minimum(SL,dd)
    k=L>0; print('  lake cells not on a sheet %.1f%%'%(100*(lakeS&~k).sum()/lakeS.sum()))
    _,ix=cv2.distanceTransformWithLabels((~k).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); lut=np.zeros(ix.max()+1,np.uint8); lut[ix[k]]=L[k]; L2=np.where(k,L,lut[ix])
    np.savez_compressed(f'w_{l}.npz',L=L2,k=k,lake=lakeS,SL=SL)
    AC=(px/SS*math.cos(math.radians(45.5)))**2/4046.86
    print('  band acres',[round((L2[lakeS]==t).sum()*AC) for t in range(1,8)],'lake',round(lakeS.sum()*AC))
    PAL=np.array([(255,255,255),(190,225,255),(255,225,160),(245,170,80),(205,95,30),(130,30,20),(150,0,150),(60,60,60)],np.uint8); im=PAL[np.where(lakeS,L2,0)]; f=min(1,1800/max(im.shape[:2])); cv2.imwrite(f'/tmp/w_{l}.png',cv2.resize(im,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
if __name__=='__main__':
    for l in sys.argv[1:]: merge(l,l!='willow')

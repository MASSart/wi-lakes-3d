import sys,os,json,math,numpy as np,cv2
sys.path.insert(0,os.path.dirname(__file__))
import build as B, lines as LN
from run import prep
W='/home/claude/work'
def page_grids(lid):
    cfg=prep(lid); w=cfg['wbic']; hy=json.load(open(f'{W}/hydro/{w}.json'))
    return cfg,hy,[(p,LN.page_lines(w,p,np.load(f'{W}/hydro/{w}_p{p}_M.npy'),hy,cfg)) for p in cfg.get('pages',B.pages(w))]
def tiles(lid):
    cfg,hy,PG=page_grids(lid); nt=cfg.get('nt',2); meta={}
    for p,L in PG:
        LN.tiles(lid,p,L,nt=nt)
        ys,xs=np.where(L['lake']>0); y0,y1,x0,x1=ys.min(),ys.max(),xs.min(),xs.max(); Hh=y1-y0; Ww=x1-x0
        for a in range(nt):
            for b in range(nt):
                ty0=max(0,y0+a*Hh//nt-40); tx0=max(0,x0+b*Ww//nt-40); ty1=y0+(a+1)*Hh//nt+40; tx1=x0+(b+1)*Ww//nt+40
                k=1250/max(ty1-ty0,tx1-tx0); meta[f'{p}{a}{b}']=(ty0,tx0,k)
        print(lid,'page',p,'line pieces',len(L['keep']))
    json.dump({k:[int(v[0]),int(v[1]),float(v[2])] for k,v in meta.items()},open(f'{W}/cfg/{lid}.tiles.json','w'))
def make(lid):
    cfg,hy,PG=page_grids(lid); tm=json.load(open(f'{W}/cfg/{lid}.tiles.json'))
    x0,y0,x1,y1=hy['bbox']; pad=40; x0-=pad;y0-=pad;x1+=pad;y1+=pad
    ext=max(x1-x0,y1-y0); px=round(max(ext/700,3.0),3); Wd=int(math.ceil((x1-x0)/px)); H=int(math.ceil((y1-y0)/px))
    lake=B.raster_poly(hy['lake'],x0,y1,px,Wd,H)>0
    acc=np.zeros((H,Wd)); cnt=np.zeros((H,Wd)); covo=np.zeros((H,Wd),bool)
    jj,ii=np.meshgrid(np.arange(Wd),np.arange(H)); X=x0+(jj+.5)*px; Y=y1-(ii+.5)*px
    spots=[]
    for p,L in PG:
        A=cfg.get('lines',{}).get(str(p),{})
        pins=[]
        for t in cfg.get('gpins',{}).get(str(p),[]): pins.append((int(t[0]),int(t[1]),t[2]))
        for t in cfg.get('pins',[]):
            key=f'{p}{t[0]}{t[1]}' if len(t)==5 else None
            if key and key in tm:
                ty0,tx0,k=tm[key]; pins.append((int(tx0+t[2]/k),int(ty0+t[3]/k),t[4]))
        for t in cfg.get('gspots',{}).get(str(p),[]):
            spots.append((L['x0']+(t[0]+.5)*L['px'], L['y1']-(t[1]+.5)*L['px'], t[2]))
        for t in cfg.get('spots',[]):
            key=f'{p}{t[0]}{t[1]}'
            if key in tm:
                ty0,tx0,k=tm[key]; gx=tx0+t[2]/k; gy=ty0+t[3]/k
                spots.append((L['x0']+(gx+.5)*L['px'], L['y1']-(gy+.5)*L['px'], t[4]))
        V=LN.constraints(L,A,pins)
        # area-sum page constraints into output pixels
        u=((X-L['x0'])/L['px']).astype(np.float32); v=((L['y1']-Y)/L['px']).astype(np.float32)
        r=max(1,int(round(px/L['px'])))
        val=np.isfinite(V).astype(np.float32); Vz=np.nan_to_num(V).astype(np.float32)
        S=cv2.boxFilter(Vz,-1,(r,r),normalize=False); N=cv2.boxFilter(val,-1,(r,r),normalize=False)
        s=cv2.remap(S,u,v,cv2.INTER_NEAREST,borderValue=0); n=cv2.remap(N,u,v,cv2.INTER_NEAREST,borderValue=0)
        acc+=s; cnt+=n
        c=cv2.remap(L['cov'].astype(np.uint8),u,v,cv2.INTER_NEAREST,borderValue=0)>0; covo|=c
    fixed=lake&(cnt>0.5); D0=np.where(fixed,acc/np.maximum(cnt,1e-6),0.0)
    for Xs,Ys,val in spots:
        j=int((Xs-x0)/px); i=int((y1-Ys)/px)
        if 0<=i<H and 0<=j<Wd and lake[i,j]: fixed[i,j]=True; D0[i,j]=val
    D=LN.laplace(D0,lake,fixed)
    # flat pockets inside the innermost ring: raise (or lower, for a hump) toward the centre
    maxD=cfg['maxD']; vals=cfg.get('values',[0,5,10,15,20,25,30,40,50]); step=(vals[2]-vals[1]) if len(vals)>2 else 5
    free=lake&~fixed
    n,cc=cv2.connectedComponents(free.astype(np.uint8),connectivity=4)
    landn=cv2.dilate((~lake).astype(np.uint8),np.ones((3,3),np.uint8))>0
    for c in range(1,n):
        m=cc==c
        if m.sum()<6: continue
        bd=(cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8))>0)&~m
        ring=bd&fixed; nland=(bd&~lake).sum()
        if nland>0.25*max(bd.sum(),1): continue
        rv=D0[ring]
        if len(rv)==0 or rv.std()>0.6: continue
        v=float(np.median(rv))
        outer=(cv2.dilate(m.astype(np.uint8),np.ones((9,9),np.uint8))>0)&~m&~ring&lake
        mo=float(np.median(D[outer])) if outer.any() else v
        if any(abs(sv-v)<1e-6 for *_,sv in spots) and (m&(D>v+0.3)).any(): continue
        dt=cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,3); t=np.sqrt(dt/max(dt.max(),1))
        if mo<=v: peak=min(maxD,v+0.6*step) if v<maxD else v+0.3
        else: peak=max(0.5,v-0.6*step)
        D[m]=v+(peak-v)*t[m]
    D=np.where(lake,np.clip(D,0.3,maxD),np.nan)
    unk=lake&~covo
    meta,D,img,c=B.finish_grid(cfg,D,lake,unk,hy,x0,y1,px,f'{W}/out')
    render(lid,cfg,D,img,c); print(lid,'acres DNR',cfg.get('dnrAcres'),'model',round(meta['modelAcres']),'| max DNR',maxD,'model',round(meta['modelMaxFt'],1),'| unsurveyed',meta['unsurveyedAcres'],'| fixed px',int(fixed.sum()))
def render(lid,cfg,D,img,c):
    from matplotlib import cm
    v=np.full(img.shape+(3,),255,np.uint8); m=img<255
    col=(cm.viridis_r(np.clip(np.nan_to_num(D)/max(cfg['maxD'],1),0,1))[...,:3]*255).astype(np.uint8)[...,::-1]
    v[m]=col[m]; v[c>0]=(0.55*v[c>0]+[0,0,110]).astype(np.uint8)
    if os.path.exists(f'{W}/out/{lid}_u.png'):
        u=cv2.imread(f'{W}/out/{lid}_u.png',0)>0; v[u&((np.indices(u.shape).sum(0)//4)%2==0)]=(255,255,255)
    vals=cfg.get('values',[0,5,10,15,20,25,30,35,40,45,50])
    for t in vals[1:]:
        if t>cfg['maxD']: break
        e=((np.nan_to_num(D)>=t).astype(np.uint8)); e=cv2.morphologyEx(e,cv2.MORPH_GRADIENT,np.ones((2,2),np.uint8))>0
        v[e&m]=(0,0,0)
    k=900/max(v.shape[:2]); cv2.imwrite(f'{W}/img/{lid}_depth.png',cv2.resize(v,None,fx=k,fy=k,interpolation=cv2.INTER_NEAREST))
if __name__=='__main__':
    dict(tiles=tiles,make=make)[sys.argv[1]](sys.argv[2])

"""Build one lake: scans -> levels -> depth grid -> app files."""
import sys, os, json, math, numpy as np, cv2, pymupdf
sys.path.insert(0, os.path.dirname(__file__))
from georef import rings, densify, search, refine, apply
from levels import raster_poly, warp, regions, adjacency, shore_regions, bfs_levels
from collections import deque
WORK='/home/claude/work'
NOREF={}  # wbic -> trust section corners only
GCP={}   # (wbic,page) -> [(x,y,'35N6E:9,10,15,16',k)] section corners read off the map
INIT={}  # (wbic,page) -> lake bbox in fit image px + scale k
ROT={}  # (wbic,page) -> known map rotation in degrees
LEVCOL=np.array([[200,200,200],[90,230,255],[110,220,110],[255,170,70],[220,90,200],[60,60,230],[0,140,255],[120,60,0],[0,90,0],[90,0,90],[0,0,0]]+[[0,0,0]]*30,np.uint8)

def scan(w,page):
    d=pymupdf.open(f'{WORK}/pdf/{w}.pdf'); p=d[page]; pix=pymupdf.Pixmap(d,p.get_images()[0][0])
    if pix.n>1 or pix.alpha: pix=pymupdf.Pixmap(pymupdf.csGRAY,pix)
    return np.frombuffer(pix.samples,np.uint8).reshape(pix.h,pix.w).copy()

def pages(w):
    d=pymupdf.open(f'{WORK}/pdf/{w}.pdf'); return [i for i,p in enumerate(d) if p.get_images()]

def georef_page(w,page,hy,force=False):
    fn=f'{WORK}/hydro/{w}_p{page}_M.npy'
    if os.path.exists(fn) and not force: return np.load(fn), json.load(open(fn+'.q.json'))
    g0=scan(w,page); fs=min(1.0,3000/max(g0.shape)); g=cv2.resize(g0,None,fx=fs,fy=fs,interpolation=cv2.INTER_AREA) if fs<1 else g0
    tl=list(rings(hy['lake'])); ext=max(np.ptp(np.vstack(tl),0)); step=ext/800
    T=np.vstack([densify(r,step) for r in tl])
    oth=[f for f in hy['lakes'] if f['attributes']['WATERBODY_WBIC']!=w]
    O=np.vstack([densify(r,step) for r in rings(oth)]) if oth else np.zeros((0,2))
    best=None
    if GCP.get((w,page)):
        import plss
        S=[];Wp=[]
        for x,y,spec,kk in GCP[(w,page)]:
            p,err=plss.corner(spec); Wp.append(p); S.append([x/kk*fs,y/kk*fs])
        Wp=np.array(Wp); S=np.array(S)
        if len(Wp)>=3:
            A=np.c_[Wp,np.ones(len(Wp))]; sol,*_=np.linalg.lstsq(A,S,rcond=None); M=sol.T
        else:  # two corners: scale + rotation + shift, with the map's y axis flipped
            zw=(Wp[1,0]-Wp[0,0])+1j*(-(Wp[1,1]-Wp[0,1])); zs=(S[1,0]-S[0,0])+1j*(S[1,1]-S[0,1]); r=zs/zw
            Mlin=np.array([[r.real,r.imag],[r.imag,-r.real]]); M=np.c_[Mlin,S[0]-Mlin@Wp[0]]
            A=np.c_[Wp,np.ones(len(Wp))]; sol=M.T
        res=np.hypot(*(A@sol-S).T); print('   corners fit residual (scan px):',np.round(res/fs,1))
        M2,q=(refine(g,M,T,O) if not NOREF.get(w) else (M,dict(median_px=-1.0,within3=-1.0,coverage=-1.0))); q['search']=-2.0; q['rot']=0
        print('   corners+shore',{k:round(v,3) for k,v in q.items()}); best=(M2,q)
    if best is None and INIT.get((w,page)):
        iv=INIT[(w,page)]; bx0,by0,bx1,by1,kk=iv[:5]; rots=iv[5] if len(iv)>5 else [0]
        if not isinstance(rots,list): rots=[rots]
        bx0*=fs/kk;by0*=fs/kk;bx1*=fs/kk;by1*=fs/kk
        from georef import M_from
        for rot in rots:
            M1=M_from(1.0,math.radians(rot),0,0,np.zeros(2)); Q=apply(M1,T); ex=np.ptp(Q,0)
            s=((bx1-bx0)/ex[0]+(by1-by0)/ex[1])/2
            M=M1.copy(); M[:,:2]*=s
            if rot==0: M[0,:2]=M1[0,:2]*(bx1-bx0)/ex[0]; M[1,:2]=M1[1,:2]*(by1-by0)/ex[1]
            Qc=(apply(M,T).min(0)+apply(M,T).max(0))/2
            M[:,2]+=np.array([(bx0+bx1)/2,(by0+by1)/2])-Qc
            M2,q=refine(g,M,T,O); q['search']=-1.0; q['rot']=rot
            print('   init',{k:round(v,3) for k,v in q.items()})
            if best is None or q['within3']>best[1]['within3']: best=(M2,q)
    for base in ([] if best else ([cfg_rot] if (cfg_rot:=ROT.get((w,page))) is not None else [0,90,180,270])):
        sc,M=search(g,T,O,base=base,nscale=36,minin=0.7 if len(pages(w))==1 else 0.2); M2,q=refine(g,M,T,O); q['search']=float(sc); q['rot']=base
        print('   rot',base,{k:round(v,3) for k,v in q.items()})
        if best is None or q['within3']*q['coverage']>best[1]['within3']*best[1]['coverage']: best=(M2,q)
        if q['within3']>0.6 and q['coverage']>0.5: break
    M2,q=best
    M2=M2/fs; g=g0
    np.save(fn,M2); json.dump(q,open(fn+'.q.json','w'))
    v=cv2.cvtColor(g,cv2.COLOR_GRAY2BGR)
    for P,col in ((O,(255,0,0)),(T,(0,0,255))):
        for x,y in apply(M2,P).astype(int):
            if 0<=x<v.shape[1] and 0<=y<v.shape[0]: cv2.circle(v,(x,y),2,col,-1)
    k=1000/max(v.shape[:2]); cv2.imwrite(f'{WORK}/img/{w}_p{page}_fit.jpg',cv2.resize(v,None,fx=k,fy=k,interpolation=cv2.INTER_AREA))
    return M2,q

def page_levels(w,page,M,hy,cfg):
    g=scan(w,page); spx=1/math.sqrt(abs(np.linalg.det(M[:,:2]))); px=spx*0.6
    x0,y0,x1,y1=hy['bbox']; x0-=60;y0-=60;x1+=60;y1+=60
    W=int((x1-x0)/px)+1; H=int((y1-y0)/px)+1
    lake=raster_poly(hy['lake'],x0,y1,px,W,H); wp,cov=warp(g,M,x0,y1,px,W,H)
    ink=((g<128)*255).astype(np.uint8); wi,_=warp(ink,M,x0,y1,px,W,H)   # thin 1-px lines survive the resampling
    wp=np.where(wi>cfg.get('inkthr',60),0,255).astype(np.uint8)
    lab,n,dark=regions(wp,lake,cov,thr=215,close=1,erode=0,minarea=cfg.get('minarea',400),link=cfg.get('link',10),pair=cfg.get('pair',45))
    adj=adjacency(lab,gap=cfg.get('gap',5)); sh,fr=shore_regions(lab,lake,near=cfg.get('near',8),frac=cfg.get('frac',0.3))
    # manual corrections: (page, scan_x, scan_y, level) -> pin that region's level
    Minv=np.linalg.inv(np.vstack([M,[0,0,1]]))
    pins={}
    for o in cfg.get('pins',[]):
        if o[0]!=page: continue
        k=o[4] if len(o)>4 else 1.0
        X,Y,_=Minv@[o[1]/k,o[2]/k,1]; j=int((X-x0)/px); i=int((y1-Y)/px)
        r=lab[i-3:i+4,j-3:j+4]; r=r[r>0]
        if len(r): pins[int(np.bincount(r).argmax())]=o[3]
        else: print('  pin missed',o)
    for r,l in cfg.get('pinr',{}).get(str(page),{}).items(): pins[int(r)]=l
    lv=levels_with_pins(adj,sh,pins)
    # thin slivers along the shore (between the printed shoreline and the GPS shoreline, or squeezed
    # between tight lines) are never deeper than the water next to them
    areas=np.bincount(lab.ravel()); small=cfg.get('sliver',15000)
    for _ in range(3):
        for r in list(lv):
            if r in pins or areas[r]>=small or fr.get(r,0)<0.05: continue
            nb=[lv[s] for s in adj[r] if s in lv and areas[s]>=small]
            if nb: lv[r]=min(lv[r],min(nb))
    L=np.full(lab.shape,-1,np.int16)
    for r,l in lv.items(): L[lab==r]=l
    return dict(L=L,lab=lab,lake=lake,cov=cov,wp=wp,x0=x0,y1=y1,px=px,W=W,H=H,adj=adj,lv=lv,M=M)

def levels_with_pins(adj,shore,pins):
    """Level = number of depth lines crossed from shore. A pinned region fixes its own level,
    and shifts everything deeper than it (reached by stepping further from shore) by the same amount.
    A pin of -1 marks a region as not water (e.g. a marsh symbol area) -> it is skipped."""
    ds={}; dq=deque()
    for r in shore: ds[r]=0; dq.append(r)
    while dq:
        r=dq.popleft()
        for s in adj[r]:
            if s not in ds and pins.get(s)!=-1: ds[s]=ds[r]+1; dq.append(s)
    lvl=dict(ds)
    for r,p in sorted(pins.items(),key=lambda kv: ds.get(kv[0],0)):
        if p<0: lvl.pop(r,None); continue
        d0=ds.get(r,0); off=p-d0; lvl[r]=p
        seen={r}; dq=deque([r])
        while dq:
            x=dq.popleft()
            for s in adj[x]:
                if s in seen or s in pins: continue
                if ds.get(s,-1)>ds.get(x,d0 if x==r else -1):
                    seen.add(s); lvl[s]=ds[s]+off; dq.append(s)
    return lvl

def check_image(w,page,P,fn,width=1400):
    """Levels painted back onto the original scan. Pixel (x,y) in this image = scan (x/k, y/k); k saved alongside."""
    g=scan(w,page); h,wd=g.shape; k=width/wd
    sm=cv2.resize(g,(width,int(h*k)),interpolation=cv2.INTER_AREA)
    Minv=np.linalg.inv(np.vstack([P['M'],[0,0,1]]))
    jj,ii=np.meshgrid(np.arange(sm.shape[1]),np.arange(sm.shape[0]))
    u=jj/k; v=ii/k
    X=Minv[0,0]*u+Minv[0,1]*v+Minv[0,2]; Y=Minv[1,0]*u+Minv[1,1]*v+Minv[1,2]
    gj=((X-P['x0'])/P['px']).astype(np.float32); gi=((P['y1']-Y)/P['px']).astype(np.float32)
    L=cv2.remap(P['L'].astype(np.float32),gj,gi,cv2.INTER_NEAREST,borderValue=-1).astype(int)
    U=cv2.remap(((P['lab']>0)&(P['L']<0)).astype(np.uint8),gj,gi,cv2.INTER_NEAREST,borderValue=0)
    vv=cv2.cvtColor(sm,cv2.COLOR_GRAY2BGR); m=L>=0
    vv[m]=(0.4*vv[m]+0.6*LEVCOL[np.clip(L[m],0,40)]).astype(np.uint8); vv[U>0]=(0,0,255)
    for x in range(0,width,100):
        cv2.line(vv,(x,0),(x,vv.shape[0]),(255,0,255) if x%500==0 else (230,180,255),1); cv2.putText(vv,str(x),(x+2,14),0,0.45,(160,0,160),1)
    for y in range(0,vv.shape[0],100):
        cv2.line(vv,(0,y),(width,y),(255,0,255) if y%500==0 else (230,180,255),1); cv2.putText(vv,str(y),(2,y-2),0,0.45,(160,0,160),1)
    cv2.imwrite(fn,vv); json.dump(dict(k=k),open(fn+'.k.json','w'))

def depth_from_levels(P, values, maxD):
    """values[l] = depth (ft) of the line on the shore side of level l (values[0]=0)."""
    L=P['L'].astype(np.int32); lake=P['lake']>0; cov=P['cov']&lake
    known=(L>=0)
    # spread levels over the ink (line pixels) and tiny gaps: nearest labelled pixel, within coverage
    dt,idx=cv2.distanceTransformWithLabels((~known).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    ky,kx=np.where(known); lut=np.zeros(idx.max()+1,np.int32); lut[idx[ky,kx]]=L[ky,kx]
    Lf=np.where(lake&cov&(dt<25),lut[idx],-1)
    nL=max(Lf.max()+1,1); D=np.full(L.shape,np.nan,np.float32)
    land=(~lake).astype(np.uint8)
    vals=list(values)+[values[-1]+(values[-1]-values[-2] if len(values)>1 else 5)]*(nL+2)
    # which regions have a deeper neighbour
    for l in range(nL):
        m=Lf==l
        if not m.any(): continue
        shallow=((Lf<l)&(Lf>=0))|(land>0)
        d_out=cv2.distanceTransform((~shallow).astype(np.uint8),cv2.DIST_L2,5)
        deeper=(Lf>l)
        v0,v1=vals[l],vals[l+1]
        if deeper.any():
            d_in=cv2.distanceTransform((~deeper).astype(np.uint8),cv2.DIST_L2,5)
        else: d_in=np.full(L.shape,1e9,np.float32)
        # pockets with no deeper ground: rise from the line value toward a peak
        n,cc=cv2.connectedComponents(m.astype(np.uint8),connectivity=8)
        for c in range(1,n):
            mc=cc==c
            near_deeper=np.min(d_in[mc])<12
            if near_deeper:
                t=d_out[mc]/(d_out[mc]+d_in[mc]); D[mc]=v0+(v1-v0)*t
            else:
                peak=min(maxD, v0+0.6*(v1-v0)) if v0<maxD else v0+0.5
                peak=max(peak,v0+0.5)
                dm=d_out[mc]; D[mc]=v0+(peak-v0)*np.sqrt(np.clip(dm/max(dm.max(),1),0,1))
    D[~lake]=np.nan
    return D, Lf

def lakepage(w):
    import subprocess,re,html
    s=subprocess.run(["curl","-s","--max-time","60",f"https://apps.dnr.wi.gov/lakes/lakepages/LakeDetail.aspx?wbic={w}"],capture_output=True,text=True).stdout
    t=html.unescape(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',s)))
    m=re.search(r'is a ([\d,.]+) acre lake located in ([A-Za-z, ]+?) Count',t)
    acres=float(m.group(1).replace(',','')) if m else None; county=m.group(2).replace(', ','/').strip() if m else None
    m=re.search(r'maximum depth of ([\d.]+) feet',t); maxd=float(m.group(1)) if m else None
    fish={}
    fm=re.search(r' Fish ((?:[A-Z][A-Za-z ]+ \((?:Common|Present|Abundant)\) ?)+)',t)
    if fm:
        for n,a in re.findall(r'([A-Z][A-Za-z ]+?) \((Common|Present|Abundant)\)',fm.group(1)): fish[n.strip()]=a
    return dict(acres=acres,county=county,maxD=maxd,fish=fish)

def finish(cfg, Ds, hy, out_dir):
    """Combine page depth grids into the app grid and write <id>.png/.json/_c.png/_u.png."""
    x0,y0,x1,y1=hy['bbox']; pad=40; x0-=pad;y0-=pad;x1+=pad;y1+=pad
    ext=max(x1-x0,y1-y0); px=max(ext/700, 3.0); px=round(px,3)
    W=int(math.ceil((x1-x0)/px)); H=int(math.ceil((y1-y0)/px))
    lake=raster_poly(hy['lake'],x0,y1,px,W,H)>0
    acc=np.zeros((H,W),np.float64); wt=np.zeros((H,W),np.float64)
    for P,D in Ds:
        # sample page grid at output pixel centres with area averaging
        k=P['px']/px
        valid=np.isfinite(D).astype(np.float32); Dz=np.nan_to_num(D).astype(np.float32)
        jj,ii=np.meshgrid(np.arange(W),np.arange(H))
        X=x0+(jj+.5)*px; Y=y1-(ii+.5)*px
        u=((X-P['x0'])/P['px']-.5).astype(np.float32); v=((P['y1']-Y)/P['px']-.5).astype(np.float32)
        r=max(1,int(round(1/k)))
        if r>1:
            Dz=cv2.blur(Dz,(r,r)); valid=cv2.blur(valid,(r,r))
        s=cv2.remap(Dz,u,v,cv2.INTER_LINEAR,borderValue=0); c=cv2.remap(valid,u,v,cv2.INTER_LINEAR,borderValue=0)
        good=c>0.5; acc[good]+=s[good]/c[good]; wt[good]+=1
    D=np.where(wt>0,acc/np.maximum(wt,1),np.nan); D[~lake]=np.nan
    unk=lake&~np.isfinite(D)
    # fill gaps (water not on any sheet / not reached) smoothly from surroundings, shore = 0
    if unk.any():
        F=np.where(lake,np.nan_to_num(D),0).astype(np.float32)
        known=(~unk).astype(np.float32)
        for _ in range(400):
            b=cv2.blur(F*known,(5,5)); n=cv2.blur(known,(5,5))
            F=np.where(unk,np.where(n>0,b/np.maximum(n,1e-6),F),F)
            known=np.where(unk&(n>0),np.minimum(known+0.02,1),known)
        D[unk]=F[unk]
    D=np.where(lake,np.clip(D,0.3,cfg['maxD']),np.nan)
    return finish_grid(cfg,D,lake,unk,hy,x0,y1,px,out_dir)

def finish_grid(cfg,D,lake,unk,hy,x0,y1,px,out_dir):
    H,W=lake.shape
    maxD=cfg['maxD']; scale=5.0 if maxD*5<=250 else round(250/maxD,3)
    img=np.full((H,W),255,np.uint8); img[lake]=np.clip(np.round(D[lake]*scale),1,254).astype(np.uint8)
    lid=cfg['id']; cv2.imwrite(f'{out_dir}/{lid}.png',img)
    acres=lake.sum()*px*px*math.cos(math.radians(45.5))**2/4046.86
    unk_ac=unk.sum()*px*px*math.cos(math.radians(45.5))**2/4046.86
    if unk_ac>max(10,0.02*acres): cv2.imwrite(f'{out_dir}/{lid}_u.png',(unk*255).astype(np.uint8))
    # caution: stream mouths, narrows with flow, and dams
    c=np.zeros((H,W),np.uint8); mpp=px*math.cos(math.radians(45.5))
    def topix(X,Y): return int((X-x0)/px),int((y1-Y)/px)
    edge=cv2.dilate((~lake).astype(np.uint8),np.ones((3,3),np.uint8))&lake.astype(np.uint8)
    for f in hy['streams']:
        for path in f['geometry'].get('paths',[]):
            pts=densify(np.array(path,float),px)
            ins=[(lambda j,i: 0<=i<H and 0<=j<W and lake[i,j])(*topix(X,Y)) for X,Y in pts]
            for a in range(1,len(pts)):
                if ins[a]!=ins[a-1]:
                    j,i=topix(*pts[a]); cv2.circle(c,(j,i),int(140/mpp),1,-1)
    for X,Y in cfg.get('dams3857',[]):
        j,i=topix(X,Y); cv2.circle(c,(j,i),int(min(300,0.08*max(H,W)*mpp)/mpp),1,-1)
    R=max(1,int(45/mpp)); op=cv2.morphologyEx(lake.astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*R+1,2*R+1)))
    narrow=lake&(op==0)
    if cfg.get('flowage'):
        n,cc,st,_=cv2.connectedComponentsWithStats(narrow.astype(np.uint8))
        for k_ in range(1,n):
            if st[k_,cv2.CC_STAT_AREA]*mpp*mpp>4000: c[cc==k_]=1
    c=(c>0)&lake
    cv2.imwrite(f'{out_dir}/{lid}_c.png',(c*255).astype(np.uint8))
    from pyproj import Transformer
    tr=Transformer.from_crs(3857,4326,always_xy=True)
    ys,xs=np.where(lake); lon,lat=tr.transform(x0+(xs.mean()+.5)*px, y1-(ys.mean()+.5)*px)
    meta=dict(id=lid,name=cfg['name'],county=cfg['county'],wbic=cfg['wbic'],dnrAcres=cfg.get('dnrAcres'),dnrMaxFt=maxD,
              surveyYear=cfg.get('year'),grid=dict(file=f'{lid}.png',w=W,h=H,x0=round(x0,3),y0=round(y1,3),px=px,scale=scale),
              center=dict(lat=lat,lon=lon),modelMaxFt=float(np.nanmax(D)),modelAcres=float(acres),
              hydroType=cfg.get('hydroType'),unsurveyedAcres=int(round(unk_ac)) if unk_ac>max(10,0.02*acres) else 0)
    json.dump(meta,open(f'{out_dir}/{lid}.json','w'),indent=1)
    return meta, D, img, c

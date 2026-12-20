"""Trace the old river channel through drainage lakes/flowages (deepest connected path from the main
river inlet to the outlet) and add it to the lake's caution mask (<id>_c.png), so the ice map thins it."""
import json,sys,os,math,numpy as np,cv2
from skimage.graph import route_through_array
sys.path.insert(0,'/home/claude/work/pipe'); import hydro
R='/home/claude/wi-lakes-3d'
def run(lid,min_order=3,width_m=70):
    m=json.load(open(f'{R}/{lid}.json')); w=m['wbic']; g=m['grid']
    fn=f'/home/claude/work/hydro/{w}.json'
    if not os.path.exists(fn):
        L=hydro.lake(w); b=hydro.bbox(L); nl,st=hydro.around(b,0.1); json.dump(dict(lake=L,lakes=nl,streams=st,bbox=b),open(fn,'w'))
    hy=json.load(open(fn))
    img=cv2.imread(f"{R}/{g['file']}",0); water=img<255; D=np.where(water,img/g['scale'],0.0)
    H,W=img.shape; mpp=g['px']*math.cos(math.radians(m['center']['lat']))
    topix=lambda X,Y:(int((X-g['x0'])/g['px']),int((g['y0']-Y)/g['px']))
    wd=cv2.dilate(water.astype(np.uint8),np.ones((9,9),np.uint8))>0
    dt,lab=cv2.distanceTransformWithLabels((~water).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    wy,wx=np.where(water); lut=np.zeros((lab.max()+1,2),int); lut[lab[wy,wx]]=np.c_[wx,wy]
    ends=[]
    for f in hy['streams']:
        o=f['attributes'].get('STREAM_ORDER') or 0
        if o<min_order: continue
        for p in f['geometry'].get('paths',[]):
            pts=[topix(*q) for q in p]
            ins=[0<=x<W and 0<=y<H and wd[y,x] for x,y in pts]
            for a in range(1,len(pts)):
                if ins[a]!=ins[a-1]:
                    x,y=pts[a] if ins[a] else pts[a-1]
                    x,y=lut[lab[y,x]]
                    ends.append((o,int(x),int(y),f['attributes'].get('ROW_NAME')))
    # dams (outlet) and places where a neighbouring lake/flowage joins on (river continues through it)
    LM=json.load(open(f'{R}/landmarks.json'))['lakes'].get(lid,[])
    from pyproj import Transformer
    tr=Transformer.from_crs(4326,3857,always_xy=True)
    for d in LM:
        if d['type']!='dam': continue
        X,Y=tr.transform(d['lon'],d['lat']); x,y=topix(X,Y)
        if 0<=x<W and 0<=y<H:
            x,y=lut[lab[min(max(y,0),H-1),min(max(x,0),W-1)]]; ends.append((9,int(x),int(y),d['name']))
    sys.path.insert(0,'/home/claude/work/pipe'); from levels import raster_poly
    for f in hy['lakes']:
        a=f['attributes']
        if a.get('WATERBODY_WBIC')==w: continue
        if a.get('WATERBODY_ROW_NAME') is None: continue
        o=raster_poly([f],g['x0'],g['y0'],g['px'],W,H)>0
        touch=o&wd&~water
        if touch.sum()>=3 and (o.sum()*mpp*mpp/4046.86)>20:
            ys,xs=np.where(touch); i=len(ys)//2; x,y=lut[lab[ys[i],xs[i]]]; ends.append((8,int(x),int(y),a['WATERBODY_ROW_NAME']))
    # merge nearby ends
    U=[]
    for e in sorted(ends,key=lambda e:-e[0]):
        if all(math.hypot(e[1]-u[1],e[2]-u[2])*mpp>300 for u in U): U.append(e)
    if len(U)<2: print(lid,'no river through it',U); return 0
    Dm=float(D.max()); cost=np.where(water,((Dm-D)/Dm+0.03)**4,1e6)
    ch=np.zeros((H,W),np.uint8); lines=[]
    main=U[0]
    for e in U[1:]:
        if e[0]<min_order: continue
        path,c=route_through_array(cost,(main[2],main[1]),(e[2],e[1]),fully_connected=True,geometric=True)
        P=np.array(path)[:,::-1].astype(np.int32)
        cv2.polylines(ch,[P],False,1,max(1,int(width_m/mpp)))
        A=cv2.approxPolyDP(P.reshape(-1,1,2),1.0,False).reshape(-1,2); lines.append(A.tolist())
    ch=(ch>0)&water
    cf=f"{R}/{lid}_c.png"; c=cv2.imread(cf,0)>127 if os.path.exists(cf) else np.zeros_like(water)
    new=c|ch; cv2.imwrite(cf,(new*255).astype(np.uint8))
    m['channel']=dict(lines=lines,widthPx=round(width_m/(g['px']*math.cos(math.radians(m['center']['lat']))),2)); json.dump(m,open(f'{R}/{lid}.json','w'),indent=1)
    print(lid,'rivers',[(u[3],u[0]) for u in U],'channel acres',round(ch.sum()*mpp*mpp/4046.86))
    v=cv2.cvtColor(np.where(water,255-img,40).astype(np.uint8),cv2.COLOR_GRAY2BGR); v[c]=(0,140,255); v[ch]=(0,0,255)
    k=700/max(H,W); cv2.imwrite(f'/home/claude/work/img/ch_{lid}.png',cv2.resize(v,None,fx=k,fy=k,interpolation=cv2.INTER_NEAREST))
    return 1
if __name__=='__main__':
    for l in sys.argv[1:]: run(l)

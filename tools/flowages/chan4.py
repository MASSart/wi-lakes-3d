import sys,json,cv2,math,numpy as np
sys.path[:0]=['/home/claude/wi-lakes-3d/tools']
import build as B
from rt import WB
from skimage.graph import route_through_array
R='/home/claude/wi-lakes-3d/'
WR='--write' in sys.argv
OLD='/home/claude/rt/oldrepo/'
def go(l):
    m=json.load(open(f'{OLD}{l}.json')); g=m['grid']; im=np.load(f'G_{l}.npy'); old=cv2.imread(f'{OLD}{l}.png',0); w=old<255; H,W=w.shape; mpp=g['px']*math.cos(math.radians(45.55)); D=np.where(w,im/5.,0)
    hy=json.load(open(f'/home/claude/work/hydro/{WB[l]}.json')); cfg=dict(id=l,name=m['name'],county=m['county'],wbic=m['wbic'],maxD=m['dnrMaxFt'],flowage=l!='bridge')
    B.finish_grid(cfg,np.where(w,D,np.nan),w,np.zeros_like(w),hy,g['x0'],g['y0'],g['px'],'/home/claude/work/out')
    base=cv2.imread(f'/home/claude/work/out/{l}_c.png',0)>0; oldc=cv2.imread(f'{OLD}{l}_c.png',0)>0; k=max(1,int(70/mpp)); spot=np.zeros((H,W),np.uint8)
    for x,y,r in SPOT[l]: cv2.circle(spot,(x,y),int(r/mpp),1,-1)
    base|=(spot>0)&w
    if l in ENDS:
        cor=np.zeros((H,W),np.uint8)
        for q in m['channel']['lines']: cv2.polylines(cor,[np.array(q,np.int32)],False,1,int(round(m['channel']['widthPx']))+2)
        ds=cv2.distanceTransform(w.astype(np.uint8),cv2.DIST_L2,5)*mpp
        # follow the drawn river bed: deep, and deeper than what lies around it
        ring=cv2.blur(D,(0*0+int(260/mpp)|1,)*2)/np.maximum(cv2.blur(w.astype(np.float64),(int(260/mpp)|1,)*2),1e-3); rel=D-ring
        cost=np.where(w,np.exp(-D/3.2)*6+.06+1.2*np.exp(-ds/45)+.55*np.exp(-np.clip(rel,-3,4)*.8),1e5)
        yy,xx=np.where(w); snap=lambda p:(lambda i:(int(yy[i]),int(xx[i])))(np.argmin((xx-p[0])**2+(yy-p[1])**2)); lines=[]; ch=np.zeros((H,W),np.uint8)
        a,ends=ENDS[l]
        for e in ends:
            path,_=route_through_array(cost,snap(a),snap(e),fully_connected=True,geometric=True); P=np.array(path)[:,::-1].astype(np.int32)
            # stop where it joins what is already drawn
            keep=ch[P[:,1],P[:,0]]==0
            if lines and keep.any(): P=P[max(0,np.argmax(keep)-1):]
            t=cv2.approxPolyDP(P.reshape(-1,1,2),.8,False).reshape(-1,2); lines.append(t.tolist())
            cv2.polylines(ch,[P],False,1,1); cost[ch>0]=.01
        cz=np.zeros((H,W),np.uint8)
        for q in lines: cv2.polylines(cz,[np.array(q,np.int32)],False,1,k)
        c=(base|(oldc&(cor==0))|(cz>0))&w; m['channel']['lines']=lines
    else: c=(base|oldc)&w; lines=[]
    print(l,'caution cells old %d new %d of %d'%(oldc.sum(),c.sum(),w.sum()),'lines',[len(q) for q in lines],'channel depth median %.1f, lake %.1f'%(np.median(D[(ch>0)&w]) if lines else 0,np.median(D[w])))
    m['modelMaxFt']=float(D[w].max()); m['unsurveyedAcres']=0
    v=cv2.imread(f'/tmp/d_{l}.png'); f=v.shape[1]/W; o=cv2.resize(c.astype(np.uint8),(v.shape[1],v.shape[0]),interpolation=0)>0; v[o]=(.6*v[o]+np.array([0,60,110])).astype(np.uint8)
    for q in lines: cv2.polylines(v,[((np.array(q)+.5)*f).astype(np.int32)],False,(0,255,255),2,cv2.LINE_AA)
    cv2.imwrite(f'/tmp/c_{l}.png',v)
    if WR:
        cv2.imwrite(R+l+'.png',im); cv2.imwrite(R+l+'_c.png',(c*255).astype(np.uint8)); json.dump(m,open(R+l+'.json','w'),indent=1)
def near(l):
    m=json.load(open(f'{OLD}{l}.json')); return m
SPOT=dict(bridge=[],nokomis=[(106,665,200),(609,368,120)],spirit=[(966,274,200)],willow=[(588,447,200)])
_w=cv2.imread(OLD+'bridge.png',0)<255; _y,_x=np.where(_w); i=_x.argmin(); SPOT['bridge'].append((int(_x[i]),int(_y[i]),90))
_q=_x>330; j=np.where(_q)[0][_y[_q].argmin()]; SPOT['bridge'].append((int(_x[j]),int(_y[j]),60)); print('bridge spots',SPOT['bridge'])
ENDS=dict(nokomis=((106,665),[(609,368),(52,485),(83,2),(198,211)]),spirit=((966,274),[(29,137),(328,262)]),willow=((588,447),[(589,61),(9,545),(58,370)]))
for l in ('bridge','nokomis','spirit','willow'):
    if len([a for a in sys.argv[1:] if a[0]!='-'])==0 or l in sys.argv: go(l)

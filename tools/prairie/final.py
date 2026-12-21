import numpy as np,json,cv2,sys,math
sys.path.insert(0,'/home/claude/wi-lakes-3d/tools')
import build as B
D=np.load('D0.npy');cov=np.load('cov.npy');g=json.load(open('grid.json'));P=json.load(open('pins.json'))
H,W=D.shape;lake=np.isfinite(D)
ii,jj=np.mgrid[0:H,0:W];num=np.zeros((H,W));den=np.full((H,W),0.3)
sig=25/g['px']
for i,j,v,m in P:
    if not np.isfinite(m): continue
    w=np.exp(-((ii-i)**2+(jj-j)**2)/(2*sig*sig)); num+=w*(v-m); den+=w
D=D+num/den
from masks import masks
pl=json.load(open('pl6.json')); hy0=json.load(open('../hydro/1013000.json')); by1=hy0['bbox'][3]; bx0=hy0['bbox'][0]
L=lake.astype(np.float32); Dz=np.nan_to_num(D).astype(np.float32)
def nblur(sx,sy):
    return cv2.GaussianBlur(Dz*L,(0,0),sigmaX=sx,sigmaY=sy)/np.maximum(cv2.GaussianBlur(L,(0,0),sigmaX=sx,sigmaY=sy),1e-6)
Wt=np.zeros((H,W))
for k in ('1','2','3','4'):
    s_,tx,ty=pl[k]; h=masks(int(k))[1].shape[0]; cy=ty+h*s_; Y=by1+60-cy; r=(g['y1']-Y)/g['px']
    Wt=np.maximum(Wt,np.exp(-((ii-r)**2)/(2*5**2)))
# west crop edge of piece 4 & 3 (left image edge)
for k in ('3','4'):
    s_,tx,ty=pl[k]; X=tx+bx0-60; c_=(X-g['x0'])/g['px']; h=masks(int(k))[1].shape[0]
    r0=(g['y1']-(by1+60-ty))/g['px']; r1=(g['y1']-(by1+60-(ty+h*s_)))/g['px']
    Wt=np.maximum(Wt,np.exp(-((jj-c_)**2)/(2*3**2))*((ii>=r0)&(ii<=r1)))
Bl=nblur(3,6)
D=(1-Wt)*np.nan_to_num(D)+Wt*Bl
D=np.where(lake,np.clip(D,0.3,None),np.nan)
unk=lake&~cov
hy=json.load(open('../hydro/1013000.json'))
cfg=dict(id='prairie',name='Prairie Lake',county='Oneida',wbic=1013000,dnrAcres=59.0,maxD=13.0,year=None,hydroType='SEEPAGE',dams3857=[])
meta,D2,img,c=B.finish_grid(cfg,D,lake,unk,hy,g['x0'],g['y1'],g['px'],'/home/claude/work/out')
ac=unk.sum()*g['px']**2*math.cos(math.radians(45.6))**2/4046.86
cv2.imwrite('/home/claude/work/out/prairie_u.png',(unk*255).astype(np.uint8))
meta.update(dnrMaxFt=10.0,surveyYear='Bud Chippewa',unsurveyedAcres=int(round(ac)),
  source='Sonar depth chart (1 ft lines) provided by Bud Chippewa, lined up to the DNR shoreline and the GPS position of Lylas Road')
json.dump(meta,open('/home/claude/work/out/prairie.json','w'),indent=1)
print({k:v for k,v in meta.items() if k!='grid'},meta['grid'])
# check image
v=np.full((H,W,3),255,np.uint8);from matplotlib import cm
col=(cm.viridis_r(np.clip(np.nan_to_num(D2)/13,0,1))[...,:3]*255).astype(np.uint8)[...,::-1];v[lake]=col[lake]
for t in range(1,13):
    e=cv2.morphologyEx((np.nan_to_num(D2)>=t).astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((2,2),np.uint8))>0; v[e&lake]=(0,0,0) if t%5==0 else (90,90,90)
v[unk&((ii+jj)//3%2==0)]=(220,220,220)
cv2.imwrite('check.png',cv2.resize(v,None,fx=3,fy=3,interpolation=cv2.INTER_NEAREST))

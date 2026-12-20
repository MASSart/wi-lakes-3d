import sys,os,json,numpy as np,cv2
sys.path.insert(0,os.path.dirname(__file__))
import build as B, hydro
W='/home/claude/work'
def load(lid):
    return json.load(open(f'{W}/cfg/{lid}.json'))
def prep(lid):
    cfg=load(lid); w=cfg['wbic']
    if not os.path.exists(f'{W}/hydro/{w}.json'):
        L=hydro.lake(w); b=hydro.bbox(L); nl,st=hydro.around(b,0.6)
        json.dump(dict(lake=L,lakes=nl,streams=st,bbox=b),open(f'{W}/hydro/{w}.json','w'))
    if not os.path.exists(f'{W}/pdf/{w}.pdf'):
        os.system(f'curl -sL --max-time 180 -o {W}/pdf/{w}.pdf "{cfg["map"]}"')
    if 'maxD' not in cfg:
        f=B.lakepage(w); cfg.update(dnrAcres=f['acres'],maxD=f['maxD'],county=cfg.get('county') or f['county'],fish=f['fish'])
        json.dump(cfg,open(f'{W}/cfg/{lid}.json','w'),indent=1)
    return cfg
def georef(lid,force=False):
    cfg=prep(lid); w=cfg['wbic']; hy=json.load(open(f'{W}/hydro/{w}.json'))
    for p,v in cfg.get('init',{}).items(): B.INIT[(w,int(p))]=v
    for p,v in cfg.get('gcp',{}).items(): B.GCP[(w,int(p))]=v
    if cfg.get('norefine'): B.NOREF[w]=True
    for p in cfg.get('pages',B.pages(w)):
        M,q=B.georef_page(w,p,hy,force); print(lid,'page',p,{k:round(v,3) for k,v in q.items()})
def check(lid):
    cfg=prep(lid); w=cfg["wbic"]; hy=json.load(open(f'{W}/hydro/{w}.json'))
    for p in cfg.get('pages',B.pages(w)):
        M=np.load(f'{W}/hydro/{w}_p{p}_M.npy'); P=B.page_levels(w,p,M,hy,cfg)
        B.check_image(w,p,P,f'{W}/img/{lid}_p{p}_check.jpg'); print(lid,p,'levels',sorted(set(P['lv'].values())))
def make(lid):
    cfg=prep(lid); w=cfg["wbic"]; hy=json.load(open(f'{W}/hydro/{w}.json')); Ds=[]
    for p in cfg.get('pages',B.pages(w)):
        M=np.load(f'{W}/hydro/{w}_p{p}_M.npy'); P=B.page_levels(w,p,M,hy,cfg)
        D,_=B.depth_from_levels(P,cfg.get('values',[0,5,10,15,20,25,30,35,40,45,50,60,70,80,90,100]),cfg['maxD']); Ds.append((P,D))
    meta,D,img,c=B.finish(cfg,Ds,hy,f'{W}/out')
    v=np.full(img.shape+(3,),255,np.uint8); m=img<255
    from matplotlib import cm
    col=(cm.viridis_r(np.clip(D/ max(cfg['maxD'],1),0,1))[...,:3]*255).astype(np.uint8)[...,::-1]
    v[m]=col[m]; v[c>0]=(0.5*v[c>0]+[0,0,127]).astype(np.uint8)
    if os.path.exists(f'{W}/out/{lid}_u.png'): u=cv2.imread(f'{W}/out/{lid}_u.png',0)>0; v[u&((np.indices(u.shape).sum(0)//4)%2==0)]=(255,255,255)
    # contour lines every 5 ft for checking
    for t in range(5,int(cfg['maxD'])+1,5):
        e=((D>=t).astype(np.uint8)); e=cv2.morphologyEx(e,cv2.MORPH_GRADIENT,np.ones((2,2),np.uint8))>0
        v[e&m]=(0,0,0)
    k=900/max(v.shape[:2]); cv2.imwrite(f'{W}/img/{lid}_depth.png',cv2.resize(v,None,fx=k,fy=k,interpolation=cv2.INTER_NEAREST))
    print(lid,'acres DNR',cfg.get('dnrAcres'),'model',round(meta['modelAcres']),'| max DNR',cfg['maxD'],'model',round(meta['modelMaxFt'],1),'| unsurveyed',meta['unsurveyedAcres'],'| grid',img.shape)
if __name__=='__main__':
    stage,lid=sys.argv[1],sys.argv[2]
    dict(georef=georef,check=check,make=make,regeo=lambda l: georef(l,True))[stage](lid)

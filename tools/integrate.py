import sys,os,json,subprocess,shutil,math
sys.path.insert(0,'/home/claude/work/pipe')
import landmarks as LM, run2
W='/home/claude/work'; R='/home/claude/wi-lakes-3d'
def clarity(lat,lon):
    U="https://dnrmaps.wi.gov/arcgis/rest/services/WY_Lakes_AIS/WY_LAKE_SATELLITE_WATER_CLARITY_RESULTS/MapServer/9/query"
    r=subprocess.run(["curl","-s","--max-time","60","-G",U,"--data-urlencode",f"geometry={lon},{lat}","--data-urlencode","geometryType=esriGeometryPoint","--data-urlencode","inSR=4326","--data-urlencode","outFields=SATELLITE_CLARITY_FEET,YEAR","--data-urlencode","returnGeometry=false","--data-urlencode","f=json"],capture_output=True,text=True)
    fs=json.loads(r.stdout).get('features',[])
    if not fs: return None
    return max(fs,key=lambda f:f['attributes']['YEAR'])['attributes']['SATELLITE_CLARITY_FEET']
def do(lid):
    cfg=json.load(open(f'{W}/cfg/{lid}.json')); w=cfg['wbic']; hy=json.load(open(f'{W}/hydro/{w}.json'))
    dams=LM.dams(hy['lake']); cfg['dams3857']=[[d['x'],d['y']] for d in dams]
    json.dump(cfg,open(f'{W}/cfg/{lid}.json','w'),indent=1)
    run2.make(lid)
    meta=json.load(open(f'{W}/out/{lid}.json'))
    for suf in ['.png','.json','_c.png','_u.png']:
        if os.path.exists(f'{W}/out/{lid}{suf}'): shutil.copy(f'{W}/out/{lid}{suf}',f'{R}/{lid}{suf}')
    lms=LM.landings(w)+[{k:v for k,v in d.items() if k in('type','name','lat','lon','note')} for d in dams]
    sd=clarity(meta['center']['lat'],meta['center']['lon'])
    if sd is None: cl,wd='stained',9
    else: cl='low' if sd<4 else ('stained' if sd<8 else 'clear'); wd=int(round(min(20,max(5,1.6*sd+1))))
    return dict(id=lid,name=cfg['name'],county=cfg['county'],meta=meta,landmarks=lms,fish=cfg.get('fish',{}),clarity=cl,weed=wd,sd=sd,year=cfg.get('year'))
if __name__=='__main__':
    out=[do(l) for l in sys.argv[1:]]
    json.dump(out,open(f'{W}/integrated.json','w'),indent=1)
    for o in out: print(o['id'],o['clarity'],o['weed'],o['sd'],len(o['landmarks']),o['fish'])
